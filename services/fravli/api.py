"""Session-owned browser API and product-schema transactional outbox."""
import asyncio
import hmac
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import PurePath
from urllib.parse import urlsplit
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from psycopg.types.json import Jsonb
from pydantic import Field

from .common import (MAX_BYTES, MAX_DURATION, AI_GATEWAY_URL, API_URL, ORCHESTRATOR_URL, MEDIA_STORE_URL, TERMINAL, StrictModel,
                     authorize, capability, coverage, review_coverage, context_evidence, image_evidence, database, digest, log, media_headers, profiles, rpc, uid)

from .budget import money, BudgetUnavailable, unavailable_allowance
from .errors import detail
from . import connections

ORIGIN = os.getenv('APP_ORIGIN', 'http://localhost:18730').rstrip('/')


def browser_origins(configured_origin):
    """Accept explicit loopback aliases only for a configured local deployment."""
    allowed = {configured_origin}
    parsed = urlsplit(configured_origin)
    if (parsed.scheme in {'http', 'https'}
            and parsed.hostname in {'localhost', '127.0.0.1'}
            and parsed.username is None and parsed.password is None
            and not parsed.path and not parsed.query and not parsed.fragment):
        port = f':{parsed.port}' if parsed.port is not None else ''
        allowed.update(f'{parsed.scheme}://{host}{port}' for host in ('localhost', '127.0.0.1'))
    return frozenset(allowed)


ALLOWED_ORIGINS = browser_origins(ORIGIN)
COOKIE = 'fravli_session'
UPLOAD_SLOT = asyncio.Semaphore(1)
RETENTION_DAYS = int(os.getenv('RETENTION_DAYS', '7'))


def valid_id(value):
    try:
        return str(UUID(value))
    except ValueError:
        raise HTTPException(404, 'Not found') from None


def owner(request: Request):
    secret = request.cookies.get(COOKIE, '')
    if not secret:
        raise HTTPException(401, 'Create a guest session first')
    with database() as conn:
        row = conn.execute('SELECT * FROM product.sessions WHERE secret_hash=%s AND expires_at>now()', (digest(secret),)).fetchone()
    if not row:
        raise HTTPException(401, 'Guest session expired')
    if request.method not in {'GET', 'HEAD', 'OPTIONS'}:
        if request.headers.get('origin') not in ALLOWED_ORIGINS:
            raise HTTPException(403, 'Request origin does not match this deployment')
        if not hmac.compare_digest(request.headers.get('x-csrf-token', ''), row['csrf']):
            raise HTTPException(403, 'Invalid CSRF token')
    return row


def get_asset(conn, asset_id, session):
    row = conn.execute('SELECT * FROM product.assets WHERE id=%s AND owner_id=%s AND NOT deleted', (valid_id(asset_id), session['id'])).fetchone()
    if not row:
        raise HTTPException(404, 'Asset not found')
    return row


def get_review(conn, review_id, session):
    row = conn.execute('SELECT r.*,a.filename,a.metadata FROM product.reviews r JOIN product.assets a ON a.id=r.asset_id WHERE r.id=%s AND r.owner_id=%s AND NOT a.deleted', (valid_id(review_id), session['id'])).fetchone()
    if not row:
        raise HTTPException(404, 'Review not found')
    return row


def public_review(row):
    prepared = row['prepared']
    from .episode import public_assessments, RUBRIC_VERSION
    return {'id': str(row['id']), 'asset_id': str(row['asset_id']), 'filename': row['filename'],
            'profile_id': row['profile_id'], 'status': row['status'], 'stage': row['stage'],
            'duration_ms': prepared.get('duration_ms'), 'mode': row['mode'], 'coverage': review_coverage(row['mode'], prepared, row['usage'], row['status']),
            'created_at': row['created_at'].isoformat(), 'updated_at': row['updated_at'].isoformat(),
            'error': row['error'], 'usage': row['usage'], 'issues': row['issues'],
            'assessments': public_assessments(row['mode'], row['usage'], row['status']), 'rating_rubric_version': RUBRIC_VERSION,
            'media_ready': bool(prepared.get('proxy_key')), 'metadata': {k: prepared[k] for k in ['width','height','rotation','source_start_ms','audio_offset_ms'] if k in prepared},
            'transcript': prepared.get('transcript'), 'audio_analysis': prepared.get('audio_analysis'),
            'evidence': [{k: e[k] for k in ['id','timestamp_ms','width','height','sha256'] if k in e} for e in image_evidence(prepared)] + context_evidence(prepared)}


def maintenance():
    with database() as conn:
        conn.execute("UPDATE product.assets SET deleted=true,cleanup_pending=true,status='deleted' WHERE NOT deleted AND created_at < now()-(%s * interval '1 day')", (RETENTION_DAYS,))
        conn.execute("UPDATE product.reviews r SET status='cancelled',stage='cancelled',cancel_pending=true WHERE status NOT IN ('completed','partial','failed','cancelled') AND EXISTS(SELECT 1 FROM product.assets a WHERE a.id=r.asset_id AND a.deleted)")
        pending = conn.execute('SELECT o.*,r.status FROM product.outbox o JOIN product.reviews r ON r.id=o.review_id WHERE NOT o.delivered AND o.next_attempt<=now() ORDER BY o.id LIMIT 8').fetchall()
    for row in pending:
        try:
            if row['status'] != 'cancelled':
                rpc('POST', ORCHESTRATOR_URL, '/v1/jobs', 'orchestrator', json=row['command'], timeout=5)
            with database() as conn:
                conn.execute('UPDATE product.outbox SET delivered=true WHERE id=%s', (row['id'],))
        except (httpx.HTTPError, OSError):
            with database() as conn:
                conn.execute("UPDATE product.outbox SET attempts=attempts+1,next_attempt=now()+interval '5 seconds' WHERE id=%s", (row['id'],))
    with database() as conn:
        cancellations = conn.execute('SELECT id FROM product.reviews WHERE cancel_pending LIMIT 8').fetchall()
        deletions = conn.execute('SELECT id FROM product.assets WHERE cleanup_pending LIMIT 8').fetchall()
    for row in cancellations:
        try:
            rpc('POST', ORCHESTRATOR_URL, '/v1/jobs/' + str(row['id']) + '/cancel', 'orchestrator', timeout=5)
            with database() as conn:
                conn.execute('UPDATE product.reviews SET cancel_pending=false WHERE id=%s', (row['id'],))
        except (httpx.HTTPError, OSError):
            pass
    for row in deletions:
        try:
            aid = str(row['id'])
            with httpx.Client(timeout=5, trust_env=False) as client:
                result = client.delete(MEDIA_STORE_URL + '/v1/assets/' + aid, headers=media_headers(capability(aid, ('delete',))))
                result.raise_for_status()
            with database() as conn:
                conn.execute('UPDATE product.assets SET cleanup_pending=false WHERE id=%s', (aid,))
        except (httpx.HTTPError, OSError):
            pass


async def background():
    while True:
        try:
            await asyncio.to_thread(maintenance)
        except Exception as exc:
            log.warning('product maintenance failed type=%s', type(exc).__name__)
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


app = FastAPI(title='Fravli API', version='0.1.0', lifespan=lifespan, docs_url=None, redoc_url=None)


class UploadBodyLimit:
    def __init__(self, app):
        self.app=app

    async def __call__(self, scope, receive, send):
        if scope['type']!='http' or scope.get('path')!='/api/assets' or scope.get('method')!='POST':
            return await self.app(scope,receive,send)
        received=0
        async def bounded_receive():
            nonlocal received
            message=await receive()
            if message['type']=='http.request':
                received+=len(message.get('body',b''))
                if received>MAX_BYTES+1024*1024:
                    raise HTTPException(413,'Upload exceeds configured byte limit')
            return message
        await self.app(scope,bounded_receive,send)


app.add_middleware(UploadBodyLimit)


@app.middleware('http')
async def limits(request, call_next):
    # Check before the multipart parser spools data. Browsers set Content-Length on File uploads.
    if request.url.path == '/api/assets' and request.method == 'POST':
        length = request.headers.get('content-length')
        if not length or not length.isdigit():
            return Response('Content-Length required', status_code=411)
        if int(length) > MAX_BYTES + 1024 * 1024:
            return Response('Upload exceeds configured limit', status_code=413)
    if request.url.path == '/api/assets' and request.method == 'POST':
        try:
            await asyncio.to_thread(owner, request)
        except HTTPException as exc:
            return JSONResponse({'detail':exc.detail}, status_code=exc.status_code)
    if request.url.path == '/api/assets' and request.method == 'POST':
        if UPLOAD_SLOT.locked():
            return JSONResponse({'detail':'Another upload is being stored; please retry shortly'},status_code=429)
        async with UPLOAD_SLOT:
            response = await call_next(request)
    else:
        response = await call_next(request)
    response.headers['Cache-Control'] = 'private, no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


@app.get('/health/live')
@app.get('/api/health/live')
def live():
    return {'status': 'ok', 'service': 'api'}


@app.get('/health/ready')
@app.get('/api/health/ready')
def ready():
    with database() as conn:
        conn.execute('SELECT 1 FROM product.sessions LIMIT 1')
    return {'status': 'ok'}


@app.get('/api/session')
def session(request: Request, response: Response):
    secret = request.cookies.get(COOKIE, '')
    with database() as conn:
        row = conn.execute('SELECT * FROM product.sessions WHERE secret_hash=%s AND expires_at>now()', (digest(secret),)).fetchone() if secret else None
        if not row:
            secret, csrf, sid = secrets.token_urlsafe(40), secrets.token_urlsafe(32), uid()
            row = conn.execute("INSERT INTO product.sessions(id,secret_hash,csrf,expires_at) VALUES (%s,%s,%s,now()+(%s*interval '1 day')) RETURNING *", (sid,digest(secret),csrf,RETENTION_DAYS)).fetchone()
            response.set_cookie(COOKIE, secret, max_age=RETENTION_DAYS*86400, httponly=True, samesite='strict', secure=os.getenv('COOKIE_SECURE','false').lower() == 'true', path='/')
    return {'csrf_token': row['csrf'], 'expires_at': row['expires_at'].isoformat(), 'mode': 'guest'}


def connection_rpc(method, session, *, json=None, internal=False):
    if not connections.enabled():
        if method == 'GET':
            return {'enabled': False, 'connected': False, 'expires_at': None,
                    'model': connections.anthropic.MODEL, 'validation': 'not_tested',
                    'message': 'Session Anthropic connections are disabled.'}
        raise HTTPException(503, 'Session Anthropic connections are disabled')
    path = '/v1/connections/anthropic/' + str(session['id'])
    if internal:
        path += '/binding'
    try:
        result = rpc(method, AI_GATEWAY_URL, path, 'ai', **({'json': json} if json is not None else {}))
        if not internal:
            result = {k: result[k] for k in ('enabled', 'connected', 'expires_at', 'model', 'validation', 'message')}
        return result
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 429:
            raise HTTPException(429, 'Connection capacity reached; try later or contact the demo owner') from None
        raise HTTPException(503, 'The connection could not be saved or checked. Please try again later.') from None
    except (httpx.HTTPError, KeyError, TypeError):
        raise HTTPException(503, 'The connection service is unavailable. Please try again later.') from None


@app.get('/api/connections/anthropic')
def get_anthropic_connection(response: Response, session=Depends(owner)):
    response.headers['Cache-Control'] = 'no-store'
    return connection_rpc('GET', session)


@app.put('/api/connections/anthropic')
async def save_anthropic_connection(request: Request, response: Response, session=Depends(owner)):
    key = await connections.key_payload(request)
    response.headers['Cache-Control'] = 'no-store'
    return connection_rpc('PUT', session, json={'api_key': key.get_secret_value(), 'consent': True})


@app.delete('/api/connections/anthropic')
def delete_anthropic_connection(response: Response, session=Depends(owner)):
    response.headers['Cache-Control'] = 'no-store'
    return connection_rpc('DELETE', session)


@app.get('/api/profiles')
def get_profiles(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    connection = None
    if request.cookies.get(COOKIE) and connections.enabled():
        session_owner = owner(request)
        try:
            connection = connection_rpc('GET', session_owner)
        except HTTPException as exc:
            if exc.status_code != 503:
                raise
    return {'profiles': profiles(connection), 'limits': {'max_duration_seconds': MAX_DURATION}}



def read_demo_budget():
    try:
        value = rpc('GET', ORCHESTRATOR_URL, '/v1/budget', 'orchestrator', timeout=5)
        if value.get('status') not in {'available', 'exhausted', 'expired', 'unavailable'}:
            raise ValueError('Invalid allowance response')
        for field in ('limit_usd', 'allocated_usd', 'held_usd', 'remaining_usd', 'per_review_limit_usd'):
            money(value[field])
        return value
    except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError, AttributeError):
        return unavailable_allowance()


@app.get('/api/demo-budget')
def demo_budget(session=Depends(owner)):
    return read_demo_budget()


def check_review_allowance(profile, budget):
    if profile['id'] not in {'openrouter-frames', 'gemini-frames', 'openrouter-episode', 'anthropic-frames'}:
        return
    code = {'expired': 'demo_expired', 'exhausted': 'demo_budget_exhausted',
            'unavailable': 'budget_unavailable'}.get(budget.get('status'))
    try:
        required = money(profile['minimum_allowance_usd'])
        if required <= 0:
            code = 'budget_unavailable'
        elif not code and money(budget['remaining_usd']) < required:
            code = 'demo_budget_exhausted'
        elif not code and money(budget['per_review_limit_usd']) < required:
            code = 'review_budget_exceeded'
    except (BudgetUnavailable, KeyError, TypeError):
        code = 'budget_unavailable'
    if code:
        raise HTTPException(503 if code == 'budget_unavailable' else 402, detail(code))


@app.post('/api/assets', status_code=201)
async def upload(request: Request, file: UploadFile = File(...), session=Depends(owner)):
    aid = uid()
    first = await file.read(32)
    if not ((len(first) > 12 and first[4:8] == b'ftyp') or first.startswith(b'\x1a\x45\xdf\xa3')):
        raise HTTPException(415, 'Upload an MP4, MOV or WebM video')
    filename = PurePath((file.filename or 'video.mp4').replace('\\','/')).name[:180]
    source_key = aid + '/source.bin'
    with database() as conn:
        conn.execute('SELECT id FROM product.sessions WHERE id=%s FOR UPDATE', (session['id'],))
        count = conn.execute('SELECT count(*) AS n FROM product.assets WHERE owner_id=%s AND NOT deleted', (session['id'],)).fetchone()['n']
        if count >= 25:
            raise HTTPException(429, 'This guest session has reached its upload limit; delete an earlier video')
        conn.execute('INSERT INTO product.assets(id,owner_id,filename,source_key,status) VALUES (%s,%s,%s,%s,%s)', (aid, session['id'], filename, source_key, 'uploading'))
    size = len(first)
    async def stream():
        nonlocal size
        yield first
        while chunk := await file.read(65536):
            size += len(chunk)
            if size > MAX_BYTES:
                raise HTTPException(413, 'Upload exceeds configured byte limit')
            yield chunk
    try:
        async with httpx.AsyncClient(timeout=120, trust_env=False) as client:
            result = await client.put(MEDIA_STORE_URL + '/v1/objects/' + source_key,
                                      headers=media_headers(capability(aid, ('write',))), content=stream())
            if result.status_code == 413:
                raise HTTPException(413, 'Upload exceeds configured byte limit')
            result.raise_for_status()
        with database() as conn:
            conn.execute("UPDATE product.assets SET status='uploaded',metadata=%s WHERE id=%s", (Jsonb(result.json()),aid))
    except Exception as exc:
        with database() as conn:
            conn.execute("UPDATE product.assets SET deleted=true,cleanup_pending=true,status='deleted' WHERE id=%s", (aid,))
        if isinstance(exc, HTTPException):
            raise
        log.warning('upload failed type=%s', type(exc).__name__)
        raise HTTPException(503, 'Upload could not be stored; please retry') from None
    finally:
        await file.close()
    return {'id': aid, 'filename': filename, 'status': 'uploaded'}


class StartReview(StrictModel):
    asset_id: str
    profile_id: str


@app.post('/api/reviews', status_code=202)
def review(body: StartReview, request: Request, session=Depends(owner)):
    idem = request.headers.get('idempotency-key', '')
    if not 8 <= len(idem) <= 150:
        raise HTTPException(400, 'An Idempotency-Key of 8–150 characters is required')
    connection = connection_rpc('GET', session, internal=True) if body.profile_id == 'anthropic-frames' and connections.enabled() else None
    profile = next((p for p in profiles(connection) if p['id'] == body.profile_id), None)
    if not profile or not profile['available']:
        raise HTTPException(422, 'Review profile is unavailable')
    # Replay existing requests before checking the current allowance. This read is
    # repeated under the owner lock below; no network call holds a product lock.
    with database() as conn:
        old = conn.execute('SELECT * FROM product.reviews WHERE owner_id=%s AND idempotency_key=%s', (session['id'],idem)).fetchone()
        if old:
            if str(old['asset_id']) != body.asset_id or old['profile_id'] != body.profile_id:
                raise HTTPException(409, 'Idempotency key already identifies a different review request')
            return {'id': str(old['id'])}
    if profile['id'] in {'openrouter-frames', 'gemini-frames', 'openrouter-episode', 'anthropic-frames'}:
        check_review_allowance(profile, read_demo_budget())
    with database() as conn:
        # Serialize admission/idempotency for this owner without locking network operations.
        conn.execute('SELECT id FROM product.sessions WHERE id=%s FOR UPDATE', (session['id'],))
        asset = get_asset(conn, body.asset_id, session)
        old = conn.execute('SELECT * FROM product.reviews WHERE owner_id=%s AND idempotency_key=%s', (session['id'],idem)).fetchone()
        if old:
            if str(old['asset_id']) != body.asset_id or old['profile_id'] != body.profile_id:
                raise HTTPException(409, 'Idempotency key already identifies a different review request')
            return {'id': str(old['id'])}
        if asset['status'] != 'uploaded':
            raise HTTPException(409, 'Upload is not ready')
        conn.execute('SELECT pg_advisory_xact_lock(18730004)')
        queued = conn.execute("SELECT count(*) AS n FROM product.reviews WHERE status NOT IN ('completed','partial','failed','cancelled')").fetchone()['n']
        if queued >= 11:
            raise HTTPException(429, 'Review queue is full; please try later')
        rid = uid()
        conn.execute('INSERT INTO product.reviews(id,owner_id,asset_id,profile_id,mode,coverage,idempotency_key) VALUES (%s,%s,%s,%s,%s,%s,%s)', (rid,session['id'],body.asset_id,body.profile_id,profile['mode'],Jsonb(profile['coverage']),idem))
        command = {'schema_version':1,'id':rid,'asset_id':body.asset_id,'owner_id':str(session['id']),'source_key':asset['source_key'],'profile_id':body.profile_id,'filename':asset['filename']}
        if connection and connection.get('connected'):
            command['connection_id'] = connection['connection_id']
        conn.execute('INSERT INTO product.outbox(review_id,command) VALUES (%s,%s)', (rid,Jsonb(command)))
    return {'id': rid}


@app.get('/api/reviews')
def reviews(session=Depends(owner)):
    with database() as conn:
        rows = conn.execute('SELECT r.*,a.filename,a.metadata FROM product.reviews r JOIN product.assets a ON a.id=r.asset_id WHERE r.owner_id=%s AND NOT a.deleted ORDER BY r.created_at DESC LIMIT 100', (session['id'],)).fetchall()
    return {'reviews': [public_review(row) for row in rows]}


@app.get('/api/reviews/{review_id}')
def get_review_route(review_id: str, session=Depends(owner)):
    with database() as conn:
        return public_review(get_review(conn, review_id, session))


@app.get('/api/reviews/{review_id}/issues')
def issues(review_id: str, session=Depends(owner)):
    with database() as conn:
        row = get_review(conn, review_id, session)
    return {'issues': row['issues']}


@app.post('/api/reviews/{review_id}/cancel')
def cancel(review_id: str, session=Depends(owner)):
    with database() as conn:
        row = get_review(conn, review_id, session)
        if row['status'] not in TERMINAL:
            conn.execute("UPDATE product.reviews SET status='cancelled',stage='cancelled',cancel_pending=true,updated_at=now() WHERE id=%s", (review_id,))
            return {'id':review_id,'status':'cancelled'}
    return {'id':review_id,'status':row['status']}


@app.delete('/api/assets/{asset_id}')
def delete(asset_id: str, session=Depends(owner)):
    with database() as conn:
        get_asset(conn, asset_id, session)
        conn.execute("UPDATE product.assets SET deleted=true,cleanup_pending=true,status='deleted' WHERE id=%s", (asset_id,))
        conn.execute("UPDATE product.reviews SET status='cancelled',stage='cancelled',cancel_pending=true WHERE asset_id=%s AND status NOT IN ('completed','partial','failed','cancelled')", (asset_id,))
    return {'id':asset_id,'status':'deleted'}


def proxy_media(key, asset_id, request):
    client = httpx.Client(timeout=30, trust_env=False)
    headers = media_headers(capability(asset_id, ('read',)))
    if request.headers.get('range'):
        headers['Range'] = request.headers['range']
    try:
        result = client.send(client.build_request('GET', MEDIA_STORE_URL + '/v1/objects/' + key, headers=headers), stream=True)
    except httpx.HTTPError:
        client.close()
        raise HTTPException(503, 'Media is temporarily unavailable') from None
    if result.status_code not in (200,206):
        status = result.status_code
        extra = {'Content-Range': result.headers['content-range']} if 'content-range' in result.headers else {}
        result.close(); client.close()
        raise HTTPException(status if status in (404,410,416) else 503, 'Media unavailable', headers=extra)
    def chunks():
        try:
            yield from result.iter_bytes(65536)
        finally:
            result.close(); client.close()
    forwarded = {k:v for k,v in result.headers.items() if k in {'content-type','content-length','content-range','accept-ranges'}}
    return StreamingResponse(chunks(), status_code=result.status_code, headers=forwarded)


@app.get('/api/assets/{asset_id}/media')
def media(asset_id: str, request: Request, session=Depends(owner)):
    with database() as conn:
        get_asset(conn, asset_id, session)
        row = conn.execute("SELECT prepared FROM product.reviews WHERE asset_id=%s AND prepared ? 'proxy_key' ORDER BY created_at DESC LIMIT 1", (asset_id,)).fetchone()
    if not row:
        raise HTTPException(409, 'Playback is being prepared')
    return proxy_media(row['prepared']['proxy_key'], asset_id, request)


@app.get('/api/evidence/{evidence_id}')
def evidence(evidence_id: str, request: Request, session=Depends(owner)):
    with database() as conn:
        rows = conn.execute('SELECT r.asset_id,r.prepared FROM product.reviews r JOIN product.assets a ON a.id=r.asset_id WHERE r.owner_id=%s AND NOT a.deleted', (session['id'],)).fetchall()
    for row in rows:
        for item in image_evidence(row['prepared']):
            if item['id'] == evidence_id:
                return proxy_media(item['key'], str(row['asset_id']), request)
    raise HTTPException(404, 'Evidence not found')


@app.post('/internal/v1/publications')
def publish(payload: dict, request: Request):
    authorize(request, 'api')
    with database() as conn:
        row = conn.execute('SELECT r.*,a.deleted FROM product.reviews r JOIN product.assets a ON a.id=r.asset_id WHERE r.id=%s FOR UPDATE OF r', (valid_id(payload['id']),)).fetchone()
        if not row:
            raise HTTPException(404, 'Review not found')
        if row['deleted'] or row['status'] == 'cancelled' or payload['version'] <= row['version']:
            return {'status':'acknowledged'}
        if str(row['asset_id']) != payload['asset_id'] or row['profile_id'] != payload['profile_id']:
            raise HTTPException(409, 'Publication association mismatch')
        conn.execute('UPDATE product.reviews SET status=%s,stage=%s,prepared=%s,issues=%s,usage=%s,error=%s,version=%s,updated_at=now() WHERE id=%s',
                     (payload['status'],payload['stage'],Jsonb(payload['prepared']),Jsonb(payload['issues']),Jsonb(payload['usage']),payload['error'],payload['version'],row['id']))
    return {'status':'acknowledged'}
