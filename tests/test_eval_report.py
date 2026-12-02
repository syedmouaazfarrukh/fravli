"""Offline completion reports preserve denominators and never invent judgments."""
import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest
from tools.evals.report import reconcile, render_markdown


def inputs():
    corpus = [{'episode_id': f'episode_0{i}', 'version': 1, 'source_sha256': str(i)*64, 'duration_ms': 10000, 'expected_notes': 1, 'expected_replies': 0} for i in (1, 2)]
    ledger = [{'note_id': f'n{i}', 'episode_id': row['episode_id'], 'version': 1, 'source_sha256': row['source_sha256'], 'timestamp_ms': 1000, 'reply_count': 0, 'text': 'PRIVATE CUSTOMER NOTE', 'coverage': 'unresolved'} for i, row in enumerate(corpus)]
    attempts = [{'attempt_id': 'a', 'episode_id': 'episode_01', 'source_sha256': '1'*64, 'kind': 'live', 'status': 'partial', 'candidate_count': 3, 'retained_count': 0, 'actual_cost_usd': '0.002', 'reserved_usd': '.24', 'wall_seconds': None, 'inference_seconds': 4.5, 'private_model_text': 'PRIVATE RESPONSE'}]
    return corpus, ledger, attempts


def test_all_originals_and_unattempted_cut_remain_without_false_accuracy():
    report = reconcile(*inputs())
    assert report['original_notes'] == 2
    assert report['live_successful_episodes'] == 1
    assert report['unattempted_live_episodes'] == 1
    assert report['human_confirmed_notes'] == 0
    assert all(value is None for value in report['metrics'].values())
    a = report['episodes'][0]['attempts'][0]
    assert a['withheld_count'] == 3 and a['true_hits_removed'] is None
    assert a['wall_seconds'] is None and a['inference_seconds'] == 4.5
    assert 'PRIVATE' not in json.dumps(report) + render_markdown(report)
    assert 'source_sha256' not in json.dumps(report)


def test_fixture_and_replays_never_satisfy_live_gate():
    c, l, a = inputs()
    a[0]['kind'] = 'fixture'
    replay = dict(a[0], attempt_id='b', kind='replay')
    r = reconcile(c, l, a + [replay])
    assert r['live_successful_episodes'] == 0
    assert r['complete_actual_cost_usd'] is None
    assert r['episodes'][0]['fixture_attempts'] == 1


def test_failed_attempt_retained_unknown_cost_and_zero_output():
    c, l, a = inputs()
    a.append(dict(a[0], attempt_id='b', status='failed', candidate_count=None, actual_cost_usd=None))
    r = reconcile(c, l, a)
    assert r['live_failed_attempts'] == 1
    assert r['known_actual_cost_usd'] == '0.002'
    assert r['complete_actual_cost_usd'] is None and r['unknown_cost_attempts'] == 1
    assert len(r['episodes'][0]['attempts']) == 2


def test_ai_coverage_proposal_stays_unresolved():
    c, l, a = inputs()
    l[0].update(coverage='all', adjudicator_kind='assistant', rationale='provisional')
    assert reconcile(c, l, a)['episodes'][0]['coverage']['unresolved'] == 1
    l[0]['human_confirmed'] = True
    with pytest.raises(ValueError, match='human adjudicator'):
        reconcile(c, l, a)
    l[0]['adjudicator_kind'] = 'human'
    assert reconcile(c, l, a)['episodes'][0]['coverage']['all'] == 1


def test_untimed_and_out_of_range_notes_are_preserved():
    c, l, a = inputs()
    l[0]['timestamp_ms'] = None
    l[1]['timestamp_ms'] = 11000
    r = reconcile(c, l, a)
    assert r['episodes'][0]['untimed_notes'] == 1
    assert r['episodes'][1]['out_of_range_notes'] == 1
    assert r['original_notes'] == 2


@pytest.mark.parametrize('mutation', [
    lambda c,l,a: l.pop(),
    lambda c,l,a: l.append(copy.deepcopy(l[0])),
    lambda c,l,a: l[0].update(source_sha256='2'*64),
    lambda c,l,a: l[0].update(version=2),
    lambda c,l,a: l[0].update(reply_count=1),
    lambda c,l,a: a.append(copy.deepcopy(a[0])),
    lambda c,l,a: a[0].update(source_sha256='2'*64),
    lambda c,l,a: a[0].update(retained_count=4),
    lambda c,l,a: a[0].update(candidate_count=True),
    lambda c,l,a: a[0].update(status='failed', retained_count=1),
    lambda c,l,a: a[0].update(actual_cost_usd='NaN'),
    lambda c,l,a: a[0].update(actual_cost_usd='-.01'),
    lambda c,l,a: a[0].update(wall_seconds=float('inf')),
    lambda c,l,a: c[0].update(episode_id='Private series title'),
])
def test_invalid_or_dropped_records_fail_closed(mutation):
    c, l, a = inputs()
    mutation(c, l, a)
    with pytest.raises(ValueError):
        reconcile(c, l, a)


def test_cli_is_offline_and_refuses_overwrite(tmp_path):
    for name, value in zip(('corpus', 'ledger', 'attempts'), inputs()):
        (tmp_path / (name + '.json')).write_text(json.dumps(value))
    cmd = [sys.executable, '-m', 'tools.evals.report']
    for name in ('corpus', 'ledger', 'attempts'):
        cmd += ['--'+name, str(tmp_path/(name+'.json'))]
    cmd += ['--output', str(tmp_path/'result')]
    subprocess.run(cmd, check=True, capture_output=True)
    report = json.loads((tmp_path/'result/aggregate.json').read_text())
    assert report['original_notes'] == 2
    assert subprocess.run(cmd, capture_output=True).returncode != 0


def test_production_completed_status_counts_success():
    c, l, a = inputs()
    a[0]['status'] = 'completed'
    assert reconcile(c, l, a)['live_successful_episodes'] == 1
    a[0]['status'] = 'complete'
    with pytest.raises(ValueError):
        reconcile(c, l, a)
