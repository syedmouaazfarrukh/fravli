"""Offline contracts for the startup-selected Haiku route; no provider calls."""
import copy
import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'services'))
from fravli import openrouter

HAIKU = 'anthropic/claude-haiku-4.5'


def load_adapter(monkeypatch, model):
    """Simulate a fresh process without reloading the gateway's shared module."""
    monkeypatch.setenv('OPENROUTER_MODEL', model)
    monkeypatch.setenv('OPENROUTER_API_KEY', 'offline-test-key')
    monkeypatch.delenv('OPENROUTER_CALL_RESERVATION_USD', raising=False)
    name = 'isolated_openrouter_policy_test'
    spec = importlib.util.spec_from_file_location(name, openrouter.__file__)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def adapter(monkeypatch):
    return load_adapter(monkeypatch, HAIKU)


def catalog():
    return {'data': {'id': HAIKU,
        'architecture': {'input_modalities': ['text', 'image', 'file'], 'output_modalities': ['text']},
        'endpoints': [{'tag': 'anthropic', 'model_id': HAIKU, 'provider_name': 'Anthropic',
            'context_length': 200000, 'max_completion_tokens': 64000,
            'max_prompt_tokens': None, 'service_tier': None, 'supports_implicit_caching': False,
            'supported_parameters': ['reasoning', 'structured_outputs', 'response_format', 'max_tokens', 'temperature'],
            'pricing': {'prompt': '0.000001', 'completion': '0.000005', 'web_search': '0.01',
                        'input_cache_read': '0.0000001', 'input_cache_write': '0.00000125',
                        'input_cache_write_1h': '0.000002', 'discount': 0}},
            {'tag': 'anthropic/priority'}, {'tag': 'anthropic/flex'}, {'tag': 'amazon-bedrock/global'}]}}


class Result(BaseModel):
    model_config = ConfigDict(extra='forbid')
    issues: list[str] = Field(max_length=2)


IMAGES = [({'id': 'frame', 'timestamp_ms': 1000}, 'encoded-jpeg')]
ADMISSION = {'upper_usd': '0.24', 'price_bound_usd': '0.210240',
             'excluded_providers': ['anthropic/flex', 'anthropic/priority']}


def response(**overrides):
    return {'model': HAIKU, 'provider': 'Anthropic', 'id': 'gen-offline-test',
            'usage': {'cost': '0.003', 'prompt_tokens': 1000, 'completion_tokens': 10},
            'choices': [{'finish_reason': 'stop', 'message': {'content': '{"issues":[]}'}}], **overrides}


def test_bound_startup_selection_and_preflight(adapter, monkeypatch):
    assert adapter.MODEL == HAIKU and adapter.PROVIDER == 'anthropic'
    assert adapter.CONFIGURED and not adapter.SUPPORTS_EPISODE
    assert adapter.FRAME_RESERVATION_CAP == Decimal('.24')
    bound, excluded = adapter.validate_catalog(catalog())
    assert bound == Decimal('.21024')
    assert excluded == ADMISSION['excluded_providers']
    with patch.object(adapter.httpx, 'Client') as client:
        connection = client.return_value.__enter__.return_value
        connection.get.return_value = httpx.Response(200, json=catalog())
        admission = adapter.preflight()
        assert Decimal(admission['upper_usd']) == Decimal('.24')
        assert Decimal(admission['price_bound_usd']) == bound
        connection.get.assert_called_once_with(adapter.BASE_URL + '/models/' + HAIKU + '/endpoints')
        assert not connection.get.call_args.kwargs
        connection.post.assert_not_called()
        for value in ['.12', '.21023', '.24001', '0', 'NaN', 'Infinity']:
            monkeypatch.setenv('OPENROUTER_CALL_RESERVATION_USD', value)
            with pytest.raises(HTTPException) as error:
                adapter.preflight()
            assert error.value.detail['reservation_held'] is False
    monkeypatch.setenv('OPENROUTER_MODEL', 'google/gemini-2.5-flash-lite')
    with patch.object(adapter.httpx, 'Client') as client, pytest.raises(HTTPException):
        adapter.preflight()
    client.assert_not_called()
    assert adapter.MODEL == HAIKU


@pytest.mark.parametrize('field,value', [
    ('tag', 'amazon-bedrock/global'), ('model_id', 'other/model'), ('provider_name', 'Amazon Bedrock'),
    ('context_length', 200001), ('max_completion_tokens', 64001), ('max_prompt_tokens', 200000),
    ('service_tier', 'priority'), ('supports_implicit_caching', True), ('supported_parameters', ['max_tokens']),
])
def test_endpoint_drift_fails_closed(adapter, field, value):
    payload = catalog()
    payload['data']['endpoints'][0][field] = value
    with pytest.raises((ValueError, KeyError)):
        adapter.validate_catalog(payload)


@pytest.mark.parametrize('field,value', [
    ('prompt', '.000002'), ('completion', '.000006'), ('web_search', '.02'),
    ('input_cache_read', '.0000002'), ('input_cache_write', '.000002'),
    ('input_cache_write_1h', '.000003'), ('discount', 1), ('request', '.01'),
    ('image', '.0000001'), ('audio', '.0000003'), ('internal_reasoning', '.000005'),
    ('unrecognized_charge', '.01'),
])
def test_price_drift_fails_closed(adapter, field, value):
    payload = catalog()
    payload['data']['endpoints'][0]['pricing'][field] = value
    with pytest.raises((ValueError, KeyError)):
        adapter.validate_catalog(payload)


def test_modality_and_missing_price_drift(adapter):
    for mutate in [lambda d: d['architecture'].update(input_modalities=['text']),
                   lambda d: d['architecture'].update(output_modalities=['text', 'audio']),
                   lambda d: d['endpoints'][0]['pricing'].pop('input_cache_write_1h'),
                   lambda d: d['endpoints'].append(copy.deepcopy(d['endpoints'][0]))]:
        payload = catalog()
        mutate(payload['data'])
        with pytest.raises((ValueError, KeyError)):
            adapter.validate_catalog(payload)


def test_episode_and_audio_rejected_before_network(adapter):
    with patch.object(adapter.httpx, 'Client') as client:
        with pytest.raises(HTTPException) as error:
            adapter.preflight(episode=True)
        assert error.value.detail['reservation_held'] is False
        for admission, audio in [(ADMISSION, 'wav'), ({**ADMISSION, 'episode': True}, None),
                                 ({**ADMISSION, 'episode': True}, 'wav')]:
            with pytest.raises(HTTPException) as error:
                adapter.review('prompt', IMAGES, Result, admission, audio=audio)
            assert error.value.detail['code'] == 'provider_invalid_input'
        client.assert_not_called()
    with pytest.raises(ValueError):
        adapter.validate_catalog(catalog(), episode=True)


@pytest.mark.parametrize('count', [0, 49])
def test_frame_limit_rejected_before_network(adapter, count):
    with patch.object(adapter.httpx, 'Client') as client, pytest.raises(HTTPException) as error:
        adapter.review('prompt', IMAGES * count, Result, ADMISSION)
    assert error.value.detail['code'] == 'provider_invalid_input'
    client.assert_not_called()


def test_request_caps_schema_and_usage(adapter):
    with patch.object(adapter.httpx, 'Client') as client:
        connection = client.return_value.__enter__.return_value
        connection.post.return_value = httpx.Response(200, json=response())
        issues, usage = adapter.review('prompt', IMAGES, Result, ADMISSION)
        assert issues == []
        assert usage['model'] == HAIKU and usage['upstream_provider'] == 'Anthropic'
        assert usage['requested_route'] == 'anthropic' and usage['actual_cost_usd'] == '0.003'
        body = connection.post.call_args.kwargs['json']
        assert body['model'] == HAIKU and body['max_tokens'] == 2048
        assert body['reasoning'] == {'enabled': False} and body['stream'] is False
        assert body['provider'] == {'only': ['anthropic'], 'order': ['anthropic'],
            'ignore': ADMISSION['excluded_providers'], 'data_collection': 'deny', 'require_parameters': True,
            'allow_fallbacks': False, 'max_price': {'prompt': 1, 'completion': 5, 'request': 0}}
        assert 'tools' not in body and 'cache_control' not in json.dumps(body)
        schema = body['response_format']['json_schema']
        assert schema['strict'] and schema['schema']['additionalProperties'] is False
        assert 'maxItems' not in schema['schema']['properties']['issues']
        client.assert_called_once_with(timeout=120, trust_env=False, follow_redirects=False)
        connection.post.assert_called_once()


@pytest.mark.parametrize('overrides', [
    {'model': 'google/gemini-2.5-flash-lite'}, {'provider': 'Google'}, {'provider': 'Amazon Bedrock'},
    {'provider': None}, {'usage': {'prompt_tokens': 200001}}, {'usage': {'completion_tokens': 2049}},
    {'usage': {'cost': '.24001'}},
])
def test_response_route_and_usage_fail_closed(adapter, overrides):
    with patch.object(adapter.httpx, 'Client') as client:
        connection = client.return_value.__enter__.return_value
        connection.post.return_value = httpx.Response(200, json=response(**overrides))
        with pytest.raises(HTTPException) as error:
            adapter.review('prompt', IMAGES, Result, ADMISSION)
        assert error.value.detail['code'] == 'provider_invalid_response'
        assert error.value.detail['reservation_held'] is True
        connection.post.assert_called_once()


def test_strict_output_failure_retains_private_diagnostics(adapter):
    payload = response(choices=[{'finish_reason': 'stop', 'message': {'content': '{"issues":["a","b","c"]}'}}])
    with patch.object(adapter.httpx, 'Client') as client:
        connection = client.return_value.__enter__.return_value
        connection.post.return_value = httpx.Response(200, json=payload)
        with pytest.raises(HTTPException) as error:
            adapter.review('prompt', IMAGES, Result, ADMISSION)
        assert error.value.private_usage['model'] == HAIKU
        assert error.value.private_audit['validation_stage'] == 'output_schema'
        assert '"a"' not in str(error.value.detail)


@pytest.mark.parametrize('status', [401, 403, 429, 503])
def test_safe_provider_error_keeps_private_body_no_retry(adapter, status):
    with patch.object(adapter.httpx, 'Client') as client:
        connection = client.return_value.__enter__.return_value
        connection.post.return_value = httpx.Response(status, text='private-upstream-body')
        with pytest.raises(HTTPException) as error:
            adapter.review('prompt', IMAGES, Result, ADMISSION)
        assert 'private-upstream-body' not in str(error.value.detail)
        assert error.value.private_audit['response_text'] == 'private-upstream-body'
        assert error.value.private_usage['model'] == HAIKU
        assert error.value.detail['reservation_held'] is True and not error.value.detail['retryable']
        connection.post.assert_called_once()


def test_unknown_startup_model_cannot_fallback_or_send(monkeypatch):
    adapter = load_adapter(monkeypatch, 'private-unsupported/model')
    assert not adapter.CONFIGURED and adapter.POLICY is None and adapter.PROVIDER is None
    with patch.object(adapter.httpx, 'Client') as client:
        for action in [adapter.preflight, lambda: adapter.review('prompt', IMAGES, Result, ADMISSION)]:
            with pytest.raises(HTTPException) as error:
                action()
            assert error.value.detail['code'] == 'provider_configuration'
            assert 'private-unsupported' not in str(error.value.detail)
        client.assert_not_called()
