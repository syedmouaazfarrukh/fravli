"""Opt-in real PostgreSQL admission race, restricted to an empty disposable database.

Create a database named fravli_budget_test_<unique suffix> using a local test admin,
then run with FRAVLI_TEST_DATABASE_URL pointing ONLY to that database. The test
creates and removes its own workflow schema; it refuses an existing workflow
schema and never uses the application's DATABASE_URL as its opt-in source.

    PYTHONPATH=services FRAVLI_TEST_DATABASE_URL='<disposable DSN>' \
        python -m pytest services/tests/test_budget_postgres.py -q

The caller creates/drops the database. No inference, Docker control, or external
provider calls occur. The subprocess check is a new application process reading
the same committed ledger, not a Docker/container restart.
"""
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi import HTTPException
from psycopg.rows import dict_row
from starlette.requests import Request

from fravli import orchestrator

TEST_TOKEN = 'fravli-budget-isolated-test-token-' + 'x' * 32


def request():
    return Request({'type': 'http', 'method': 'POST', 'path': '/v1/calls/reserve',
                    'headers': [(b'authorization', ('Bearer ' + TEST_TOKEN).encode())]})


@pytest.fixture
def isolated_database(monkeypatch):
    dsn = os.getenv('FRAVLI_TEST_DATABASE_URL')
    if not dsn:
        pytest.skip('FRAVLI_TEST_DATABASE_URL must explicitly select a disposable test database')
    # Validate parsed name before connecting, then verify the server's actual name.
    parsed = psycopg.conninfo.conninfo_to_dict(dsn)
    name = parsed.get('dbname', '')
    if not re.fullmatch(r'fravli_budget_test(?:_[a-z0-9_]+)?', name):
        pytest.fail('Refusing database without required fravli_budget_test name prefix')
    with psycopg.connect(dsn, row_factory=dict_row, connect_timeout=5) as conn:
        actual = conn.execute('SELECT current_database() AS name').fetchone()['name']
        if actual != name:
            pytest.fail('Connected database differs from explicitly selected disposable database')
        existing = conn.execute("SELECT 1 FROM pg_namespace WHERE nspname='workflow'").fetchone()
        if existing:
            pytest.fail('Refusing existing workflow schema; provide a new empty disposable database')
        # Only columns used by real locked_stage/reserve/settle/budget contracts.
        conn.execute('CREATE SCHEMA workflow')
        conn.execute('CREATE TABLE workflow.jobs (id uuid PRIMARY KEY, status text NOT NULL)')
        conn.execute('''CREATE TABLE workflow.stages (
            id uuid PRIMARY KEY, job_id uuid NOT NULL REFERENCES workflow.jobs(id),
            status text NOT NULL, fence integer NOT NULL, worker text NOT NULL,
            lease_until timestamptz NOT NULL)''')
        conn.execute('''CREATE TABLE workflow.calls (
            call_id text PRIMARY KEY, job_id uuid NOT NULL REFERENCES workflow.jobs(id),
            stage_id uuid NOT NULL, fence integer NOT NULL, reserved_usd numeric NOT NULL,
            status text NOT NULL DEFAULT 'reserved', usage jsonb NOT NULL DEFAULT '{}',
            result jsonb, created_at timestamptz NOT NULL DEFAULT now())''')
    monkeypatch.setenv('DATABASE_URL', dsn)
    monkeypatch.setenv('INTERNAL_ORCHESTRATOR_TOKEN', TEST_TOKEN)
    monkeypatch.setenv('DEMO_BUDGET_USD', '.20')
    monkeypatch.setenv('REVIEW_BUDGET_USD', '.20')
    monkeypatch.setenv('DAILY_BUDGET_USD', '.20')
    monkeypatch.delenv('DEMO_EXPIRES_AT', raising=False)
    try:
        yield dsn
    finally:
        # Only the schema created above in the explicitly named disposable DB.
        with psycopg.connect(dsn, connect_timeout=5) as conn:
            conn.execute('DROP SCHEMA workflow CASCADE')


def test_concurrent_reservations_cannot_overspend_and_survive_new_process(isolated_database):
    dsn = isolated_database
    bodies = []
    with psycopg.connect(dsn) as conn:
        for number in range(2):
            job, stage = uuid4(), uuid4()
            worker = f'budget-test-{number}'
            conn.execute("INSERT INTO workflow.jobs VALUES (%s,'analyzing')", (job,))
            conn.execute("INSERT INTO workflow.stages VALUES (%s,%s,'running',1,%s,now()+interval '5 minutes')",
                         (stage, job, worker))
            bodies.append(orchestrator.Reservation(call_id=f'{job}:visual-baseline-v1',
                           job_id=str(job), stage_id=str(stage), worker=worker, fence=1,
                           upper_usd=Decimal('.12')))

    def admit(body):
        try:
            return {'accepted': orchestrator.reserve(body, request())}
        except HTTPException as error:
            return {'status': error.status_code, 'detail': error.detail}

    # Force both actual reserve transactions to queue on the same real advisory
    # lock. No SQL or stage validation is mocked. This also fails if reserve stops
    # acquiring that lock, rather than passing due to favorable thread scheduling.
    with psycopg.connect(dsn) as blocker, psycopg.connect(dsn, autocommit=True) as observer:
        blocker.execute('SELECT pg_advisory_xact_lock(%s)', (orchestrator.BUDGET_LOCK,))
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(admit, body) for body in bodies]
            queued = False
            try:
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    waiting = observer.execute('''SELECT count(*) FROM pg_locks
                        WHERE locktype='advisory' AND NOT granted AND classid=0
                        AND objid=%s AND objsubid=1
                        AND database=(SELECT oid FROM pg_database WHERE datname=current_database())''',
                        (orchestrator.BUDGET_LOCK,)).fetchone()[0]
                    if waiting == 2:
                        queued = True
                        break
                    if all(future.done() for future in futures):
                        break
                    time.sleep(.02)
            finally:
                # Always release before waiting for worker threads, even on failure.
                blocker.commit()
            results = [future.result(timeout=15) for future in futures]
    assert queued, 'Both admissions must actually contend for the shared SQL budget lock'
    assert sum('accepted' in result for result in results) == 1, results
    rejected = next(result for result in results if 'status' in result)
    assert rejected['status'] == 429
    assert rejected['detail']['code'] == 'demo_budget_exhausted'
    assert rejected['detail']['retryable'] is False
    with psycopg.connect(dsn) as conn:
        count, total = conn.execute('SELECT count(*),sum(reserved_usd) FROM workflow.calls').fetchone()
        assert count == 1 and total == Decimal('.12')
        winner = conn.execute('SELECT call_id FROM workflow.calls').fetchone()[0]
    view = orchestrator.demo_budget(request())
    assert view['remaining_usd'] == '0.08' and view['held_usd'] == '0.12'

    # Settlement never refunds conservative reservation, even when actual invoice
    # usage is not known. Aging the record removes it from the daily window only.
    orchestrator.settle(orchestrator.Settlement(call_id=winner, result={'issues': []}, usage={}), request())
    with psycopg.connect(dsn) as conn:
        conn.execute("UPDATE workflow.calls SET created_at=now()-interval '2 days'")
    fresh_env = os.environ.copy()
    source_root = str(Path(orchestrator.__file__).resolve().parents[1])
    fresh_env['PYTHONPATH'] = source_root + os.pathsep + fresh_env.get('PYTHONPATH', '')
    program = '''import json,os
from starlette.requests import Request
from fravli.orchestrator import demo_budget
r=Request({'type':'http','headers':[(b'authorization',('Bearer '+os.environ['INTERNAL_ORCHESTRATOR_TOKEN']).encode())]})
print(json.dumps(demo_budget(r)))
'''
    completed = subprocess.run([sys.executable, '-c', program], env=fresh_env,
                               text=True, capture_output=True, timeout=20, check=True)
    restarted = json.loads(completed.stdout)
    assert restarted['remaining_usd'] == '0.08'
    assert restarted['allocated_usd'] == '0.12' and restarted['held_usd'] == '0'
    # A new request after midnight/new process still cannot consume another $.12.
    loser = next(body for body in bodies if body.call_id != winner)
    again = admit(loser)
    assert again['status'] == 429 and again['detail']['code'] == 'demo_budget_exhausted'


def test_held_outcome_retains_reservation_and_cannot_replay_or_cross_stage(isolated_database, monkeypatch):
    """A verifier failure can retain audit evidence, never turn uncertainty into credit."""
    dsn = isolated_database
    # These test-only limits apply solely to the fixture's disposable database.
    monkeypatch.setenv('DEMO_BUDGET_USD', '.48')
    monkeypatch.setenv('REVIEW_BUDGET_USD', '.24')
    monkeypatch.setenv('DAILY_BUDGET_USD', '.48')
    job, stage, other_stage = uuid4(), uuid4(), uuid4()
    worker = 'held-outcome-test'
    with psycopg.connect(dsn) as conn:
        conn.execute("INSERT INTO workflow.jobs VALUES (%s,'analyzing')", (job,))
        for stage_id in (stage, other_stage):
            conn.execute("INSERT INTO workflow.stages VALUES (%s,%s,'running',1,%s,now()+interval '5 minutes')",
                         (stage_id, job, worker))
    reservation = orchestrator.Reservation(call_id=f'{job}:visual-baseline-v1', job_id=str(job),
        stage_id=str(stage), worker=worker, fence=1, upper_usd=Decimal('.24'))
    assert orchestrator.reserve(reservation, request()) == {'admitted': True}
    result = {'issues': [], 'usage': {'verification_status': 'unavailable'}}
    usage = {'candidates_received': 1, 'rejected_candidates': 1, 'verification_status': 'unavailable'}
    held = orchestrator.HeldOutcome(call_id=reservation.call_id, stage_id=str(stage),
        worker=worker, fence=1, result=result, usage=usage)
    assert orchestrator.record_held(held, request()) == {'status': 'reserved'}

    def assert_retained():
        with psycopg.connect(dsn, row_factory=dict_row) as conn:
            rows = conn.execute('SELECT * FROM workflow.calls').fetchall()
        assert len(rows) == 1
        row = rows[0]
        assert row['call_id'] == reservation.call_id and row['stage_id'] == stage
        assert row['fence'] == 1 and row['status'] == 'reserved'
        assert row['reserved_usd'] == Decimal('.24')
        assert row['result'] == result and row['usage'] == usage
        view = orchestrator.demo_budget(request())
        assert Decimal(view['held_usd']) == Decimal('.24')
        assert Decimal(view['allocated_usd']) == 0
        assert Decimal(view['remaining_usd']) == Decimal('.24')

    assert_retained()
    # Presence of saved results must never take reserve's settled-cache path.
    with pytest.raises(HTTPException) as replay:
        orchestrator.reserve(reservation, request())
    assert replay.value.status_code == 409

    # A different valid stage in the same job has a valid lease but cannot alter
    # the reservation. Neither can a different worker or a stale lease fence.
    for update in ({'stage_id': str(other_stage)}, {'worker': 'wrong-worker'}, {'fence': 2}):
        with pytest.raises(HTTPException) as denied:
            orchestrator.record_held(held.model_copy(update={**update, 'result': {'issues': ['invalid overwrite']}}), request())
        assert denied.value.status_code == 409
        assert_retained()

    with psycopg.connect(dsn) as conn:
        conn.execute('UPDATE workflow.stages SET fence=2 WHERE id=%s', (stage,))
    # An expired holder fails lease validation; the new holder has a valid
    # current lease but cannot overwrite an older reservation's audit record.
    for fence in (1, 2):
        with pytest.raises(HTTPException) as denied:
            orchestrator.record_held(held.model_copy(update={'fence': fence}), request())
        assert denied.value.status_code == 409
        assert_retained()
    with psycopg.connect(dsn) as conn:
        conn.execute("UPDATE workflow.stages SET fence=1,lease_until=now()-interval '1 second' WHERE id=%s", (stage,))
    with pytest.raises(HTTPException) as expired:
        orchestrator.record_held(held, request())
    assert expired.value.status_code == 409
    assert_retained()
