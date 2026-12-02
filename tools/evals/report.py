"""Offline corpus reconciliation and attempt inventory; never an automatic judge.

Only allowlisted aggregate fields leave this module. Source notes, model prose,
provider response IDs, paths and source hashes are deliberately not published.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
from typing import Any

COVERAGE = {'all', 'partial', 'none', 'context_required', 'unresolved'}
STATUSES = {'partial', 'completed', 'failed', 'cancelled', 'runner_failed', 'pending'}
SUCCESS = {'partial', 'completed'}


def _index(rows, key):
    found = {}
    for row in rows:
        value = row.get(key)
        if not isinstance(value, str) or not value or value in found:
            raise ValueError(f'Missing or duplicate {key}')
        found[value] = row
    return found


def _count(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')
    return value


def _money(value):
    if value is None:
        return None
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError('Invalid cost') from error
    if not amount.is_finite() or amount < 0:
        raise ValueError('Invalid cost')
    return amount


def _seconds(value):
    if value is None:
        return None
    if type(value) not in (int, float) or not Decimal(str(value)).is_finite() or value < 0:
        raise ValueError('Invalid elapsed seconds')
    return value


def reconcile(corpus: list[dict], ledger: list[dict], attempts: list[dict]) -> dict[str, Any]:
    """Preserve every original note and every attempt, without inferring accuracy.

    corpus is the frozen anonymous episode/version/hash/duration/note-count list.
    ledger holds one source note per row with an explicit human-confirmed coverage
    decision or unresolved status. Attempts use exact source hashes and unique IDs;
    fixture/replay attempts remain separate from real model attempts.
    """
    episodes = _index(corpus, 'episode_id')
    notes = _index(ledger, 'note_id')
    _index(attempts, 'attempt_id')
    for eid, episode in episodes.items():
        if not re.fullmatch(r'[a-z]+_[0-9]+', eid):
            raise ValueError('Use anonymous episode IDs such as episode_01')
        if not re.fullmatch(r'[a-f0-9]{64}', episode.get('source_sha256', '')):
            raise ValueError('Invalid source hash')
        for field in ('version', 'duration_ms', 'expected_notes', 'expected_replies'):
            _count(episode.get(field), field)
    grouped_notes: dict[str, list] = {eid: [] for eid in episodes}
    for note in notes.values():
        eid = note.get('episode_id')
        if eid not in episodes or note.get('source_sha256') != episodes[eid]['source_sha256']:
            raise ValueError('Reference has unknown episode or wrong version hash')
        if note.get('version') != episodes[eid]['version']:
            raise ValueError('Reference version mismatch')
        _count(note.get('reply_count'), 'reply_count')
        at = note.get('timestamp_ms')
        if at is not None:
            _count(at, 'timestamp_ms')
        state = note.get('coverage', 'unresolved')
        if state not in COVERAGE:
            raise ValueError('Invalid original-note coverage')
        if type(note.get('human_confirmed', False)) is not bool:
            raise ValueError('human_confirmed must be boolean')
        # AI proposals never silently enter a human-confirmed result.
        if note.get('human_confirmed') and (note.get('adjudicator_kind') != 'human' or not note.get('rationale', '').strip()):
            raise ValueError('Confirmed coverage requires human adjudicator and rationale')
        grouped_notes[eid].append(note)
    grouped_attempts: dict[str, list] = {eid: [] for eid in episodes}
    for attempt in attempts:
        eid = attempt.get('episode_id')
        if eid not in episodes or attempt.get('source_sha256') != episodes[eid]['source_sha256']:
            raise ValueError('Attempt has unknown episode or wrong version hash')
        if attempt.get('status') not in STATUSES or attempt.get('kind') not in {'live', 'fixture', 'replay'}:
            raise ValueError('Invalid attempt status or kind')
        retained = _count(attempt.get('retained_count'), 'retained_count')
        candidates = attempt.get('candidate_count')
        if candidates is not None:
            _count(candidates, 'candidate_count')
            if retained > candidates:
                raise ValueError('Retained count exceeds candidates')
        if attempt['status'] not in SUCCESS and retained:
            raise ValueError('Unsuccessful attempt cannot contain published findings')
        cost = _money(attempt.get('actual_cost_usd'))
        reserved = _money(attempt.get('reserved_usd'))
        wall = _seconds(attempt.get('wall_seconds'))
        inference = _seconds(attempt.get('inference_seconds'))
        grouped_attempts[eid].append({
            'kind': attempt['kind'], 'status': attempt['status'],
            'candidate_count': candidates, 'retained_count': retained,
            'withheld_count': None if candidates is None else candidates - retained,
            'actual_cost_usd': None if cost is None else str(cost),
            'reserved_usd': None if reserved is None else str(reserved),
            'wall_seconds': wall, 'inference_seconds': inference,
            'true_hits_removed': None, 'false_claims_removed': None,
        })
    rows = []
    for eid, episode in episodes.items():
        selected = grouped_notes[eid]
        if len(selected) != episode['expected_notes'] or sum(n['reply_count'] for n in selected) != episode['expected_replies']:
            raise ValueError('Original note/reply reconciliation failed')
        counts = Counter({state: 0 for state in sorted(COVERAGE)})
        for note in selected:
            counts[note.get('coverage', 'unresolved') if note.get('human_confirmed') else 'unresolved'] += 1
        live = [a for a in grouped_attempts[eid] if a['kind'] == 'live']
        rows.append({
            'episode_id': eid, 'version': episode['version'], 'duration_ms': episode['duration_ms'],
            'original_notes': len(selected), 'replies': sum(n['reply_count'] for n in selected),
            'coverage': dict(counts), 'human_confirmed_notes': sum(bool(n.get('human_confirmed')) for n in selected),
            'out_of_range_notes': sum(n['timestamp_ms'] is not None and n['timestamp_ms'] > episode['duration_ms'] for n in selected),
            'untimed_notes': sum(n['timestamp_ms'] is None for n in selected),
            'live_attempts': len(live), 'live_successes': sum(a['status'] in SUCCESS for a in live),
            'fixture_attempts': sum(a['kind'] == 'fixture' for a in grouped_attempts[eid]),
            'attempts': grouped_attempts[eid],
        })
    live = [a for row in rows for a in row['attempts'] if a['kind'] == 'live']
    known_cost = sum((_money(a['actual_cost_usd']) for a in live if a['actual_cost_usd'] is not None), Decimal(0))
    unknown_cost = sum(a['actual_cost_usd'] is None for a in live)
    return {
        'schema_version': 1, 'evaluation_scope': 'calibration',
        'accuracy_status': 'pending_human_semantic_and_actionability_adjudication',
        'scheduled_episodes': len(rows), 'live_attempted_episodes': sum(row['live_attempts'] > 0 for row in rows),
        'live_successful_episodes': sum(row['live_successes'] > 0 for row in rows),
        'unattempted_live_episodes': sum(row['live_attempts'] == 0 for row in rows),
        'live_failed_attempts': sum(a['status'] in {'failed', 'runner_failed', 'cancelled'} for a in live),
        'original_notes': len(notes), 'replies': sum(row['replies'] for row in rows),
        'human_confirmed_notes': sum(row['human_confirmed_notes'] for row in rows),
        'known_actual_cost_usd': str(known_cost), 'unknown_cost_attempts': unknown_cost,
        'complete_actual_cost_usd': str(known_cost) if unknown_cost == 0 and live else None,
        'metrics': {k: None for k in ('atomic_references', 'semantic_recall', 'timed_recall', 'actionable_precision', 'nonactionable_share', 'official_weighted_grade')},
        'episodes': rows,
        'limitations': [
            'No automatic semantic or actionability judgment. Use the separate score command with frozen references and explicit adjudications.',
            'Repeated methods/cuts are not independent episodes; fixture/replay attempts are not live accuracy evidence.',
            'Candidate attrition is a mechanical count, not a measure of false-positive removal or recall loss.',
            'Unknown costs stay unknown. Reservations are not invoices; inference timers are not end-to-end wall time.',
            'No Foxelli numeric pass cutoff or normalized weighted-grade formula was supplied.',
        ],
    }


def render_markdown(report: dict) -> str:
    lines = ['# Calibration completion inventory', '',
             f"Original notes: **{report['original_notes']}**; replies: **{report['replies']}**; human-confirmed note decisions: **{report['human_confirmed_notes']}**.", '',
             f"Live-reviewed cuts: **{report['live_successful_episodes']}/{report['scheduled_episodes']}**; unattempted: **{report['unattempted_live_episodes']}**. Accuracy metrics remain **N/A**, pending explicit adjudication.", '',
             '| Cut | Version | Notes | Live attempts | Successful | Fixture attempts | Unresolved notes |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for r in report['episodes']:
        lines.append(f"| {r['episode_id']} | {r['version']} | {r['original_notes']} | {r['live_attempts']} | {r['live_successes']} | {r['fixture_attempts']} | {r['coverage']['unresolved']} |")
    lines.extend(['', '## Mechanical candidate comparison', '', '| Cut / attempt | Kind / status | Generated | Published | Withheld |', '|---|---|---:|---:|---:|'])
    for row in report['episodes']:
        for i, a in enumerate(row['attempts'], 1):
            values = [str(a[k]) if a[k] is not None else 'N/A' for k in ('candidate_count', 'retained_count', 'withheld_count')]
            lines.append(f"| {row['episode_id']} / {i} | {a['kind']} / {a['status']} | {' | '.join(values)} |")
    lines.extend(['', *['- ' + text for text in report['limitations']], ''])
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, required=True)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--attempts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = reconcile(json.loads(args.corpus.read_text()), json.loads(args.ledger.read_text()), json.loads(args.attempts.read_text()))
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'aggregate.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    (args.output / 'REPORT.md').write_text(render_markdown(report))


if __name__ == '__main__':
    main()
