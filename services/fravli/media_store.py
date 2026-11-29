"""Private immutable object service. No worker mounts its storage volume."""
import asyncio
import hashlib
import os
import re
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse

from .common import MAX_BYTES, verify_capability

app = FastAPI(title='Fravli private media store', docs_url=None, redoc_url=None)
ROOT = Path(os.getenv('MEDIA_ROOT', '/data/media'))
KEY = re.compile(r'^[a-f0-9-]{36}/[a-zA-Z0-9_-]{1,90}\.(?:bin|mp4|jpg|json)$')
locks = {}


def asset_lock(asset):
    return locks.setdefault(asset, asyncio.Lock())


def parse_range(value, size):
    if not value:
        return 0, size - 1, False
    match = re.fullmatch(r'bytes=(\d*)-(\d*)', value)
    if not match or not any(match.groups()):
        raise ValueError('Only a single byte range is supported')
    first, last = match.groups()
    if not first:
        count = int(last)
        if count <= 0:
            raise ValueError('Invalid suffix range')
        start, end = max(0, size - count), size - 1
    else:
        start, end = int(first), min(int(last), size - 1) if last else size - 1
    if start > end or start >= size:
        raise ValueError('Unsatisfiable range')
    return start, end, True


def authorize(request, key, op):
    if not KEY.fullmatch(key):
        raise HTTPException(400, 'Invalid object key')
    asset = key.split('/')[0]
    bearer = request.headers.get('authorization', '')
    if not bearer.startswith('Bearer '):
        raise HTTPException(401, 'Media capability required')
    claims = verify_capability(bearer[7:], asset, op)
    if (ROOT / '.tombstones' / asset).exists():
        raise HTTPException(410, 'Asset deleted')
    return claims


@app.get('/health/live')
def live():
    return {'status': 'ok'}


@app.get('/health/ready')
def ready():
    ROOT.mkdir(parents=True, exist_ok=True)
    if not os.access(ROOT, os.W_OK):
        raise HTTPException(503, 'Media volume not writable')
    return {'status': 'ok'}


@app.put('/v1/objects/{key:path}')
async def put(key: str, request: Request):
    claims = authorize(request, key, 'write')
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / '.tmp').mkdir(exist_ok=True)
    # A conservative free-space reserve prevents a large upload from filling the VM.
    if shutil.disk_usage(ROOT).free < int(os.getenv('MEDIA_MIN_FREE_MB', '512')) * 1024 * 1024:
        raise HTTPException(507, 'Media storage is nearly full')
    fd, tmp = tempfile.mkstemp(dir=ROOT / '.tmp')
    size, hasher = 0, hashlib.sha256()
    try:
        with os.fdopen(fd, 'wb') as out:
            async for chunk in request.stream():
                size += len(chunk)
                if size > min(claims['max_bytes'], MAX_BYTES):
                    raise HTTPException(413, 'Object exceeds byte limit')
                out.write(chunk)
                hasher.update(chunk)
            out.flush()
            os.fsync(out.fileno())
        if size == 0:
            raise HTTPException(422, 'Empty object')
        checksum = hasher.hexdigest()
        expected = request.headers.get('x-content-sha256')
        if expected and expected != checksum:
            raise HTTPException(422, 'Content checksum mismatch')
        async with asset_lock(key.split('/')[0]):
            authorize(request, key, 'write')  # fence deletion during upload
            target = ROOT / key
            target.parent.mkdir(exist_ok=True)
            if target.exists():
                with target.open('rb') as existing:
                    existing_hash = hashlib.file_digest(existing, 'sha256').hexdigest()
                if existing_hash != checksum:
                    raise HTTPException(409, 'Immutable object already exists')
            else:
                os.replace(tmp, target)
        return {'key': key, 'size': size, 'sha256': checksum}
    finally:
        Path(tmp).unlink(missing_ok=True)


@app.get('/v1/objects/{key:path}')
def get(key: str, request: Request):
    authorize(request, key, 'read')
    path = ROOT / key
    if not path.is_file():
        raise HTTPException(404, 'Object not found')
    size = path.stat().st_size
    try:
        start, end, ranged = parse_range(request.headers.get('range'), size)
    except ValueError:
        raise HTTPException(416, 'Unsatisfiable range', headers={'Content-Range': f'bytes */{size}'}) from None
    # Open before streaming so a concurrent deletion cannot turn a response into a server error.
    source = path.open('rb')
    def chunks():
        try:
            source.seek(start)
            remaining = end - start + 1
            while remaining:
                block = source.read(min(65536, remaining))
                if not block:
                    break
                remaining -= len(block)
                yield block
        finally:
            source.close()
    headers = {'Accept-Ranges': 'bytes', 'Content-Length': str(end - start + 1), 'Cache-Control': 'private, no-store'}
    if ranged:
        headers['Content-Range'] = f'bytes {start}-{end}/{size}'
    content_type = {'mp4': 'video/mp4', 'jpg': 'image/jpeg', 'json': 'application/json'}.get(path.suffix[1:], 'application/octet-stream')
    return StreamingResponse(chunks(), status_code=206 if ranged else 200, media_type=content_type, headers=headers)


@app.delete('/v1/assets/{asset}')
async def delete(asset: str, request: Request):
    # Tombstones are durable and make all older write grants permanently invalid.
    token = request.headers.get('authorization', '').removeprefix('Bearer ')
    verify_capability(token, asset, 'delete')
    if not re.fullmatch(r'[a-f0-9-]{36}', asset):
        raise HTTPException(400, 'Invalid asset')
    async with asset_lock(asset):
        tombstones = ROOT / '.tombstones'
        tombstones.mkdir(parents=True, exist_ok=True)
        marker = tombstones / asset
        with marker.open('wb') as out:
            out.write(b'deleted')
            out.flush()
            os.fsync(out.fileno())
        try:
            shutil.rmtree(ROOT / asset)
        except FileNotFoundError:
            pass
        except OSError:
            # Keep the tombstone in place and let the API's durable cleanup queue retry.
            raise HTTPException(503, 'Physical media cleanup failed; access remains revoked') from None
    return {'status': 'deleted'}
