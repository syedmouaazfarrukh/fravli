"""Direct Claude contract tests. Every HTTP boundary is mocked; no real keys."""
import base64
import copy
from datetime import datetime, timezone
from decimal import Decimal
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'services'))
from fravli import anthropic as adapter


class Note(BaseModel):
    model_config = ConfigDict(extra='forbid')
    description: str = Field(min_length=10, max_length=700)
    start_ms: int = Field(ge=0)


class Observations(BaseModel):
    model_config = ConfigDict(extra='forbid')
    issues: list[Note] = Field(max_length=30)


def encoded_jpeg(width=960, height=540):
    # Minimal owned header fixture; no compressed image is ever sent anywhere.
    return base64.b64encode(b'\xff\xd8\xff\xc0\x00\x0b\x08' + height.to_bytes(2, 'big')
                            + width.to_bytes(2, 'big') + b'\x01\x01\x11\x00\xff\xd9').decode()


class AnthropicTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'test-only-fake-secret',
            'ANTHROPIC_MODEL': adapter.MODEL, 'ANTHROPIC_CALL_RESERVATION_USD': '0.12',
            'ANTHROPIC_PRICE_REVISION': adapter.PRICE_REVISION})
        env.start()
        self.addCleanup(env.stop)
        date = patch.object(adapter, 'datetime')
        self.clock = date.start()
        self.clock.now.return_value = datetime(2026, 12, 2, tzinfo=timezone.utc)
        self.addCleanup(date.stop)
        clients = patch.object(adapter.httpx, 'Client')
        self.client_factory = clients.start()
        self.connection = self.client_factory.return_value.__enter__.return_value
        self.addCleanup(clients.stop)
        self.images = [({'id': 'frame-1', 'timestamp_ms': 1000}, encoded_jpeg())]
        self.prompt = 'Describe only concrete supported defects.'
        self.payload = {'id': 'msg_mocked', 'model': adapter.MODEL, 'type': 'message', 'role': 'assistant',
            'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': '{"issues":[]}'}],
            'usage': {'input_tokens': 1000, 'output_tokens': 20}}

    def preflight(self, count=1000):
        self.connection.post.return_value = httpx.Response(200, json={'input_tokens': count})
        return adapter.preflight(self.prompt, self.images, Observations)

    def run_review(self, admission=None):
        if admission is None:
            admission = self.preflight()
        self.connection.post.reset_mock()
        self.connection.post.return_value = httpx.Response(200, json=self.payload)
        return adapter.review(self.prompt, self.images, Observations, admission)

    def test_preflight_sends_only_count_request_including_actual_schema_and_frames(self):
        admission = self.preflight()
        self.connection.post.assert_called_once()
        call = self.connection.post.call_args
        self.assertEqual(call.args[0], adapter.BASE_URL + '/messages/count_tokens')
        body = call.kwargs['json']
        self.assertEqual(body['model'], adapter.MODEL)
        self.assertEqual(body['messages'][0]['content'][1]['source']['data'], self.images[0][1])
        self.assertIn('output_config', body)
        self.assertNotIn('max_tokens', body)
        self.assertEqual(admission['upper_usd'], '0.12')
        self.assertGreaterEqual(admission['input_token_allowance'], 12000)
        self.assertEqual(Decimal(admission['price_bound_usd']),
                         admission['input_token_allowance'] * adapter.INPUT_PRICE + 2048 * adapter.OUTPUT_PRICE)
        self.assertNotIn('test-only-fake-secret', json.dumps(admission))
        self.client_factory.assert_called_once_with(timeout=30, trust_env=False, follow_redirects=False)

    def test_model_key_price_pin_expiry_and_reservation_fail_before_network(self):
        cases = [{'ANTHROPIC_API_KEY': ''}, {'ANTHROPIC_MODEL': 'claude-haiku-4-5'},
                 {'ANTHROPIC_PRICE_REVISION': 'other'}, {'ANTHROPIC_CALL_RESERVATION_USD': '0.13'},
                 {'ANTHROPIC_CALL_RESERVATION_USD': 'NaN'}, {'ANTHROPIC_CALL_RESERVATION_USD': '0.11'}]
        for values in cases:
            with self.subTest(values=values), patch.dict(os.environ, values), self.assertRaises(HTTPException):
                self.preflight()
        self.clock.now.return_value = adapter.PRICE_VALID_UNTIL
        with self.assertRaises(HTTPException) as error:
            self.preflight()
        self.assertEqual(error.exception.detail['code'], 'provider_catalog_drift')
        self.client_factory.assert_not_called()

    def test_bounded_input_rejected_before_count(self):
        original = self.images
        for images in [[], original * 25, [({'id': 'frame', 'timestamp_ms': 0}, encoded_jpeg(961))],
                       [({'id': 'frame', 'timestamp_ms': 0}, 'not base64')],
                       [({'id': 'frame', 'timestamp_ms': True}, encoded_jpeg())]]:
            self.images = images
            with self.assertRaises(HTTPException) as error:
                self.preflight()
            self.assertEqual(error.exception.detail['code'], 'provider_invalid_input')
        self.images = original
        self.prompt = '🦊' * 8000
        with self.assertRaises(HTTPException):
            self.preflight()
        self.client_factory.assert_not_called()

    def test_count_ceiling_and_invalid_counts_fail_closed(self):
        self.assertEqual(self.preflight(40000)['input_token_allowance'], 90000)
        for count in [40001, True, 0, -1, '1000', None]:
            with self.subTest(count=count), self.assertRaises(HTTPException) as error:
                self.preflight(count)
            self.assertFalse(error.exception.detail['reservation_held'])

    def test_maximum_frame_and_text_payload_has_conservative_headroom(self):
        self.images = [({'id': f'frame-{n}', 'timestamp_ms': n * 1000}, encoded_jpeg()) for n in range(24)]
        self.prompt = 'x' * 20000
        result = self.preflight(39000)
        self.assertEqual(result['input_token_allowance'], 88000)
        self.assertLess(float(result['price_bound_usd']), .12)

    def test_review_request_is_fixed_and_cost_remains_estimate(self):
        issues, usage = self.run_review()
        self.assertEqual(issues, [])
        self.assertIsNone(usage['actual_cost_usd'])
        self.assertEqual(usage['estimated_cost_usd'], '0.001100')
        self.assertEqual(usage['generation_id'], 'msg_mocked')
        self.connection.post.assert_called_once()
        call = self.connection.post.call_args
        self.assertEqual(call.args[0], adapter.BASE_URL + '/messages')
        body = call.kwargs['json']
        self.assertEqual(body['max_tokens'], 2048)
        self.assertEqual(body['thinking'], {'type': 'disabled'})
        self.assertEqual(body['service_tier'], 'standard_only')
        self.assertNotIn('tools', body)
        self.assertNotIn('cache_control', json.dumps(body))
        self.assertFalse(body['stream'])

    def test_changed_payload_key_or_admission_cannot_send_inference(self):
        checked = self.preflight()
        self.connection.post.reset_mock()
        for change in ['prompt', 'key', 'budget']:
            with self.subTest(change=change), patch.dict(os.environ, {}):
                prompt, admission = self.prompt, copy.deepcopy(checked)
                if change == 'prompt':
                    prompt += ' changed'
                elif change == 'key':
                    os.environ['ANTHROPIC_API_KEY'] = 'another-test-only-key'
                else:
                    admission['upper_usd'] = '0.2'
                with self.assertRaises(HTTPException) as error:
                    adapter.review(prompt, self.images, Observations, admission)
                self.assertTrue(error.exception.detail['reservation_held'])
        self.connection.post.assert_not_called()

    def test_schema_wire_transformation_retains_full_local_validation(self):
        schema = Observations.model_json_schema()
        original = copy.deepcopy(schema)
        wire = adapter.wire_schema(schema)
        self.assertEqual(schema, original)
        self.assertNotIn('maxItems', wire['properties']['issues'])
        self.assertNotIn('minLength', wire['$defs']['Note']['properties']['description'])
        self.assertFalse(wire['$defs']['Note']['additionalProperties'])
        for issues in [[{'description': 'short', 'start_ms': 1}],
                       [{'description': 'Concrete defect.', 'start_ms': -1}],
                       [{'description': 'Concrete defect.', 'start_ms': 1}] * 31]:
            self.payload['content'][0]['text'] = json.dumps({'issues': issues})
            with self.assertRaises(HTTPException) as error:
                self.run_review()
            self.assertEqual(error.exception.detail['code'], 'provider_invalid_response')

    def test_incomplete_bad_usage_and_wrong_model_responses_stay_held(self):
        saved = copy.deepcopy(self.payload)
        cases = [{'stop_reason': 'max_tokens'}, {'stop_reason': 'refusal'}, {'model': 'wrong'},
                 {'content': []}, {'usage': {}}, {'usage': {'input_tokens': True, 'output_tokens': 1}},
                 {'usage': {'input_tokens': 100000, 'output_tokens': 1}},
                 {'usage': {'input_tokens': 1000, 'output_tokens': 2049}},
                 {'usage': {'input_tokens': 1000, 'output_tokens': 1, 'cache_creation_input_tokens': 10}}]
        for updates in cases:
            self.payload = {**saved, **updates}
            with self.subTest(updates=updates), self.assertRaises(HTTPException) as error:
                self.run_review()
            self.assertTrue(error.exception.detail['reservation_held'])

    def test_error_bodies_redacted_and_never_retried(self):
        checked = self.preflight()
        cases = [(401, 'provider_configuration'), (429, 'provider_rate_limited'),
                 (529, 'provider_unavailable'), (302, 'provider_request_failed')]
        for status, code in cases:
            for held in [False, True]:
                self.connection.post.reset_mock()
                self.connection.post.return_value = httpx.Response(status, text='test-only-fake-secret upstream body')
                with self.assertRaises(HTTPException) as error:
                    if held:
                        adapter.review(self.prompt, self.images, Observations, checked)
                    else:
                        adapter.preflight(self.prompt, self.images, Observations)
                self.assertEqual(error.exception.detail['code'], code)
                self.assertEqual(error.exception.detail['reservation_held'], held)
                self.assertNotIn('test-only-fake-secret', str(error.exception.detail))
                self.connection.post.assert_called_once()

    def test_documented_credit_error_and_timeouts(self):
        checked = self.preflight()
        self.connection.post.return_value = httpx.Response(400, json={'error': {'type': 'invalid_request_error',
            'message': 'Your credit balance is too low to access the Anthropic API. test-only-fake-secret'}})
        with self.assertRaises(HTTPException) as error:
            adapter.review(self.prompt, self.images, Observations, checked)
        self.assertEqual(error.exception.detail['code'], 'provider_credits_exhausted')
        for held in [False, True]:
            self.connection.post.reset_mock()
            self.connection.post.side_effect = httpx.ReadTimeout('test-only-fake-secret')
            with self.assertRaises(HTTPException) as error:
                if held:
                    adapter.review(self.prompt, self.images, Observations, checked)
                else:
                    adapter.preflight(self.prompt, self.images, Observations)
            self.assertEqual(error.exception.detail['reservation_held'], held)
            self.assertEqual(error.exception.detail['code'], 'provider_timeout')
            self.connection.post.assert_called_once()


    def test_explicit_session_key_is_used_and_bound_without_env_mutation(self):
        key = 'session-unit-test-secret'
        self.connection.post.return_value = httpx.Response(200, json={'input_tokens':1000})
        admission = adapter.preflight(self.prompt, self.images, Observations, api_key=key)
        self.assertEqual(self.connection.post.call_args.kwargs['headers']['x-api-key'], key)
        self.connection.post.reset_mock()
        self.connection.post.return_value = httpx.Response(200, json=self.payload)
        with self.assertRaises(HTTPException):
            adapter.review(self.prompt,self.images,Observations,admission,api_key='replacement-secret')
        self.connection.post.assert_not_called()
        adapter.review(self.prompt,self.images,Observations,admission,api_key=key)
        self.assertEqual(self.connection.post.call_args.kwargs['headers']['x-api-key'],key)
        self.assertEqual(os.environ['ANTHROPIC_API_KEY'],'test-only-fake-secret')
        self.assertNotIn(key,json.dumps(admission))

    def test_explicit_empty_key_never_uses_operator_credentials(self):
        with self.assertRaises(HTTPException):
            adapter.preflight(self.prompt,self.images,Observations,api_key='')
        self.client_factory.assert_not_called()


class KeySetupTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('connect_anthropic', ROOT / 'scripts/connect_anthropic.py')
        self.setup = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.setup)

    def test_hidden_save_preserves_configuration_and_private_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / '.env'
            target.write_text('ENABLE_ANTHROPIC=false\nOTHER=preserved\nANTHROPIC_API_KEY=old\nANTHROPIC_API_KEY=duplicate\n')
            self.setup.save_key(target, 'sk-ant-fake-for-test-only-12345')
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            text = target.read_text()
            self.assertIn('ENABLE_ANTHROPIC=false\nOTHER=preserved', text)
            self.assertEqual(text.count('ANTHROPIC_API_KEY='), 1)
            self.assertFalse(list(Path(folder).glob('*.tmp')))
            for invalid in ['short', 'x' * 20 + '\nINJECT=true', '$(' + 'x' * 20 + ')']:
                with self.assertRaises(ValueError):
                    self.setup.save_key(target, invalid)
            link = Path(folder) / 'linked'
            link.symlink_to(target)
            with self.assertRaises(ValueError):
                self.setup.save_key(link, 'sk-ant-fake-for-test-only-12345')

    def test_noninteractive_arguments_and_echo_fallback_refused(self):
        with patch.object(self.setup.sys, 'argv', ['connect_anthropic.py', 'do-not-accept-keys']), \
             patch.object(self.setup.getpass, 'getpass') as prompt, patch('builtins.print'):
            self.assertEqual(self.setup.main(), 2)
            prompt.assert_not_called()
        with patch.object(self.setup.sys, 'argv', ['connect_anthropic.py']), \
             patch.object(self.setup.sys.stdin, 'isatty', return_value=True), \
             patch.object(self.setup.getpass, 'getpass', side_effect=self.setup.getpass.GetPassWarning), \
             patch.object(self.setup, 'save_key') as save, patch('builtins.print'):
            self.assertEqual(self.setup.main(), 1)
            save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
