"""Supplementary dialogue citations never substitute for heard source audio."""
import copy

import pytest

from fravli.common import validate_issues


def prepared():
    return {
        'duration_ms': 10000, 'episode_evidence_version': 1,
        'audio_key': 'asset/audio.bin', 'audio_duration_ms': 8000,
        'evidence': [{'id': 'frame-1', 'timestamp_ms': 3000}],
        'transcript': {'segments': [
            {'id': 'speech-1', 'start_ms': 3000, 'end_ms': 4000, 'text': 'A synthetic question.'},
            {'id': 'speech-2', 'start_ms': 4000, 'end_ms': 5000, 'text': 'A synthetic answer.'},
        ]},
        'audio_analysis': {'segments': [
            {'start_ms': 3000, 'end_ms': 4000, 'description': 'A synthetic signal observation.'}
        ]},
    }


def issue():
    return {'id': 'claim', 'category': 'audio', 'severity': 'minor',
            'start_ms': 3000, 'end_ms': 4000,
            'description': 'Inspect a possible cutoff during the cited dialogue.',
            'evidence_ids': ['speech-1', 'speech-2', 'audio-source']}


def test_episode_audio_accepts_supplementary_transcript_without_claiming_truth():
    candidate = issue()
    result = validate_issues([candidate], prepared(), 'live')
    assert result[0]['evidence_ids'] == candidate['evidence_ids']
    assert result[0]['verification'] == 'baseline_unverified'


@pytest.mark.parametrize('references', [
    ['speech-1'], ['speech-1', 'audio-0'],
    ['speech-1', 'audio-source', 'unknown'],
    ['speech-1', 'audio-source', 'frame-1'],
])
def test_source_is_required_and_only_known_audio_or_transcript_is_allowed(references):
    candidate = issue(); candidate['evidence_ids'] = references
    with pytest.raises(ValueError):
        validate_issues([candidate], prepared(), 'live')


@pytest.mark.parametrize('missing', ['audio_key', 'audio_duration_ms'])
def test_source_without_provenance_is_rejected(missing):
    source = prepared(); source.pop(missing)
    with pytest.raises(ValueError):
        validate_issues([issue()], source, 'live')


@pytest.mark.parametrize('start,end', [(7900, 8001), (8000, 8000), (8500, 9000)])
def test_supplementary_transcript_does_not_extend_heard_span(start, end):
    candidate = issue(); candidate.update(start_ms=start, end_ms=end)
    with pytest.raises(ValueError, match='decoded source audio'):
        validate_issues([candidate], prepared(), 'live')


def test_baseline_audio_remains_signal_only():
    source = prepared(); source.pop('episode_evidence_version')
    candidate = issue(); candidate['evidence_ids'] = ['audio-0', 'speech-1']
    with pytest.raises(ValueError, match='signal evidence'):
        validate_issues([candidate], source, 'live')
    candidate['evidence_ids'] = ['audio-0']
    assert validate_issues([candidate], source, 'live')


@pytest.mark.parametrize('category', ['character_consistency', 'continuity', 'visual_defect', 'lip_sync'])
def test_other_categories_do_not_inherit_audio_citation_allowance(category):
    candidate = copy.deepcopy(issue()); candidate['category'] = category
    with pytest.raises(ValueError):
        validate_issues([candidate], prepared(), 'live')
