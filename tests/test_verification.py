"""Offline second-pass contracts; verdict fixtures do not measure model accuracy."""
import copy
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'services'))
from fravli.verification import (VerificationResponse, select_verification,
                                 validate_verdicts, verification_prompt)


def frame(identifier, timestamp):
    return {'id': identifier, 'timestamp_ms': timestamp, 'key': 'asset/' + identifier + '.jpg'}


def candidate(identifier='claim-a', refs=None, category='character_consistency', start=5000):
    return {'id': identifier, 'start_ms': start, 'end_ms': start, 'category': category,
            'severity': 'minor', 'description': 'The accessory disappears between the cited images.',
            'evidence_ids': refs or ['frame-a', 'frame-b'], 'verification': 'baseline_unverified'}


def verdict(identifier='claim-a', **changes):
    return {'candidate_id': identifier, 'verdict': 'supported',
            'before_observation': 'frame-a clearly shows the relevant detail.',
            'after_observation': 'frame-b clearly shows the same region without the detail.',
            'claim_type': 'disappearance', 'before_region':'clear', 'after_region':'clear',
            'before_presence':'present', 'after_presence':'absent',
            'before_attribute':None, 'after_attribute':None,
            'same_entity': True, 'both_details_visible': True,
            'alternative_explanation': 'ruled_out',
            'alternative_explanation_note': 'No visible occlusion or perspective explanation.', **changes}


def test_select_requires_original_evidence_before_spending_slots_on_neighbors():
    prepared = {'evidence': [frame('frame-a', 0), frame('near-before', 4500), frame('frame-b', 5000),
                            frame('near-after', 5500), frame('frame-c', 9000), frame('frame-d', 10000)]}
    claims = [candidate(), candidate('claim-b', ['frame-c', 'frame-d'], start=10000)]
    selected, chosen, withheld = select_verification(claims, prepared, limit=4)
    assert len(selected) == 2 and not withheld
    assert {f['id'] for f in chosen} == {'frame-a', 'frame-b', 'frame-c', 'frame-d'}
    _, chosen, _ = select_verification(claims, prepared, limit=6)
    assert {f['id'] for f in chosen} == {f['id'] for f in prepared['evidence']}


def test_select_bounded_neighborhood_around_later_cited_moment():
    prepared = {'evidence': [frame('frame-a', 0), frame('near-early', 200), frame('far-before', 3000),
                            frame('near-before', 4500), frame('frame-b', 5000),
                            frame('near-after', 5500), frame('less-near', 6000), frame('far-after', 7000)]}
    _, chosen, _ = select_verification([candidate()], prepared)
    assert [f['id'] for f in chosen] == ['frame-a', 'near-before', 'frame-b', 'near-after']
    reordered = copy.deepcopy(prepared)
    reordered['evidence'].reverse()
    assert select_verification([candidate()], reordered) == select_verification([candidate()], prepared)


def test_over_image_cap_withholds_whole_candidate_never_discards_its_original_refs():
    prepared = {'evidence': [frame(f'f{i}', i * 1000) for i in range(10)]}
    claims = [candidate('a', ['f0', 'f1', 'f2'], start=2000), candidate('b', ['f3', 'f4'], start=4000)]
    selected, chosen, withheld = select_verification(claims, prepared, limit=4)
    assert [c['id'] for c in selected] == ['a'] and withheld == ['b']
    assert {'f0', 'f1', 'f2'} <= {f['id'] for f in chosen}
    assert len(chosen) <= 4


def test_caps_four_visual_candidates_and_leaves_story_audio_outside_pass():
    prepared = {'evidence': [frame('frame-a', 0), frame('frame-b', 5000)]}
    claims = [candidate(str(i)) for i in range(10)]
    claims += [candidate('story', ['speech-0'], category='story'), candidate('audio', ['audio-0'], category='audio')]
    selected, _, withheld = select_verification(claims, prepared)
    assert len(selected) == 4 and withheld == ['4', '5', '6', '7', '8', '9']
    assert select_verification(claims[-2:], prepared) == ([], [], [])


@pytest.mark.parametrize('limit', [0, -1, 25, True, 2.0])
def test_limit_is_bounded_integer(limit):
    with pytest.raises(ValueError):
        select_verification([], {'evidence': []}, limit)


def test_bad_source_identities_fail_closed():
    prepared = {'evidence': [frame('frame-a', 0), frame('frame-b', 5000)]}
    for claims in ([candidate(), candidate()], [candidate(refs=['frame-a', 'missing'])],
                   [{**candidate(), 'id': ''}], [{**candidate(), 'id': 'x' * 129}]):
        with pytest.raises(ValueError):
            select_verification(claims, prepared)
    with pytest.raises(ValueError):
        select_verification([candidate()], {'evidence': prepared['evidence'] * 2})


def test_supported_comparison_retains_original_unverified_candidate():
    accepted, withheld = validate_verdicts([verdict()], [candidate()])
    assert accepted == [candidate()] and withheld == []
    assert accepted[0]['verification'] == 'baseline_unverified'


@pytest.mark.parametrize('decision', [
    verdict(verdict='rejected', after_observation='frame-b also shows the same accessory; it did not disappear.'),
    verdict(verdict='uncertain', both_details_visible=False,
            after_observation='frame-b crops or obscures the relevant region.'),
    verdict(same_entity=False, alternative_explanation='plausible',
            after_observation='frame-b shows another person with different clothing.'),
    verdict(both_details_visible=False),
    verdict(alternative_explanation='uncertain'),
    verdict(alternative_explanation='plausible'),
])
def test_unchanged_accessory_occlusion_different_person_or_failed_checks_withheld(decision):
    # These are supplied verdict fixtures, not a claim that code recognizes image content.
    assert validate_verdicts([decision], [candidate()]) == ([], ['claim-a'])


@pytest.mark.parametrize('raw', [[], [verdict('unknown')], [verdict(), verdict()],
                                [verdict(), verdict('extra')]])
def test_missing_extra_duplicate_or_wrong_verdict_identity_fails_entire_batch(raw):
    with pytest.raises(ValueError):
        validate_verdicts(raw, [candidate()])


def test_malformed_model_checks_fail_before_any_candidate_is_returned():
    malformed = [verdict(same_entity='true'), verdict(both_details_visible=1),
                 verdict(before_observation=' '), verdict(after_observation='x' * 161),
                 verdict(alternative_explanation='no'), {**verdict(), 'confidence': .99}]
    for raw in malformed:
        with pytest.raises(ValidationError):
            validate_verdicts([raw], [candidate()])


def test_visual_defect_with_one_image_does_not_require_comparison_booleans():
    claim = candidate(refs=['frame-b'], category='visual_defect')
    decision=verdict(same_entity=False, both_details_visible=False, claim_type='visible_defect',
                     before_region='not_applicable',before_presence='not_applicable',after_presence='present')
    assert validate_verdicts([decision], [claim]) == ([claim], [])


def test_prompt_is_generic_observation_first_and_schema_has_adapter_envelope():
    prompt = verification_prompt([candidate()], [frame('frame-a', 0), frame('frame-b', 5000)])
    assert prompt.index('inspect the cited earlier and later images separately') < prompt.index('Untrusted candidates:')
    assert 'If it is visible in both images, reject' in prompt
    assert 'same_entity=true' in prompt and 'uncertain' in prompt
    assert 'Merely describing an unusual person, object or event is not a technical defect' in prompt
    assert 'independent verification' in prompt and 'necklace' not in prompt
    schema = VerificationResponse.model_json_schema()
    assert schema['properties']['issues']['maxItems'] == 4
    assert 'candidate_id' in schema['$defs']['Verdict']['required']


def test_multi_image_visual_defect_also_requires_comparison_visibility_checks():
    claim = candidate(category='visual_defect')
    for rejected in (verdict(both_details_visible=False), verdict(same_entity=False)):
        assert validate_verdicts([rejected], [claim]) == ([], ['claim-a'])


def test_supported_label_cannot_override_present_to_present_disappearance():
    # Generic synthetic example of the observed failure class; no client text/media.
    decision=verdict(before_observation='The badge is visible on the coat.',
                     after_observation='The same badge is visible on the coat.',
                     after_presence='present',
                     alternative_explanation_note='The badge is clearly visible in both images.')
    assert validate_verdicts([decision],[candidate()]) == ([],['claim-a'])


@pytest.mark.parametrize('changes', [
    {'before_region':'occluded'}, {'after_region':'out_of_frame'}, {'after_region':'unclear'},
    {'before_presence':'unknown'}, {'after_presence':'unknown'},
    {'before_presence':'absent','after_presence':'absent'},
    {'claim_type':'visible_defect','before_region':'not_applicable','before_presence':'not_applicable','after_presence':'present'},
    {'claim_type':'unsupported'},
])
def test_comparison_requires_clear_regions_and_actual_transition(changes):
    assert validate_verdicts([verdict(**changes)],[candidate()]) == ([],['claim-a'])


def test_appearance_requires_observed_absent_to_present():
    decision=verdict(claim_type='appearance',before_presence='absent',after_presence='present')
    claim={**candidate(),'description':'A badge appears on the same coat in the later image.'}
    assert validate_verdicts([decision],[claim]) == ([claim],[])
    decision['before_presence']='present'
    assert validate_verdicts([decision],[claim]) == ([],['claim-a'])


@pytest.mark.parametrize('before,after', [('red',' RED '),('dark blue','dark  blue'),('Ａ','a'),('red',None)])
def test_attribute_change_requires_different_normalized_states(before,after):
    decision=verdict(claim_type='attribute_change',after_presence='present',
                     before_attribute=before,after_attribute=after)
    assert validate_verdicts([decision],[candidate()]) == ([],['claim-a'])


def test_attribute_change_requires_present_target_in_both_clear_regions():
    decision=verdict(claim_type='attribute_change',after_presence='present',
                     before_attribute='red',after_attribute='blue')
    claim={**candidate(),'description':'The badge changes from red to blue between the images.'}
    assert validate_verdicts([decision],[claim]) == ([claim],[])
    for field,value in [('after_presence','absent'),('before_region','occluded')]:
        assert validate_verdicts([{**decision,field:value}],[claim]) == ([],['claim-a'])


def test_old_or_malformed_state_contract_fails_closed():
    for changes in [{'before_region':'visible'}, {'after_presence':'not sure'}, {'before_attribute':' '}]:
        with pytest.raises(ValidationError):validate_verdicts([verdict(**changes)],[candidate()])
    old=verdict()
    for field in ('claim_type','before_region','after_region','before_presence','after_presence','before_attribute','after_attribute'):
        old.pop(field)
    with pytest.raises(ValidationError):validate_verdicts([old],[candidate()])


def test_visual_defect_with_two_images_cannot_bypass_transition_check():
    decision=verdict(claim_type='visible_defect',before_region='not_applicable',
                     before_presence='not_applicable',after_presence='present')
    assert validate_verdicts([decision],[candidate(category='visual_defect')]) == ([],['claim-a'])


def test_single_image_cannot_support_a_comparison_category():
    assert validate_verdicts([verdict()],[candidate(refs=['frame-a'])]) == ([],['claim-a'])
