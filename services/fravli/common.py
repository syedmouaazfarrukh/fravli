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
    ] + [{'category': category, 'status': 'unsupported', 'reason': 'This review did not run a validated check for this category.'}
         for category in ['lip_sync', 'audio', 'story']]


def visual_verification_enabled(profile_id):
    return (profile_id in {'openrouter-frames', 'anthropic-frames'}
            and os.getenv('ENABLE_VISUAL_VERIFICATION', 'false').lower() == 'true')


def profile_allowance(profile_id, env_name):
    from .budget import money, decimal_string
    amount = money(os.getenv(env_name, '0.12'))
    return decimal_string(amount * (2 if visual_verification_enabled(profile_id) else 1))


def profiles():
    live = os.getenv('ENABLE_LIVE_AI', 'false').lower() == 'true'
    return [
        {'id': 'fixture', 'name': 'Demo fixture', 'description': 'Test the workflow with explicitly simulated findings. No AI or cost.',
         'available': True, 'mode': 'fixture', 'coverage': coverage('fixture')},
        {'id': 'openrouter-frames', 'name': 'OpenRouter · frames and dialogue',
         'description': 'Cloud review using Gemini Flash Lite through OpenRouter. Sampled frames and available automatic transcript leave this device.',
         'available': live and os.getenv('ENABLE_OPENROUTER', 'false').lower() == 'true' and bool(os.getenv('OPENROUTER_MODEL')),
         'minimum_allowance_usd': profile_allowance('openrouter-frames', 'OPENROUTER_CALL_RESERVATION_USD'),
         'mode': 'live', 'coverage': coverage('live'), 'reason': None if live else 'Live inference is disabled by the operator.'},
        {'id': 'gemini-frames', 'name': 'Gemini · frames and dialogue', 'description': 'Cloud review; sends sampled frames and available automatic transcript to the configured Gemini model.',
         'minimum_allowance_usd': os.getenv('MODEL_CALL_RESERVATION_USD', '2'),
         'available': live and os.getenv('ENABLE_GEMINI', 'false').lower() == 'true' and bool(os.getenv('GEMINI_MODEL')),
         'mode': 'live', 'coverage': coverage('live'), 'reason': None if live else 'Live inference is disabled by the operator.'},
        {'id': 'ollama-vision', 'name': 'Ollama · local vision', 'description': 'Private configured image-capable Ollama model; sampled-frame coverage only.',
         'available': live and os.getenv('ENABLE_OLLAMA', 'false').lower() == 'true' and bool(os.getenv('OLLAMA_MODEL')), 'mode': 'live', 'coverage': coverage('live'),
         'reason': None if live else 'Live inference is disabled by the operator.'},
        {'id': 'anthropic-frames', 'name': 'Anthropic · frames and dialogue',
         'description': 'Cloud review with Claude Haiku. Sampled frames and available transcript leave this device.',
         'available': live and os.getenv('ENABLE_ANTHROPIC', 'false').lower() == 'true' and bool(os.getenv('ANTHROPIC_MODEL')),
         'minimum_allowance_usd': profile_allowance('anthropic-frames', 'ANTHROPIC_CALL_RESERVATION_USD'),
         'mode': 'live', 'coverage': coverage('live'), 'reason': None if live else 'Live inference is disabled by the operator.'},
    ]


def context_evidence(prepared):
    """Text/signal evidence is distinct from image objects and never gets a media URL."""
    transcript = prepared.get('transcript', {})
    speech = [{'id': e['id'], 'timestamp_ms': e['start_ms'], 'end_ms': e['end_ms'],
               'kind': 'transcript', 'text': e['text']} for e in transcript.get('segments', [])]
    audio = [{'id': f'audio-{i}', 'timestamp_ms': e['start_ms'], 'end_ms': e['end_ms'],
              'kind': 'audio', 'text': e['description']} for i, e in enumerate(prepared.get('audio_analysis', {}).get('segments', []))]
    return speech + audio


def review_coverage(mode, prepared, usage, status):
    result = coverage(mode)
    if mode == 'fixture':
        return result
    audio = prepared.get('audio_analysis', {})
    transcript = prepared.get('transcript', {})
    for item in result:
        if item['category'] == 'lip_sync':
            item['reason'] = 'Mouth motion and speech alignment are not analyzed.'
        elif item['category'] == 'audio':
            item['status'] = 'partial' if audio.get('status') == 'partial' else 'unsupported'
            item['reason'] = audio.get('reason') or 'Audio signal checks were not run for this review.'
        elif item['category'] == 'story':
            checked = usage.get('story_analyzed') is True and transcript.get('status') == 'ready' and status in {'partial', 'completed'}
            item['status'] = 'partial' if checked else 'unsupported'
            item['reason'] = ('Sampled frames and an automatic transcript only; transcription can be wrong and wider episode context is absent.'
                              if checked else 'No completed transcript-based story review. Speech may be absent, disabled or unavailable.')
    return result


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Issue(StrictModel):
    id: str = Field(default_factory=uid)
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)
    category: Literal['character_consistency', 'continuity', 'visual_defect', 'audio', 'story']
    severity: Literal['minor', 'critical']
    description: str = Field(min_length=10, max_length=700)
    evidence_ids: list[str] = Field(min_length=1, max_length=8)
    verification: Literal['simulated', 'baseline_unverified'] = 'baseline_unverified'


def validate_issues(raw, prepared, mode):
    evidence = {e['id']: {**e, 'kind': 'frame'} for e in prepared['evidence']}
    evidence.update({e['id']: e for e in context_evidence(prepared)})
    issues, seen = [], set()
    for item in raw:
        issue = Issue.model_validate(item)
        if issue.end_ms < issue.start_ms or issue.end_ms > prepared['duration_ms']:
            raise ValueError('Finding interval is outside the source timeline')
        if any(e not in evidence for e in issue.evidence_ids):
            raise ValueError('Finding references nonexistent evidence')
        kinds = {evidence[e]['kind'] for e in issue.evidence_ids}
        if issue.category == 'story':
            if 'transcript' not in kinds or not kinds <= {'frame', 'transcript'}:
                raise ValueError('Story findings require transcript and optional image evidence only')
            if not any(evidence[e]['kind'] == 'transcript' and evidence[e]['timestamp_ms'] <= issue.start_ms <= evidence[e]['end_ms'] for e in issue.evidence_ids):
                raise ValueError('Story finding must start inside referenced transcript dialogue')
        if issue.category == 'audio' and kinds != {'audio'}:
            raise ValueError('Audio findings require signal evidence')
        if issue.category not in {'audio', 'story'} and kinds != {'frame'}:
            raise ValueError('Visual findings require image evidence')
        if issue.category in {'continuity', 'character_consistency'} and len(set(issue.evidence_ids)) < 2:
            raise ValueError('Comparison findings require two evidence moments')
        if issue.category in {'continuity', 'character_consistency'}:
            hashes = [evidence[e].get('sha256') for e in issue.evidence_ids]
            if all(hashes) and len(set(hashes)) < 2:
                raise ValueError('A visible change cannot be supported by byte-identical image evidence')
        if mode == 'fixture' and not issue.description.startswith('[SIMULATED]'):
            raise ValueError('Fixture findings must be explicitly simulated')
        if mode != 'fixture' and issue.verification == 'simulated':
            raise ValueError('Live findings cannot claim fixture verification')
        if not any(evidence[e]['timestamp_ms'] - 1500 <= issue.start_ms <= evidence[e].get('end_ms', evidence[e]['timestamp_ms']) + 1500 for e in issue.evidence_ids):
            raise ValueError('Finding must be localized near referenced evidence')
        key = (issue.category, issue.start_ms, issue.description.casefold())
        if key not in seen:
            issues.append(issue.model_dump())
            seen.add(key)
    return issues
