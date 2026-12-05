"""Volatile session BYOK contract. All services/provider boundaries are mocked."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services"))
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from unittest.mock import patch

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from fravli import ai_gateway, anthropic, api, common, connections, orchestrator

FAKE_KEY = 'sk-ant-unit-test-not-a-real-key-0000000000'
OTHER_KEY = 'sk-ant-unit-test-not-a-real-key-1111111111'


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setenv('ENABLE_SESSION_ANTHROPIC', 'true')
    monkeypatch.setenv('ENABLE_LIVE_AI', 'false')
    monkeypatch.setenv('INTERNAL_AI_TOKEN', 'x'*64)
    value = connections.CredentialStore()
    monkeypatch.setattr(ai_gateway, 'credential_store', value)
    return value


def test_volatile_store_isolated_bounded_expires_replaces_revokes(store):
    now = [1000]
    value = connections.CredentialStore(ttl=10, capacity=1, clock=lambda: now[0])
    state = value.save('a', SecretStr(FAKE_KEY))
    ident = value.status('a', internal=True)['connection_id']
    assert state['validation'] == 'not_tested' and state['connected']
    assert FAKE_KEY not in repr(value._entries)
    assert FAKE_KEY not in json.dumps(state) and 'connection_id' not in state
    with pytest.raises(HTTPException):
        value.resolve('b', ident)
    with pytest.raises(HTTPException) as full:
        value.save('b', SecretStr(OTHER_KEY))
    assert full.value.status_code == 429
    value.save('a', SecretStr(OTHER_KEY))
    with pytest.raises(HTTPException):
        value.resolve('a', ident)
    ident = value.status('a', internal=True)['connection_id']
    assert value.resolve('a', ident) == OTHER_KEY
    now[0] = 1010
    with pytest.raises(HTTPException):
        value.resolve('a', ident)
    assert not value._entries
    value.save('b', SecretStr(FAKE_KEY))
    value.delete('b')
    assert not value.status('b')['connected']


def test_gateway_shutdown_clears_keys(store):
    with TestClient(ai_gateway.app):
        store.save('a', SecretStr(FAKE_KEY))
        assert store.status('a')['connected']
    assert not store.status('a')['connected']


@pytest.fixture
def browser(store, monkeypatch):
    sessions = {'alice': {'id': 'owner-a', 'csrf': 'csrf-a'}, 'bob': {'id': 'owner-b', 'csrf': 'csrf-b'}}
    class DB:
        def execute(self, query, args):
            assert 'product.sessions WHERE secret_hash' in query
            self.row = next((v for k, v in sessions.items() if common.digest(k) == args[0]), None)
            return self
        def fetchone(self):
            return self.row
    @contextmanager
    def database():
        yield DB()
    monkeypatch.setattr(api, 'database', database)
    gateway = TestClient(ai_gateway.app)
    def rpc(method, base, path, audience, **kwargs):
        assert audience == 'ai' and base == common.AI_GATEWAY_URL
        response = gateway.request(method, path, headers={'Authorization': 'Bearer ' + 'x'*64}, **kwargs)
        response.raise_for_status()
        return response.json()
    monkeypatch.setattr(api, 'rpc', rpc)
    client = TestClient(api.app)
    client.cookies.set(api.COOKIE, 'alice')
    client.headers.update({'Origin': api.ORIGIN, 'X-CSRF-Token': 'csrf-a'})
    yield client
    client.close()
    gateway.close()


def test_browser_save_delete_is_private_csrf_protected_and_never_calls_provider(browser):
    with patch.object(anthropic, 'preflight') as count, patch.object(anthropic, 'review') as infer:
        response = browser.put('/api/connections/anthropic', json={'api_key': FAKE_KEY, 'consent': True})
        assert response.status_code == 200 and response.json()['connected']
        assert 'no-store' in response.headers['cache-control']
        assert FAKE_KEY not in response.text and 'connection_id' not in response.json()
        profile = next(p for p in browser.get('/api/profiles').json()['profiles'] if p['id'] == 'anthropic-frames')
        assert profile['available'] and profile['reason'] is None
        browser.cookies.set(api.COOKIE, 'bob')
        browser.headers['X-CSRF-Token'] = 'csrf-b'
        assert not browser.get('/api/connections/anthropic').json()['connected']
        assert browser.delete('/api/connections/anthropic').status_code == 200
        browser.cookies.set(api.COOKIE, 'alice')
        browser.headers['X-CSRF-Token'] = 'wrong'
        assert browser.delete('/api/connections/anthropic').status_code == 403
        assert browser.put('/api/connections/anthropic', json={'api_key':OTHER_KEY,'consent':True}).status_code == 403
        browser.headers['X-CSRF-Token'] = 'csrf-a'
        browser.headers['Origin'] = 'https://other.invalid'
        assert browser.delete('/api/connections/anthropic').status_code == 403
        browser.headers['Origin'] = api.ORIGIN
        assert browser.get('/api/connections/anthropic').json()['connected']
        assert not browser.delete('/api/connections/anthropic').json()['connected']
        count.assert_not_called()
        infer.assert_not_called()


@pytest.mark.parametrize('body', [FAKE_KEY, '{"api_key":"'+FAKE_KEY+'",', json.dumps({'api_key': FAKE_KEY, 'consent':False}), json.dumps({'api_key':[FAKE_KEY], 'consent':True}), json.dumps({'api_key':FAKE_KEY,'consent':True,'extra':FAKE_KEY}), FAKE_KEY*100, '['*1000+'0'+']'*1000])
def test_invalid_connection_requests_never_echo_secret(browser, body):
    response = browser.put('/api/connections/anthropic', content=body)
    assert response.status_code in {422,413}
    assert FAKE_KEY not in response.text


def test_no_session_no_connection_access(browser):
    browser.cookies.clear()
    for method in ('GET','PUT','DELETE'):
        response=browser.request(method,'/api/connections/anthropic',json={'api_key':FAKE_KEY,'consent':True} if method=='PUT' else None)
        assert response.status_code == 401
        assert FAKE_KEY not in response.text


def test_session_mode_never_falls_back_to_operator_key(store, monkeypatch):
    monkeypatch.setenv('ENABLE_ANTHROPIC','true')
    monkeypatch.setenv('ENABLE_LIVE_AI','true')
    monkeypatch.setenv('ANTHROPIC_MODEL',anthropic.MODEL)
    monkeypatch.setenv('ANTHROPIC_API_KEY',OTHER_KEY)
    for connection in (None, {'connected':False}):
        profile=next(p for p in common.profiles(connection) if p['id']=='anthropic-frames')
        assert not profile['available'] and profile['connection_source']=='session'
    monkeypatch.setenv('ENABLE_SESSION_ANTHROPIC','false')
    assert next(p for p in common.profiles() if p['id']=='anthropic-frames')['available']


def test_missing_or_replaced_bound_key_cannot_use_operator(store, monkeypatch):
    monkeypatch.setenv('ANTHROPIC_API_KEY',OTHER_KEY)
    store.save('a',SecretStr(FAKE_KEY))
    bound={'owner_id':'a','connection_id':store.status('a',internal=True)['connection_id']}
    with patch.object(ai_gateway,'credential_context',return_value=bound):
        assert ai_gateway.anthropic_options(None,bound)['api_key']==FAKE_KEY
        store.delete('a')
        with pytest.raises(HTTPException):
            ai_gateway.anthropic_options(None,bound)
        store.save('a',SecretStr(OTHER_KEY))
        with pytest.raises(HTTPException):
            ai_gateway.anthropic_options(None,bound)
    fresh=connections.CredentialStore()
    with pytest.raises(HTTPException):
        fresh.resolve('a',bound['connection_id'])


@pytest.mark.parametrize('change', [{'id':'other'}, {'asset_id':'other'}, {'profile_id':'fixture'}])
def test_authoritative_credential_context_rejects_mismatched_review(change, monkeypatch):
    job={'id':'review','asset_id':'asset','owner_id':'owner','profile_id':'anthropic-frames','input':{'connection_id':'bound'}}
    job.update(change)
    class DB:
        def execute(self,*args): return self
        def fetchone(self): return job
    @contextmanager
    def database(): yield DB()
    monkeypatch.setattr(orchestrator,'database',database)
    monkeypatch.setattr(orchestrator,'authorize',lambda *args:None)
    monkeypatch.setattr(orchestrator,'locked_stage',lambda *args:{'job_id':'review','kind':'review'})
    body=orchestrator.CredentialContext(worker='worker',fence=1,review_id='review',asset_id='asset',profile_id='anthropic-frames')
    with pytest.raises(HTTPException) as exc:
        orchestrator.credential_context('stage',body,None)
    assert exc.value.status_code==409


def test_fence_failure_stops_credential_lookup(monkeypatch):
    @contextmanager
    def database(): yield None
    monkeypatch.setattr(orchestrator,'database',database)
    monkeypatch.setattr(orchestrator,'authorize',lambda *args:None)
    with patch.object(orchestrator,'locked_stage',side_effect=HTTPException(409,'Stale lease')):
        with pytest.raises(HTTPException):
            orchestrator.credential_context('stage',orchestrator.CredentialContext(worker='w',fence=1,review_id='r',asset_id='a',profile_id='anthropic-frames'),None)


def test_command_stores_only_nonsecret_binding_and_rejects_secret_field():
    payload={'id':'r','asset_id':'a','owner_id':'o','source_key':'a/source','profile_id':'anthropic-frames','filename':'owned.mp4','connection_id':'immutable-id'}
    assert orchestrator.Command(**payload).model_dump()['connection_id']=='immutable-id'
    with pytest.raises(ValidationError):
        orchestrator.Command(**payload,api_key=FAKE_KEY)


def test_review_outbox_binds_connection_before_queue_without_key(monkeypatch, store):
    owner={'id':'owner-a','csrf':'csrf'}
    binding={'connected':True,'connection_id':'bound-at-admission'}
    queries=[]
    class DB:
        def execute(self, query, args=()):
            queries.append((query,args))
            if 'FROM product.reviews WHERE owner_id=' in query: self.row=None
            elif 'count(*)' in query: self.row={'n':0}
            else: self.row={'id':'owner-a'}
            return self
        def fetchone(self): return self.row
    @contextmanager
    def database(): yield DB()
    monkeypatch.setattr(api,'database',database)
    monkeypatch.setattr(api,'connection_rpc',lambda *a,**k:dict(binding))
    monkeypatch.setattr(api,'read_demo_budget',lambda:{})
    monkeypatch.setattr(api,'check_review_allowance',lambda *a:None)
    monkeypatch.setattr(api,'get_asset',lambda *a:{'status':'uploaded','source_key':'asset/source','filename':'owned.mp4'})
    request=type('Request',(),{'headers':{'idempotency-key':'test-idempotency'}})()
    result=api.review(api.StartReview(asset_id='asset',profile_id='anthropic-frames'),request,owner)
    command=next(args[1].obj for query,args in queries if 'INSERT INTO product.outbox' in query)
    assert command['connection_id']=='bound-at-admission'
    assert command['owner_id']=='owner-a' and command['id']==result['id']
    assert 'api_key' not in command and FAKE_KEY not in str(queries)
    # Later key replacement is not a mutable reference to "the current key".
    binding['connection_id']='replacement'
    assert command['connection_id']=='bound-at-admission'
