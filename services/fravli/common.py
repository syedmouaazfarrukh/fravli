"""Shared wire/security utilities; service schemas remain separately owned."""
import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
import time
import uuid
from contextlib import contextmanager
from typing import Literal

import httpx
import psycopg
from fastapi import HTTPException, Request
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field

log = logging.getLogger('fravli')
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
TERMINAL = {'completed', 'partial', 'failed', 'cancelled'}
API_URL = os.getenv('API_URL', 'http://api:8000')
ORCHESTRATOR_URL = os.getenv('ORCHESTRATOR_URL', 'http://orchestrator:8000')
MEDIA_STORE_URL = os.getenv('MEDIA_STORE_URL', 'http://media-store:8000')
AI_GATEWAY_URL = os.getenv('AI_GATEWAY_URL', 'http://ai-gateway:8000')
MAX_BYTES = int(os.getenv('MAX_UPLOAD_MB', '300')) * 1024 * 1024
MAX_DURATION = int(os.getenv('MAX_DURATION_SECONDS', '240'))


def uid():
    return str(uuid.uuid4())


def env_secret(name):
    value = os.environ.get(name, '')
    if len(value) < 32:
        raise RuntimeError(f'{name} must contain at least 32 characters')
    return value


def internal_headers(audience):
    return {'Authorization': f'Bearer {env_secret("INTERNAL_" + audience.upper() + "_TOKEN")}'}


def authorize(request: Request, audience):
    if not hmac.compare_digest(request.headers.get('authorization', ''), internal_headers(audience)['Authorization']):
        raise HTTPException(401, 'Internal authentication required')


def rpc(method, base, path, audience, **kwargs):
    with httpx.Client(timeout=kwargs.pop('timeout', 20), trust_env=False) as client:
        response = client.request(method, base + path, headers=internal_headers(audience), **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}


@contextmanager
def database():
    with psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row, connect_timeout=5) as conn:
        yield conn


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def capability(asset_id, operations=('read',), seconds=900, max_bytes=MAX_BYTES):
    payload = json.dumps({'asset': str(asset_id), 'ops': list(operations), 'exp': int(time.time()) + seconds,
                          'max_bytes': max_bytes}, sort_keys=True, separators=(',', ':')).encode()
    encoded = base64.urlsafe_b64encode(payload).rstrip(b'=').decode()
    signature = hmac.new(env_secret('MEDIA_SIGNING_KEY').encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return encoded + '.' + signature


def verify_capability(token, asset_id, operation):
    try:
        encoded, signature = token.split('.')
        expected = hmac.new(env_secret('MEDIA_SIGNING_KEY').encode(), encoded.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError()
        claims = json.loads(base64.urlsafe_b64decode(encoded + '=' * (-len(encoded) % 4)))
        if claims['exp'] <= time.time() or claims['asset'] != asset_id or operation not in claims['ops']:
            raise ValueError()
        return claims
    except (ValueError, KeyError, TypeError, binascii.Error, UnicodeDecodeError):
        raise HTTPException(403, 'Invalid or expired media capability') from None


def media_headers(token):
    return {'Authorization': 'Bearer ' + token}


def coverage(mode):
    simulated = mode == 'fixture'
    return [
        {'category': category, 'status': 'simulated' if simulated else 'partial',
         'reason': 'Fixture output is simulated; no AI analysis.' if simulated else 'Sampled frames only; brief and temporal defects can be missed.'}
        for category in ['character_consistency', 'continuity', 'visual_defect']
    ] + [{'category': category, 'status': 'unsupported', 'reason': 'No validated audiovisual detector in M1.'}
         for category in ['lip_sync', 'audio', 'story']]


def profiles():
    live = os.getenv('ENABLE_LIVE_AI', 'false').lower() == 'true'
    return [
        {'id': 'fixture', 'name': 'Demo fixture', 'description': 'Test the workflow with explicitly simulated findings. No AI or cost.',
         'available': True, 'mode': 'fixture', 'coverage': coverage('fixture')},
        {'id': 'openrouter-frames', 'name': 'OpenRouter · sampled frames',
         'description': 'Cloud visual baseline using Gemini Flash Lite through OpenRouter. Selected frames leave this device.',
         'available': live and os.getenv('ENABLE_OPENROUTER', 'false').lower() == 'true' and bool(os.getenv('OPENROUTER_MODEL')),
         'minimum_allowance_usd': os.getenv('OPENROUTER_CALL_RESERVATION_USD', '0.12'),
         'mode': 'live', 'coverage': coverage('live'), 'reason': None if live else 'Live inference is disabled by the operator.'},
        {'id': 'gemini-frames', 'name': 'Gemini · sampled frames', 'description': 'Cloud visual baseline; sends sampled frames to the configured Gemini model.',
         'minimum_allowance_usd': os.getenv('MODEL_CALL_RESERVATION_USD', '2'),
         'available': live and os.getenv('ENABLE_GEMINI', 'false').lower() == 'true' and bool(os.getenv('GEMINI_MODEL')),
         'mode': 'live', 'coverage': coverage('live'), 'reason': None if live else 'Live inference is disabled by the operator.'},
        {'id': 'ollama-vision', 'name': 'Ollama · local vision', 'description': 'Private configured image-capable Ollama model; sampled-frame coverage only.',
         'available': live and os.getenv('ENABLE_OLLAMA', 'false').lower() == 'true' and bool(os.getenv('OLLAMA_MODEL')), 'mode': 'live', 'coverage': coverage('live'),
         'reason': None if live else 'Live inference is disabled by the operator.'},
    ]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Issue(StrictModel):
    id: str = Field(default_factory=uid)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    category: Literal['character_consistency', 'continuity', 'visual_defect']
    severity: Literal['minor', 'critical']
    description: str = Field(min_length=10, max_length=700)
    evidence_ids: list[str] = Field(min_length=1, max_length=8)
    verification: Literal['simulated', 'baseline_unverified'] = 'baseline_unverified'


def validate_issues(raw, prepared, mode):
    evidence = {e['id']: e for e in prepared['evidence']}
    issues, seen = [], set()
    for item in raw:
        issue = Issue.model_validate(item)
        if issue.end_ms < issue.start_ms or issue.end_ms > prepared['duration_ms']:
            raise ValueError('Finding interval is outside the source timeline')
        if any(e not in evidence for e in issue.evidence_ids):
            raise ValueError('Finding references nonexistent evidence')
        if issue.category in {'continuity', 'character_consistency'} and len(set(issue.evidence_ids)) < 2:
            raise ValueError('Comparison findings require two evidence moments')
        if mode == 'fixture' and not issue.description.startswith('[SIMULATED]'):
            raise ValueError('Fixture findings must be explicitly simulated')
        if mode != 'fixture' and issue.verification == 'simulated':
            raise ValueError('Live findings cannot claim fixture verification')
        if not any(abs(evidence[e]['timestamp_ms'] - issue.start_ms) <= 1500 for e in issue.evidence_ids):
            raise ValueError('Finding must be localized near referenced evidence')
        key = (issue.category, issue.start_ms, issue.description.casefold())
        if key not in seen:
            issues.append(issue.model_dump())
            seen.add(key)
    return issues
