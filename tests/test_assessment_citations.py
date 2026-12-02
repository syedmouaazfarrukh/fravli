"""Wide category citations survive parsing without bypassing evidence checks."""
import json
import pytest
from fravli import episode
from test_episode import prepared


def response(count, score=5):
    assessments=episode.default_assessments()
    assessments[0].update(status='assessed', score=score,
        rationale='The supplied appearances were compared across the sequence.',
        evidence_ids=[f'f{i}' for i in range(count)], checks=['Compared sampled appearances.'])
    return dict(issues=[], assessments=assessments, character_tracks=[], continuity_tracks=[])


def source(count):
    value=prepared()
    value['evidence']=[dict(id=f'f{i}', timestamp_ms=i*100) for i in range(count)]
    return value


@pytest.mark.parametrize('count', [10,18,34,128])
def test_many_valid_citations_are_preserved_through_public_projection(count):
    parsed=episode.parse_response(json.dumps(response(count)))
    assert parsed['_validation']['invalid_categories']==[]
    values=episode.validate_assessments(parsed['assessments'],source(count))
    values=episode.align_assessments_with_findings(values,[])
    usage=dict(rating_rubric_version=episode.RUBRIC_VERSION, assessments=values)
    public=episode.public_assessments('live',usage,'partial')[0]
    assert public['status']=='assessed' and public['score']==5
    assert public['evidence_ids']==[f'f{i}' for i in range(count)]


def test_unknown_citation_after_first_eight_is_not_silently_discarded():
    raw=response(10);raw['assessments'][0]['evidence_ids'][-1]='not-supplied'
    parsed=episode.parse_response(json.dumps(raw))
    assert parsed['assessments'][0]['evidence_ids'][-1]=='not-supplied'
    value=episode.validate_assessments(parsed['assessments'],source(10))[0]
    assert value['status']=='not_assessed' and value['score'] is None
    assert 'unavailable evidence' in value['rationale']


def test_many_citations_do_not_bypass_deduction_or_rejected_finding_guards():
    parsed=episode.parse_response(json.dumps(response(18,score=4)))
    values=episode.validate_assessments(parsed['assessments'],source(18))
    assert episode.align_assessments_with_findings(values,[])[0]['score'] is None
    parsed=episode.parse_response(json.dumps(response(18)))
    values=episode.validate_assessments(parsed['assessments'],source(18),{'character_consistency'})
    assert values[0]['score'] is None


def test_excessive_citations_remain_bounded():
    parsed=episode.parse_response(json.dumps(response(129)))
    assert parsed['assessments'][0]['status']=='not_assessed'
    assert parsed['_validation']['invalid_categories']==['character_consistency']
