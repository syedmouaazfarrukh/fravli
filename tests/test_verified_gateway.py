"""Mocked gateway verification admission/order contracts; no cloud requests."""
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from fravli import ai_gateway, common, verification


def issue():
    return {'id': 'candidate', 'start_ms': 5000, 'end_ms': 5000,
            'category': 'character_consistency', 'severity': 'minor',
            'description': 'The accessory disappears between the cited images.',
            'evidence_ids': ['before', 'after'], 'verification': 'baseline_unverified'}


def verdict(**changes):
    return {'candidate_id': 'candidate', 'verdict': 'supported',
            'before_observation': 'before shows the relevant detail clearly.',
            'after_observation': 'after shows the same region without the detail.',
            'claim_type':'disappearance', 'before_region':'clear', 'after_region':'clear',
            'before_presence':'present', 'after_presence':'absent',
            'before_attribute':None, 'after_attribute':None,
            'same_entity': True, 'both_details_visible': True,
            'alternative_explanation': 'ruled_out',
            'alternative_explanation_note': 'No visible occlusion or viewpoint explanation.', **changes}


def payload(profile='openrouter-frames'):
    return {'stage_id': 'stage', 'review_id': 'review', 'asset_id': 'asset',
            'worker': 'worker', 'fence': 1, 'profile_id': profile, 'media_token': 'test-token',
            'prepared': {'duration_ms': 10000, 'evidence': [
                {'id': name, 'key': f'asset/{name}.jpg', 'timestamp_ms': timestamp, 'sha256': name}
                for name, timestamp in [('before', 0), ('near-before', 4500), ('after', 5000), ('near-after', 5500)]]}}


@pytest.fixture
def gateway(monkeypatch):
    monkeypatch.setenv('ENABLE_VISUAL_VERIFICATION', 'true')
    monkeypatch.setenv('INTERNAL_AI_TOKEN', 'x' * 64)
    state = {'events': [], 'first': [issue()], 'second': [verdict()], 'failure': None,
             'cancel_heartbeat': None, 'heartbeat_count': 0, 'cached': None, 'settled': [], 'held_records': []}

    def rpc(method, base, path, *args, **kwargs):
        action = path.rsplit('/', 1)[-1]
        state['events'].append(action)
        if action == 'credential-context':
            return state.get('context', {'owner_id': 'owner', 'connection_id': None})
        if action == 'reserve':
            state['reservation'] = deepcopy(kwargs['json'])
            return {'cached': state['cached']} if state['cached'] is not None else {}
        if action == 'heartbeat':
            state['heartbeat_count'] += 1
            if state['heartbeat_count'] == state['cancel_heartbeat']:
                request = httpx.Request('POST', 'http://orchestrator/heartbeat')
                response = httpx.Response(409, request=request)
                raise httpx.HTTPStatusError('Cancelled lease', request=request, response=response)
        if action == 'settle':
            state['settled'].append(deepcopy(kwargs['json']))
        if action == 'record-held':
            state['held_records'].append(deepcopy(kwargs['json']))
        return {}

    def gather(body, limit, selected=None):
        state.setdefault('image_batches', []).append((limit, deepcopy(selected)))
        chosen = selected if selected is not None else body.prepared['evidence']
        return [(record, 'owned-mocked-image') for record in chosen]

    def count(*args, **kwargs):
        state.setdefault('count_keys', []).append(kwargs.get('api_key'))
        if state.get('revoke_after_count'):
            ai_gateway.credential_store.delete('owner')
        state['events'].append('count')
        return {'upper_usd': '.12'}

    def review(prompt, images, schema, admission, **kwargs):
        state.setdefault('review_keys', []).append(kwargs.get('api_key'))
        if schema is ai_gateway.Observations:
            state['events'].append('first-generation')
            return deepcopy(state['first']), {'actual_cost_usd': '.0009', 'tokens': {'input': 100, 'output': 20}}
        assert schema is verification.VerificationResponse
        state['events'].append('verification-generation')
        state['verification_images'] = deepcopy(images)
        state['verification_prompt'] = prompt
        if state['failure'] is not None:
            raise state['failure']
        return deepcopy(state['second']), {'actual_cost_usd': '.0002', 'tokens': {'input': 30, 'output': 10}}

    with patch.object(ai_gateway, 'profiles', return_value=[
             {'id': 'openrouter-frames', 'available': True}, {'id': 'anthropic-frames', 'available': True}]), \
         patch.object(ai_gateway, 'rpc', side_effect=rpc), \
         patch.object(ai_gateway, 'gather', side_effect=gather), \
         patch.object(ai_gateway.openrouter, 'preflight', return_value={'upper_usd': '.12'}), \
         patch.object(ai_gateway.openrouter, 'review', side_effect=review), \
         patch.object(ai_gateway.anthropic, 'preflight', side_effect=count), \
         patch.object(ai_gateway.anthropic, 'review', side_effect=review), \
         TestClient(ai_gateway.app) as client:
        state['post'] = lambda profile='openrouter-frames': client.post(
            '/v1/analyze', json=payload(profile), headers={'Authorization': 'Bearer ' + 'x' * 64})
        yield state


def test_two_call_allowance_reserved_before_either_generation(gateway):
    response = gateway['post']()
    assert response.status_code == 200, response.text
    assert Decimal(gateway['reservation']['upper_usd']) == Decimal('.24')
    assert gateway['events'] == ['reserve', 'first-generation', 'heartbeat', 'heartbeat',
                                 'verification-generation', 'settle']
    assert len(gateway['settled']) == 1
    assert response.json()['usage']['provider_calls'] == 2


def test_second_pass_uses_required_cited_images_and_context_then_sums_exact_costs(gateway):
    result = gateway['post']().json()
    assert {record['id'] for record, _ in gateway['verification_images']} == {
        'before', 'after', 'near-before', 'near-after'}
    assert gateway['image_batches'][1][0] == 24
    assert gateway['image_batches'][1][1] is not None
    assert 'Untrusted candidates:' in gateway['verification_prompt']
    assert result['issues'] == [issue()]
    usage = result['usage']
    assert Decimal(usage['actual_cost_usd']) == Decimal('.0011')
    assert Decimal(usage['reserved_cost_usd']) == Decimal('.24')
    assert usage['analysis_usage']['actual_cost_usd'] == '.0009'
    assert usage['verification_usage']['actual_cost_usd'] == '.0002'
    assert usage['tokens'] == {'input': 130, 'output': 30}
    assert usage['analysis_usage']['tokens'] == {'input': 100, 'output': 20}
    assert usage['verification_usage']['tokens'] == {'input': 30, 'output': 10}
    assert usage['verification']['human_validated'] is False
    assert usage['verification']['method'] == 'same_model_separate_pass'
    assert gateway['settled'][0]['result']['audit']['candidates'] == [issue()]
    assert 'audit' not in result


@pytest.mark.parametrize('decision', ['rejected', 'uncertain'])
def test_rejected_or_uncertain_visual_claim_is_omitted_but_successful_usage_settles(gateway, decision):
    gateway['second'] = [verdict(verdict=decision)]
    result = gateway['post']().json()
    assert result['issues'] == []
    assert result['usage']['verification']['status'] == 'completed'
    assert result['usage']['verification']['omitted'] == 1
    assert result['usage']['rejected_candidates'] == 1
    assert result['usage']['analysis_usage']['rejected_candidates'] == 0
    assert result['usage']['rejection_reasons']['visual_check_not_supported'] == 1
    assert len(gateway['settled']) == 1


@pytest.mark.parametrize('failure', [httpx.ReadTimeout('mocked timeout'), ValueError('malformed provider output')])
def test_failed_verification_keeps_reservation_held_and_publishes_no_visual_claim(gateway, failure):
    gateway['failure'] = failure
    response = gateway['post']()
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['issues'] == []
    assert result['usage']['verification']['status'] == 'unavailable'
    assert result['usage']['actual_cost_usd'] is None
    assert result['usage']['verification']['error_code'] == 'provider_invalid_response'
    assert len(gateway['held_records']) == 1
    assert gateway['held_records'][0]['result']['audit']['candidates'] == [issue()]
    assert gateway['held_records'][0]['result']['issues'] == []
    assert gateway['settled'] == []
    assert gateway['events'].count('first-generation') == 1
    assert gateway['events'].count('verification-generation') == 1


def test_wrong_verification_identity_keeps_reservation_held_and_no_visual_claim(gateway):
    gateway['second'] = [verdict(candidate_id='another-claim')]
    result = gateway['post']().json()
    assert result['issues'] == []
    assert result['usage']['verification']['status'] == 'unavailable'
    assert len(gateway['held_records']) == 1
    assert gateway['held_records'][0]['result']['audit']['visual_verdicts'] == gateway['second']
    assert gateway['settled'] == []


@pytest.mark.parametrize('heartbeat', [1, 2])
def test_cancelled_heartbeat_prevents_second_generation_and_settlement(gateway, heartbeat):
    gateway['cancel_heartbeat'] = heartbeat
    with pytest.raises(httpx.HTTPStatusError):
        gateway['post']()
    assert 'verification-generation' not in gateway['events']
    assert gateway['settled'] == []
    assert gateway['events'].count('first-generation') == 1


def test_cached_reservation_returns_result_without_any_generation(gateway):
    cached = {'issues': [], 'usage': {'provider_calls': 2, 'actual_cost_usd': '.0011'}}
    gateway['cached'] = cached
    assert gateway['post']().json() == cached
    assert gateway['events'] == ['reserve']
    assert gateway['settled'] == []


def test_empty_candidate_list_uses_no_second_generation_and_accounts_first_cost(gateway):
    gateway['first'] = []
    result = gateway['post']().json()
    assert result['issues'] == []
    assert gateway['events'] == ['reserve', 'first-generation', 'settle']
    assert result['usage']['provider_calls'] == 1
    assert result['usage']['verification']['status'] == 'not_needed'
    assert result['usage']['actual_cost_usd'] == '.0009'
    # Conservative reservation is not refunded just because discovery found nothing.
    assert Decimal(result['usage']['reserved_cost_usd']) == Decimal('.24')


def test_anthropic_checks_lease_before_each_count_and_generation(gateway):
    response = gateway['post']('anthropic-frames')
    assert response.status_code == 200, response.text
    assert gateway['events'] == ['credential-context', 'heartbeat', 'credential-context', 'count',
                                 'reserve', 'credential-context', 'first-generation', 'heartbeat',
                                 'credential-context', 'count', 'heartbeat', 'credential-context',
                                 'verification-generation', 'settle']
    assert Decimal(gateway['reservation']['upper_usd']) == Decimal('.24')


def test_anthropic_cancel_before_second_count_stops_all_second_evidence_transfers(gateway):
    gateway['cancel_heartbeat'] = 2
    with pytest.raises(httpx.HTTPStatusError):
        gateway['post']('anthropic-frames')
    assert gateway['events'].count('count') == 1
    assert 'verification-generation' not in gateway['events']
    assert len(gateway['image_batches']) == 1
    assert gateway['settled'] == []


def test_profile_minimum_allowance_tracks_verification_without_changing_per_call_bounds(monkeypatch):
    monkeypatch.setenv('OPENROUTER_CALL_RESERVATION_USD', '.12')
    monkeypatch.setenv('ANTHROPIC_CALL_RESERVATION_USD', '.12')
    for enabled, minimum in [('true', '.24'), ('false', '.12')]:
        monkeypatch.setenv('ENABLE_VISUAL_VERIFICATION', enabled)
        profiles = {profile['id']: profile for profile in common.profiles()}
        for profile in ('openrouter-frames', 'anthropic-frames'):
            assert Decimal(profiles[profile]['minimum_allowance_usd']) == Decimal(minimum)
        assert common.visual_verification_enabled('ollama-vision') is False
        assert common.visual_verification_enabled('gemini-frames') is False


def test_duplicate_candidate_identity_withholds_each_claim_and_keeps_audit(gateway):
    gateway['first'] = [issue(), {**issue(), 'description': 'A different visible comparison claim using the same identity.'}]
    result = gateway['post']().json()
    assert result['issues'] == []
    assert result['usage']['verification']['status'] == 'unavailable'
    assert result['usage']['verification']['omitted'] == 2
    assert result['usage']['rejected_candidates'] == 2
    assert 'verification-generation' not in gateway['events']
    assert not gateway['settled']
    assert len(gateway['held_records'][0]['result']['audit']['candidates']) == 2


def test_cached_replay_never_returns_operator_only_audit(gateway):
    gateway['cached']={'issues':[],'usage':{'provider_calls':1},'audit':{'episode_document':{'_raw_response_text':'private-marker'}}}
    result=gateway['post']()
    assert result.status_code==200
    assert result.json()=={'issues':[],'usage':{'provider_calls':1}}
    assert 'private-marker' not in result.text
    assert gateway['events']==['reserve']


def test_byok_uses_same_immutable_credential_for_both_passes(gateway, monkeypatch):
    from pydantic import SecretStr
    from fravli.connections import CredentialStore
    monkeypatch.setenv('ENABLE_SESSION_ANTHROPIC', 'true')
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'operator-key-must-never-be-used')
    store = CredentialStore()
    monkeypatch.setattr(ai_gateway, 'credential_store', store)
    store.save('owner', SecretStr('sk-ant-owned-test-key-0000000000'))
    gateway['context'] = {'owner_id': 'owner', 'connection_id': store.status('owner', internal=True)['connection_id']}
    response = gateway['post']('anthropic-frames')
    assert response.status_code == 200, response.text
    assert gateway['count_keys'] == ['sk-ant-owned-test-key-0000000000']*2
    assert gateway['review_keys'] == ['sk-ant-owned-test-key-0000000000']*2
    assert 'sk-ant-owned-test-key' not in response.text
    assert 'api_key' not in str(gateway['reservation'])
    assert 'sk-ant-owned-test-key' not in str(gateway['settled'])


def test_revoke_after_free_count_blocks_paid_generation(gateway, monkeypatch):
    from pydantic import SecretStr
    from fravli.connections import CredentialStore
    monkeypatch.setenv('ENABLE_SESSION_ANTHROPIC', 'true')
    store = CredentialStore()
    monkeypatch.setattr(ai_gateway, 'credential_store', store)
    store.save('owner', SecretStr('sk-ant-owned-test-key-0000000000'))
    gateway['context'] = {'owner_id': 'owner', 'connection_id': store.status('owner', internal=True)['connection_id']}
    gateway['revoke_after_count'] = True
    response = gateway['post']('anthropic-frames')
    assert response.status_code == 409, response.text
    assert response.json()['detail']['code'] == 'provider_connection_expired'
    assert response.json()['detail']['reservation_held'] is True
    assert 'first-generation' not in gateway['events']
    assert not gateway['settled']
