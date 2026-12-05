"""Durable workflow service: leased stages, fencing, budget ledger and publication outbox."""
import asyncio
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from decimal import Decimal

import httpx
from fastapi import FastAPI, HTTPException, Request
from psycopg.types.json import Jsonb
from pydantic import Field

from .common import (API_URL, MAX_DURATION, TERMINAL, StrictModel, authorize, capability, coverage, database,
                     log, rpc, uid, validate_issues)

from .budget import (BudgetConfig, BudgetDenied, BudgetUnavailable, allowance,
                     check_admission, unavailable_allowance)

LEASE_SECONDS = int(os.getenv('LEASE_SECONDS', '90'))
BUDGET_LOCK = 18730003


def stage_capability(asset_id, kind):
    if kind not in {'media', 'review'}:
        raise ValueError('Unknown stage kind')
    operations = ('read', 'write') if kind == 'media' else ('read',)
    return capability(asset_id, operations, seconds=1200)


def snapshot(conn, job_id):
    job = conn.execute('UPDATE workflow.jobs SET version=version+1 WHERE id=%s RETURNING *', (job_id,)).fetchone()
    payload = {k: job[k] for k in ['status', 'stage', 'version', 'error', 'prepared', 'issues', 'usage']}
    payload.update(id=str(job['id']), asset_id=str(job['asset_id']), profile_id=job['profile_id'])
    conn.execute('INSERT INTO workflow.outbox(job_id,version,payload) VALUES (%s,%s,%s)', (job_id, job['version'], Jsonb(payload)))


def sweep():
    with database() as conn:
        jobs = conn.execute("SELECT id FROM workflow.jobs WHERE status NOT IN ('completed','partial','failed','cancelled') AND deadline<now() FOR UPDATE SKIP LOCKED").fetchall()
        for job in jobs:
            conn.execute("UPDATE workflow.jobs SET status='failed',stage='failed',error='Review deadline exceeded' WHERE id=%s", (job['id'],))
            conn.execute("UPDATE workflow.stages SET status='failed',fence=fence+1 WHERE job_id=%s AND status!='completed'", (job['id'],))
            snapshot(conn, job['id'])
        # Outbox requests are idempotent and versioned; short HTTP timeouts bound this batch.
        rows = conn.execute('SELECT * FROM workflow.outbox WHERE NOT delivered AND next_attempt<=now() ORDER BY id LIMIT 8').fetchall()
    for row in rows:
        try:
            rpc('POST', API_URL, '/internal/v1/publications', 'api', json=row['payload'], timeout=5)
            with database() as conn:
                conn.execute('UPDATE workflow.outbox SET delivered=true WHERE id=%s', (row['id'],))
        except (httpx.HTTPError, OSError):
            with database() as conn:
                conn.execute("UPDATE workflow.outbox SET attempts=attempts+1,next_attempt=now()+interval '5 seconds' WHERE id=%s", (row['id'],))


async def background():
    while True:
        try:
            await asyncio.to_thread(sweep)
        except Exception as exc:
            log.warning('workflow maintenance failed type=%s', type(exc).__name__)
        await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(background())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title='Fravli orchestrator', lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get('/health/live')
def live():
    return {'status': 'ok'}


@app.get('/health/ready')
def ready():
    with database() as conn:
        conn.execute('SELECT 1 FROM workflow.jobs LIMIT 1')
    return {'status': 'ok'}


class Command(StrictModel):
    schema_version: int = 1
    id: str
    asset_id: str
    owner_id: str
    source_key: str
    profile_id: str
    filename: str
    connection_id: str | None = None


@app.post('/v1/jobs', status_code=202)
def enqueue(body: Command, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        conn.execute("INSERT INTO workflow.jobs(id,asset_id,owner_id,profile_id,input) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                     (body.id, body.asset_id, body.owner_id, body.profile_id, Jsonb(body.model_dump(exclude_none=True))))
        job = conn.execute('SELECT * FROM workflow.jobs WHERE id=%s FOR UPDATE', (body.id,)).fetchone()
        if job['input'] != body.model_dump(exclude_none=True):
            raise HTTPException(409, 'Command identity conflict')
        conn.execute("INSERT INTO workflow.stages(id,job_id,kind) VALUES (%s,%s,'media') ON CONFLICT DO NOTHING", (uid(), body.id))
        if job['version'] == 0:
            snapshot(conn, body.id)
    return {'id': body.id}


class Claim(StrictModel):
    kind: str
    worker: str = Field(max_length=120)


@app.post('/v1/stages/claim')
def claim(body: Claim, request: Request):
    authorize(request, 'orchestrator')
    if body.kind not in {'media', 'review'}:
        raise HTTPException(400, 'Unknown stage kind')
    with database() as conn:
        # One active workflow at a time. SKIP LOCKED still permits independent maintenance.
        conn.execute('SELECT pg_advisory_xact_lock(18730002)')
        stage = conn.execute("""SELECT s.* FROM workflow.stages s JOIN workflow.jobs j ON j.id=s.job_id
          WHERE s.kind=%s AND (s.status='queued' OR (s.status='running' AND s.lease_until<now()))
          AND j.status NOT IN ('completed','partial','failed','cancelled') AND j.deadline>now()
          AND NOT EXISTS (SELECT 1 FROM workflow.jobs other WHERE other.id!=j.id AND other.status IN ('preparing','analyzing','verifying'))
          ORDER BY j.created_at,s.created_at LIMIT 1""", (body.kind,)).fetchone()
        if not stage:
            return {'stage': None}
        locked_job = conn.execute('SELECT * FROM workflow.jobs WHERE id=%s FOR UPDATE', (stage['job_id'],)).fetchone()
        stage = conn.execute('SELECT * FROM workflow.stages WHERE id=%s FOR UPDATE', (stage['id'],)).fetchone()
        if locked_job['status'] in TERMINAL:
            return {'stage': None}
        if stage['attempts'] >= 3:
            conn.execute("UPDATE workflow.stages SET status='failed',fence=fence+1 WHERE id=%s", (stage['id'],))
            conn.execute("UPDATE workflow.jobs SET status='failed',stage='failed',error='Stage attempts exhausted after worker interruptions' WHERE id=%s", (stage['job_id'],))
            snapshot(conn, stage['job_id'])
            return {'stage': None}
        updated = conn.execute("UPDATE workflow.stages SET status='running',fence=fence+1,attempts=attempts+1,worker=%s,lease_until=now()+(%s * interval '1 second') WHERE id=%s RETURNING *", (body.worker, LEASE_SECONDS, stage['id'])).fetchone()
        status = 'preparing' if body.kind == 'media' else 'analyzing'
        job = conn.execute('UPDATE workflow.jobs SET status=%s,stage=%s WHERE id=%s RETURNING *', (status, body.kind, stage['job_id'])).fetchone()
        snapshot(conn, job['id'])
        return {'stage': {'schema_version': 1, 'id': str(stage['id']), 'review_id': str(job['id']),
                          'asset_id': str(job['asset_id']), 'kind': body.kind, 'worker': body.worker,
                          'attempt': updated['attempts'], 'fence': updated['fence'], 'profile_id': job['profile_id'],
                          'input': job['input'], 'prepared': job['prepared'], 'deadline': job['deadline'].isoformat(),
                          'media_token': stage_capability(str(job['asset_id']), body.kind)}}


class Fence(StrictModel):
    worker: str
    fence: int


def locked_stage(conn, stage_id, body):
    stage_ref = conn.execute('SELECT job_id FROM workflow.stages WHERE id=%s', (stage_id,)).fetchone()
    if not stage_ref:
        raise HTTPException(404, 'Stage not found')
    job = conn.execute('SELECT status FROM workflow.jobs WHERE id=%s FOR UPDATE', (stage_ref['job_id'],)).fetchone()
    stage = conn.execute('SELECT * FROM workflow.stages WHERE id=%s FOR UPDATE', (stage_id,)).fetchone()
    stage['job_status'] = job['status']
    if (stage['status'] != 'running' or stage['fence'] != body.fence or stage['worker'] != body.worker
            or stage['lease_until'] <= datetime.now(timezone.utc) or stage['job_status'] in TERMINAL):
        raise HTTPException(409, 'Stale or cancelled stage lease')
    return stage


class CredentialContext(Fence):
    review_id: str
    asset_id: str
    profile_id: str


@app.post('/v1/stages/{stage_id}/credential-context')
def credential_context(stage_id: str, body: CredentialContext, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        stage = locked_stage(conn, stage_id, body)
        job = conn.execute('SELECT * FROM workflow.jobs WHERE id=%s', (stage['job_id'],)).fetchone()
        if (stage['kind'] != 'review' or str(job['id']) != body.review_id
                or str(job['asset_id']) != body.asset_id or job['profile_id'] != body.profile_id
                or job['profile_id'] != 'anthropic-frames'):
            raise HTTPException(409, 'Review identity does not match the current stage')
        return {'owner_id': str(job['owner_id']), 'connection_id': job['input'].get('connection_id')}


@app.post('/v1/stages/{stage_id}/heartbeat')
def heartbeat(stage_id: str, body: Fence, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        locked_stage(conn, stage_id, body)
        conn.execute("UPDATE workflow.stages SET lease_until=now()+(%s * interval '1 second') WHERE id=%s", (LEASE_SECONDS, stage_id))
    return {'status': 'ok'}


class Completion(Fence):
    result: dict


def validate_media_manifest(result, asset_id):
    evidence = result.get('evidence', [])
    if not 0 < result.get('duration_ms', 0) <= MAX_DURATION * 1000 or not evidence or len(evidence) > MAX_DURATION * 2 + 1:
        raise HTTPException(422, 'Invalid media manifest')
    expected_prefix = str(asset_id) + '/'
    if any(not e.get('key','').startswith(expected_prefix) for e in evidence) or not result.get('proxy_key','').startswith(expected_prefix):
        raise HTTPException(422, 'Cross-asset evidence denied')
    try:
        from .episode import validate_manifest
        validate_manifest(result, asset_id)
    except (ValueError, KeyError, TypeError):
        raise HTTPException(422, 'Invalid episode evidence manifest') from None
    try:
        from .sampling import validate_sampling_metadata
        validate_sampling_metadata(result)
    except (ValueError, TypeError):
        raise HTTPException(422, 'Invalid scene sampling metadata') from None
    try:
        from .audio import AudioAnalysis
        from .transcript import validate_transcript
        if 'audio_analysis' in result:
            checked = AudioAnalysis.model_validate(result['audio_analysis'])
            if checked.duration_ms != result['duration_ms']:
                raise ValueError('Audio duration mismatch')
        if 'transcript' in result:
            validate_transcript(result['transcript'], result['duration_ms'])
        if result.get('audio_key') and (not isinstance(result['audio_key'], str) or not result['audio_key'].startswith(expected_prefix)):
            raise ValueError('Cross-asset audio denied')
    except (ValueError, TypeError):
        raise HTTPException(422, 'Invalid audio or transcript evidence') from None


@app.post('/v1/stages/{stage_id}/complete')
def complete(stage_id: str, body: Completion, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        stage = locked_stage(conn, stage_id, body)
        job = conn.execute('SELECT * FROM workflow.jobs WHERE id=%s', (stage['job_id'],)).fetchone()
        if stage['kind'] == 'media':
            result = body.result
            validate_media_manifest(result, job['asset_id'])
            conn.execute("UPDATE workflow.jobs SET prepared=%s,stage='review' WHERE id=%s", (Jsonb(result), job['id']))
            conn.execute("INSERT INTO workflow.stages(id,job_id,kind) VALUES (%s,%s,'review') ON CONFLICT DO NOTHING", (uid(), job['id']))
        else:
            mode = 'fixture' if job['profile_id'] == 'fixture' else 'live'
            try:
                issues = validate_issues(body.result.get('issues', []), job['prepared'], mode)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from None
            conn.execute("UPDATE workflow.jobs SET status='partial',stage='done',issues=%s,usage=%s WHERE id=%s", (Jsonb(issues), Jsonb(body.result.get('usage', {})), job['id']))
        conn.execute("UPDATE workflow.stages SET status='completed',result=%s,lease_until=NULL WHERE id=%s", (Jsonb(body.result), stage_id))
        snapshot(conn, job['id'])
    return {'status': 'accepted'}


class Failure(Fence):
    error: str = Field(max_length=250)


@app.post('/v1/stages/{stage_id}/fail')
def fail(stage_id: str, body: Failure, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        stage = locked_stage(conn, stage_id, body)
        conn.execute("UPDATE workflow.stages SET status='failed' WHERE id=%s", (stage_id,))
        conn.execute("UPDATE workflow.jobs SET status='failed',stage='failed',error=%s WHERE id=%s", (body.error, stage['job_id']))
        snapshot(conn, stage['job_id'])
    return {'status': 'failed'}


@app.post('/v1/jobs/{job_id}/cancel')
def cancel(job_id: str, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        job = conn.execute('SELECT * FROM workflow.jobs WHERE id=%s FOR UPDATE', (job_id,)).fetchone()
        if not job:
            return {'status': 'cancelled'}
        if job['status'] not in TERMINAL:
            conn.execute("UPDATE workflow.jobs SET status='cancelled',stage='cancelled' WHERE id=%s", (job_id,))
            conn.execute("UPDATE workflow.stages SET status='cancelled',fence=fence+1 WHERE job_id=%s AND status!='completed'", (job_id,))
            snapshot(conn, job_id)
    return {'status': 'cancelled'}


class Reservation(Fence):
    call_id: str = Field(max_length=150)
    job_id: str
    stage_id: str
    upper_usd: Decimal = Field(ge=0, le=20, allow_inf_nan=False, max_digits=24, decimal_places=12)


@app.post('/v1/calls/reserve')
def reserve(body: Reservation, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        stage = locked_stage(conn, body.stage_id, body)
        if str(stage['job_id']) != body.job_id:
            raise HTTPException(409, 'Stage/job mismatch')
        old = conn.execute('SELECT * FROM workflow.calls WHERE call_id=%s', (body.call_id,)).fetchone()
        if old:
            if old['status'] == 'settled' and old['result'] is not None:
                return {'cached': old['result']}
            raise HTTPException(409, 'Call already admitted; uncertain calls are never automatically repeated')
        # One lock serializes every provider's admission across reviews and replicas.
        # Read all totals after acquiring it, so a concurrent commit is visible.
        conn.execute('SELECT pg_advisory_xact_lock(%s)', (BUDGET_LOCK,))
        try:
            config = BudgetConfig.from_env()
            lifetime = conn.execute('SELECT COALESCE(sum(reserved_usd),0) AS used FROM workflow.calls').fetchone()['used']
            used = conn.execute('SELECT COALESCE(sum(reserved_usd),0) AS used FROM workflow.calls WHERE job_id=%s', (body.job_id,)).fetchone()['used']
            daily = conn.execute("SELECT COALESCE(sum(reserved_usd),0) AS used FROM workflow.calls WHERE created_at>=date_trunc('day',now())").fetchone()['used']
            check_admission(config, body.upper_usd, lifetime, used, daily)
        except BudgetDenied as exc:
            raise HTTPException(429, exc.detail) from None
        except BudgetUnavailable:
            raise HTTPException(503, {'code': 'demo_budget_unavailable', 'message': 'Demo allowance is unavailable. New AI calls are blocked.', 'retryable': False}) from None
        conn.execute('INSERT INTO workflow.calls(call_id,job_id,stage_id,fence,reserved_usd) VALUES (%s,%s,%s,%s,%s)', (body.call_id, body.job_id, body.stage_id, body.fence, body.upper_usd))
    return {'admitted': True}


@app.get('/v1/budget')
def demo_budget(request: Request):
    authorize(request, 'orchestrator')
    try:
        config = BudgetConfig.from_env()
        with database() as conn:
            totals = conn.execute("""SELECT
                COALESCE(sum(reserved_usd) FILTER (WHERE status='settled'),0) AS allocated,
                COALESCE(sum(reserved_usd) FILTER (WHERE status IS DISTINCT FROM 'settled'),0) AS held
                FROM workflow.calls""").fetchone()
        return allowance(config, totals['allocated'], totals['held'])
    except Exception as exc:
        log.warning('demo allowance unavailable type=%s', type(exc).__name__)
        return unavailable_allowance()


class Settlement(StrictModel):
    call_id: str
    result: dict
    usage: dict


@app.post('/v1/calls/settle')
def settle(body: Settlement, request: Request):
    authorize(request, 'orchestrator')
    with database() as conn:
        # Retain the conservative reservation; do not pretend a provider invoice was reconciled.
        changed = conn.execute("UPDATE workflow.calls SET status='settled',result=%s,usage=%s WHERE call_id=%s AND status='reserved'", (Jsonb(body.result), Jsonb(body.usage), body.call_id)).rowcount
        if not changed:
            raise HTTPException(409, 'Call reservation missing or already settled')
    return {'status': 'settled'}


class HeldOutcome(Fence):
    call_id: str
    stage_id: str
    result: dict
    usage: dict


@app.post('/v1/calls/record-held')
def record_held(body: HeldOutcome, request: Request):
    """Retain diagnostic results without settling, refunding, or permitting replay."""
    authorize(request, 'orchestrator')
    with database() as conn:
        locked_stage(conn, body.stage_id, body)
        changed = conn.execute(
            "UPDATE workflow.calls SET result=%s,usage=%s WHERE call_id=%s AND stage_id=%s AND fence=%s AND status='reserved'",
            (Jsonb(body.result), Jsonb(body.usage), body.call_id, body.stage_id, body.fence)).rowcount
        if not changed:
            raise HTTPException(409, 'Current held call reservation not found')
    return {'status': 'reserved'}
