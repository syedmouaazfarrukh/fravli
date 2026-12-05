"""Bounded volatile credential storage, instantiated only by the AI gateway.

No database, disk, environment mutation, provider request or plaintext repr.
Browser APIs return a separate metadata projection, never this store's entries.
"""
from datetime import datetime, timezone
import json
import os
import re
import threading
import time
import uuid

from fastapi import HTTPException
from pydantic import SecretStr

from . import anthropic, errors


def enabled():
    return os.getenv('ENABLE_SESSION_ANTHROPIC', 'false').lower() == 'true'


def unavailable(*, held=False):
    return HTTPException(409, {**errors.detail('provider_connection_expired'), 'reservation_held': held})


async def key_payload(request):
    """Manual bounded parser: FastAPI validation must never echo secret input."""
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 2048:
            raise HTTPException(413, 'Connection request is too large')
    try:
        value = json.loads(data)
        if (not isinstance(value, dict) or set(value) != {'api_key', 'consent'}
                or value['consent'] is not True or not isinstance(value['api_key'], str)
                or not re.fullmatch(r'[A-Za-z0-9_-]{20,256}', value['api_key'])):
            raise ValueError()
        return SecretStr(value['api_key'])
    except (ValueError, KeyError, TypeError, UnicodeDecodeError, RecursionError):
        raise HTTPException(422, 'Enter a valid API key and accept the connection consent') from None


class CredentialStore:
    def __init__(self, *, ttl=8*3600, capacity=64, clock=time.time):
        self.ttl, self.capacity, self.clock = ttl, capacity, clock
        self._entries = {}
        self._lock = threading.RLock()

    def _prune(self):
        now = self.clock()
        for owner in list(self._entries):
            if self._entries[owner]['expiry'] <= now:
                del self._entries[owner]

    def prune(self):
        with self._lock:
            self._prune()

    def clear(self):
        with self._lock:
            self._entries.clear()

    def status(self, owner, *, internal=False):
        with self._lock:
            self._prune()
            entry = self._entries.get(owner) if enabled() else None
            result = {'enabled': enabled(), 'connected': bool(entry),
                      'expires_at': datetime.fromtimestamp(entry['expiry'], timezone.utc).isoformat() if entry else None,
                      'model': anthropic.MODEL, 'validation': 'not_tested',
                      'message': ('Key saved for this browser session; no live API test has run. Starting a review sends frames and transcript to Anthropic and may incur charges on your account.' if entry else
                                  'No key is connected for this browser session. Saving a key does not test it or generate a review.')}
            if internal:
                result['connection_id'] = entry['id'] if entry else None
            return result

    def save(self, owner, key):
        if not enabled():
            raise HTTPException(503, 'Session Anthropic connections are disabled')
        with self._lock:
            self._prune()
            if owner not in self._entries and len(self._entries) >= self.capacity:
                raise HTTPException(429, 'Connection capacity reached; try later or contact the demo owner')
            self._entries[owner] = {'id': str(uuid.uuid4()), 'secret': key,
                                    'expiry': self.clock() + self.ttl}
            return self.status(owner)

    def delete(self, owner):
        with self._lock:
            self._entries.pop(owner, None)
            return self.status(owner)

    def resolve(self, owner, connection_id, *, held=False):
        with self._lock:
            self._prune()
            entry = self._entries.get(owner)
            if not enabled() or not entry or not connection_id or entry['id'] != connection_id:
                raise unavailable(held=held)
            return entry['secret'].get_secret_value()
