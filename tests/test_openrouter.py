"""No provider calls: catalog, transport, evidence and spending order contracts."""
import copy
import json
import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'services'))
from fravli import openrouter as adapter
from fravli import errors
from fravli.ai_gateway import Observations, app


def catalog():
    return {'data': {'id': adapter.MODEL,
        'architecture': {'input_modalities': ['text', 'image'], 'output_modalities': ['text']},
        'endpoints': [{'tag': adapter.PROVIDER, 'model_id': adapter.MODEL,
            'provider_name': 'Google AI Studio', 'context_length': adapter.CONTEXT,
            'max_completion_tokens': 65535, 'max_prompt_tokens': None, 'service_tier': None,
            'supports_implicit_caching': False,
            'supported_parameters': sorted(adapter.REQUIRED_PARAMETERS), 'pricing': dict(adapter.PRICES)},
            {'tag': adapter.PROVIDER + '/priority'}, {'tag': adapter.PROVIDER + '/flex'}]}}


class OpenRouterTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {'OPENROUTER_API_KEY': 'test-only-secret',
            'OPENROUTER_MODEL': adapter.MODEL, 'OPENROUTER_CALL_RESERVATION_USD': '0.12',
            'INTERNAL_AI_TOKEN': 'a' * 64})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.images = [({'id': 'frame', 'timestamp_ms': 1000}, 'encoded-jpeg')]
        self.admission = {'upper_usd': '0.12', 'price_bound_usd': '0.1056816',
                          'excluded_providers': ['google-ai-studio/flex', 'google-ai-studio/priority']}
        self.payload = {'model': adapter.MODEL, 'provider': 'Google AI Studio',
                        'choices': [{'finish_reason': 'stop', 'message': {'content': '{"issues":[]}'}}]}

    def client(self):
        mocked = patch('fravli.openrouter.httpx.Client')
        client = mocked.start()
        self.addCleanup(mocked.stop)
        return client, client.return_value.__enter__.return_value

    def run_review(self):
        return adapter.review('Bounded visual prompt', self.images, Observations, self.admission)

    def test_documented_google_display_alias_keeps_route_pin(self):
        _, connection = self.client()
        self.payload['provider'] = 'Google'
        self.payload['id'] = 'gen-test-audit-id'
        connection.post.return_value = httpx.Response(200, json=self.payload)
        issues, usage = self.run_review()
        self.assertEqual(usage['upstream_provider'], 'Google')
        self.assertEqual(usage['requested_route'], adapter.PROVIDER)
        self.assertEqual(usage['generation_id'], 'gen-test-audit-id')
        self.assertEqual(connection.post.call_args.kwargs['json']['provider']['only'], [adapter.PROVIDER])

    def test_exact_cost_bound_and_catalog_drift(self):
        upper, excluded = adapter.validate_catalog(catalog())
        self.assertEqual(upper, Decimal('0.1056816'))
        self.assertEqual(excluded, self.admission['excluded_providers'])
        mutations = [lambda d: d['architecture'].update(input_modalities=['text']),
            lambda d: d['endpoints'][0].update(context_length=2000000),
            lambda d: d['endpoints'][0].update(supported_parameters=['max_tokens']),
            lambda d: d['endpoints'][0].update(supports_implicit_caching=True),
            lambda d: d['endpoints'][0]['pricing'].update(prompt='0.0000002'),
            lambda d: d['endpoints'][0]['pricing'].update(request='0.01'),
            lambda d: d['endpoints'][0]['pricing'].update(unknown_charge='0.01')]
        for mutate in mutations:
            data = catalog()
            mutate(data['data'])
            with self.assertRaises((ValueError, KeyError)):
                adapter.validate_catalog(data)

    def test_preflight_has_no_key_or_inference_and_checks_budget(self):
        client, connection = self.client()
        connection.get.return_value = httpx.Response(200, json=catalog())
        self.assertEqual(adapter.preflight(), self.admission)
        client.assert_called_with(timeout=20, trust_env=False, follow_redirects=False)
        connection.get.assert_called_once_with(adapter.BASE_URL + '/models/' + adapter.MODEL + '/endpoints')
        connection.post.assert_not_called()
        for amount in ['0', '0.10', '0.13', 'NaN', 'Infinity']:
            with patch.dict(os.environ, {'OPENROUTER_CALL_RESERVATION_USD': amount}):
                with self.assertRaises(HTTPException) as error:
                    adapter.preflight()
                self.assertFalse(error.exception.detail['reservation_held'])

    def test_configuration_rejects_alternate_model_before_network(self):
        client, _ = self.client()
        for config in ({'OPENROUTER_MODEL': 'other/model'}, {'OPENROUTER_API_KEY': ''}):
            with patch.dict(os.environ, config), self.assertRaises(HTTPException):
                adapter.preflight()
        client.assert_not_called()

    def test_fixed_request_bounds_privacy_and_usage(self):
        client, connection = self.client()
        self.payload['usage'] = {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110, 'cost': 0}
        connection.post.return_value = httpx.Response(200, json=self.payload)
        issues, usage = self.run_review()
        self.assertEqual(issues, [])
        self.assertEqual(usage['actual_cost_usd'], '0')
        client.assert_called_with(timeout=120, trust_env=False, follow_redirects=False)
        call = connection.post.call_args
        self.assertEqual(call.args[0], adapter.BASE_URL + '/chat/completions')
        body = call.kwargs['json']
        self.assertEqual(body['max_tokens'], 2048)
        self.assertFalse(body['stream'])
        self.assertEqual(body['reasoning'], {'enabled': False})
        self.assertEqual(body['provider']['data_collection'], 'deny')
        self.assertTrue(body['provider']['require_parameters'])
        self.assertFalse(body['provider']['allow_fallbacks'])
        self.assertEqual(body['provider']['only'], [adapter.PROVIDER])
        self.assertEqual(body['provider']['max_price']['prompt'], 0.1)
        self.assertTrue(body['response_format']['json_schema']['strict'])
        self.assertEqual(body['messages'][0]['content'][2]['image_url']['url'], 'data:image/jpeg;base64,encoded-jpeg')
        connection.post.assert_called_once()

    def test_wire_schema_removes_decoder_bounds_but_retains_structure(self):
        original = Observations.model_json_schema()
        saved = copy.deepcopy(original)
        wire = adapter.strict_schema(original)
        removed = {'minLength', 'maxLength', 'minItems', 'maxItems', 'minimum', 'maximum', 'default'}
        def check(node):
            if isinstance(node, dict):
                self.assertFalse(removed.intersection(node))
                if node.get('type') == 'object':
                    self.assertFalse(node['additionalProperties'])
                    self.assertEqual(set(node['required']), set(node['properties']))
                for value in node.values():
                    check(value)
            elif isinstance(node, list):
                for value in node:
                    check(value)
        check(wire)
        self.assertEqual(original, saved)
        self.assertEqual(wire['properties']['issues']['items'], {'$ref': '#/$defs/Issue'})
        self.assertEqual(wire['$defs']['Issue']['properties']['category']['enum'],
                         original['$defs']['Issue']['properties']['category']['enum'])
        self.assertEqual(wire['$defs']['Issue']['properties']['start_ms']['type'], 'integer')
        self.assertEqual(original['properties']['issues']['maxItems'], 30)
        self.assertEqual(original['$defs']['Issue']['properties']['description']['maxLength'], 700)

    def test_post_response_validation_still_rejects_all_original_bounds(self):
        _, connection = self.client()
        valid = {'id': 'issue', 'start_ms': 1000, 'end_ms': 1000, 'category': 'visual_defect',
                 'severity': 'minor', 'description': 'A concrete visible defect.',
                 'evidence_ids': ['frame'], 'verification': 'baseline_unverified'}
        cases = [[copy.deepcopy(valid) for _ in range(31)],
                 [{**valid, 'start_ms': -1}], [{**valid, 'end_ms': -1}],
                 [{**valid, 'description': 'short'}], [{**valid, 'description': 'x' * 701}],
                 [{**valid, 'evidence_ids': []}], [{**valid, 'evidence_ids': ['frame'] * 9}]]
        for issues in cases:
            payload = copy.deepcopy(self.payload)
            payload['choices'][0]['message']['content'] = json.dumps({'issues': issues})
            connection.post.return_value = httpx.Response(200, json=payload)
            with self.assertRaises(HTTPException) as error:
                self.run_review()
            self.assertEqual(error.exception.detail['code'], 'provider_invalid_response')
            self.assertTrue(error.exception.detail['reservation_held'])

    def test_missing_cost_remains_unknown_and_positive_cost_is_exact(self):
        _, connection = self.client()
        for cost, expected in [(None, None), ('0.0012345', '0.0012345')]:
            self.payload['usage'] = {'cost': cost}
            connection.post.return_value = httpx.Response(200, json=self.payload)
            self.assertEqual(self.run_review()[1]['actual_cost_usd'], expected)

    def test_status_errors_are_safe_held_and_never_retried(self):
        _, connection = self.client()
        for status, code in [(402, 'provider_credits_exhausted'), (401, 'provider_configuration'),
                (403, 'provider_request_blocked'), (429, 'provider_rate_limited'),
                (404, 'provider_unavailable'), (503, 'provider_unavailable'), (302, 'provider_request_failed')]:
            connection.post.reset_mock()
            connection.post.return_value = httpx.Response(status, text='test-only-secret upstream contents')
            with self.assertRaises(HTTPException) as error:
                self.run_review()
            self.assertEqual(error.exception.detail['code'], code)
            self.assertTrue(error.exception.detail['reservation_held'])
            self.assertFalse(error.exception.detail['retryable'])
            self.assertNotIn('test-only-secret', str(error.exception.detail))
            self.assertIn('test-only-secret', error.exception.private_audit['response_text'])
            self.assertIsNone(error.exception.private_usage['actual_cost_usd'])
            connection.post.assert_called_once()

    def test_timeout_and_malformed_outputs_keep_reservation(self):
        _, connection = self.client()
        connection.post.side_effect = httpx.ReadTimeout('test-only-secret')
        with self.assertRaises(HTTPException) as error:
            self.run_review()
        self.assertEqual(error.exception.detail['code'], 'provider_timeout')
        connection.post.side_effect = None
        bad = copy.deepcopy(self.payload)
        bad['choices'][0]['finish_reason'] = 'length'
        for payload in [bad, [], {'model': adapter.MODEL}, {**self.payload, 'usage': {'cost': 'NaN'}},
                        {**self.payload, 'usage': {'cost': '0.13'}},
                        {**self.payload, 'usage': {'completion_tokens': 2049}}]:
            connection.post.return_value = httpx.Response(200, json=payload)
            with self.assertRaises(HTTPException) as error:
                self.run_review()
            self.assertTrue(error.exception.detail['reservation_held'])

    def test_gateway_catalog_failure_prevents_reservation_and_inference(self):
        body = {'stage_id': 'stage', 'review_id': 'review', 'asset_id': 'asset', 'worker': 'worker',
                'fence': 1, 'profile_id': 'openrouter-frames', 'media_token': 'unused',
                'prepared': {'duration_ms': 5000, 'evidence': [self.images[0][0]]}}
        with patch('fravli.ai_gateway.profiles', return_value=[{'id': 'openrouter-frames', 'available': True}]), \
             patch('fravli.ai_gateway.gather', return_value=self.images), \
             patch('fravli.ai_gateway.openrouter.preflight', side_effect=adapter.failure('provider_catalog_drift', 'Catalog drift.')), \
             patch('fravli.ai_gateway.openrouter.review') as review, \
             patch('fravli.ai_gateway.rpc') as rpc, TestClient(app) as client:
            response = client.post('/v1/analyze', json=body, headers={'Authorization': 'Bearer ' + 'a' * 64})
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()['detail']['reservation_held'])
        review.assert_not_called()
        rpc.assert_not_called()

    def test_gateway_price_then_reserve_then_infer_and_reject_unsent_evidence(self):
        body = {'stage_id': 'stage', 'review_id': 'review', 'asset_id': 'asset', 'worker': 'worker',
                'fence': 1, 'profile_id': 'openrouter-frames', 'media_token': 'unused',
                'prepared': {'duration_ms': 5000, 'evidence': [self.images[0][0], {'id': 'unseen', 'timestamp_ms': 2000}]}}
        issue = {'start_ms': 2000, 'end_ms': 2000, 'category': 'visual_defect', 'severity': 'minor',
                 'description': 'A purported visible defect.', 'evidence_ids': ['unseen'], 'verification': 'baseline_unverified'}
        calls = []
        def reserve(*args, **kwargs):
            if args[2].endswith('/settle'):
                calls.append('settle')
                self.assertEqual(kwargs['json']['result']['issues'], [])
                return {}
            calls.append('reserve')
            self.assertEqual(kwargs['json']['upper_usd'], '0.12')
            self.assertEqual(kwargs['json']['call_id'], 'review:visual-baseline-v1')
            return {}
        def preflight():
            calls.append('price')
            return self.admission
        def review(*args):
            calls.append('infer')
            return [issue], {}
        with patch('fravli.ai_gateway.profiles', return_value=[{'id': 'openrouter-frames', 'available': True}]), \
             patch('fravli.ai_gateway.gather', return_value=self.images) as gather, \
             patch('fravli.ai_gateway.openrouter.preflight', side_effect=preflight), \
             patch('fravli.ai_gateway.openrouter.review', side_effect=review), \
             patch('fravli.ai_gateway.rpc', side_effect=reserve) as rpc, TestClient(app) as client:
            response = client.post('/v1/analyze', json=body, headers={'Authorization': 'Bearer ' + 'a' * 64})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['issues'], [])
        self.assertEqual(response.json()['usage']['rejected_candidates'], 1)
        self.assertEqual(calls, ['price', 'reserve', 'infer', 'settle'])
        self.assertEqual(gather.call_args.args[1], 48)
        self.assertEqual(rpc.call_count, 2)

    def test_gateway_preserves_safe_budget_codes_and_blocks_ambiguous_reservations(self):
        body = {'stage_id': 'stage', 'review_id': 'review', 'asset_id': 'asset', 'worker': 'worker',
                'fence': 1, 'profile_id': 'openrouter-frames', 'media_token': 'unused',
                'prepared': {'duration_ms': 5000, 'evidence': [self.images[0][0]]}}
        cases = [(402, {'detail': {'code': 'demo_budget_exhausted', 'message': 'test-only-secret'}},
                  402, 'demo_budget_exhausted', False),
                 (409, {'detail': 'test-only-secret'}, 409, 'provider_request_failed', True),
                 (500, {'detail': {'code': 'test-only-secret'}}, 503, 'budget_unavailable', True),
                 (500, {'detail': {'code': []}}, 503, 'budget_unavailable', True),
                 (500, ['test-only-secret'], 503, 'budget_unavailable', True)]
        with patch('fravli.ai_gateway.profiles', return_value=[{'id': 'openrouter-frames', 'available': True}]), \
             patch('fravli.ai_gateway.gather', return_value=self.images), \
             patch('fravli.ai_gateway.openrouter.preflight', return_value=self.admission), \
             patch('fravli.ai_gateway.openrouter.review') as review, \
             patch('fravli.ai_gateway.rpc') as rpc, TestClient(app) as client:
            for remote_status, payload, expected_status, code, held in cases:
                upstream = httpx.Response(remote_status, json=payload, request=httpx.Request('POST', 'http://orchestrator/v1/calls/reserve'))
                rpc.side_effect = httpx.HTTPStatusError('test-only-secret', request=upstream.request, response=upstream)
                response = client.post('/v1/analyze', json=body, headers={'Authorization': 'Bearer ' + 'a' * 64})
                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(response.json()['detail'], {**errors.detail(code), 'reservation_held': held})
                self.assertNotIn('test-only-secret', response.text)
            rpc.side_effect = httpx.ReadTimeout('test-only-secret')
            response = client.post('/v1/analyze', json=body, headers={'Authorization': 'Bearer ' + 'a' * 64})
            self.assertEqual(response.status_code, 503)
            self.assertTrue(response.json()['detail']['reservation_held'])
            review.assert_not_called()


if __name__ == '__main__':
    unittest.main()
