"""Direct Claude vision adapter; no tools, caching, automatic retry or fallback.

Pins verified 2026-12-05 (operator review expires 2026-12-13 UTC):
https://platform.claude.com/docs/en/models/haiku-4-5/overview
https://platform.claude.com/docs/en/build-with-claude/vision
https://platform.claude.com/docs/en/build-with-claude/token-counting
https://platform.claude.com/docs/en/build-with-claude/structured-outputs

Token counting is free but transmits the same evidence to Anthropic. Its count
is an estimate, so admission adds substantial headroom and retains the entire
reservation. This is conservative application accounting, not an invoice cap.
Only the caller may reserve/settle the shared lifetime ledger.
"""
import base64
import binascii
import copy
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
import re

import httpx

from .openrouter import decimal_value, failure

BASE_URL = 'https://api.anthropic.com/v1'
MODEL = 'claude-haiku-4-5-20251001'
PRICE_REVISION = 'haiku45-2026-12-05'
PRICE_VALID_UNTIL = datetime(2026, 12, 13, tzinfo=timezone.utc)
INPUT_PRICE = Decimal('0.000001')
OUTPUT_PRICE = Decimal('0.000005')
MAX_OUTPUT = 2048
MAX_IMAGES = 24
MAX_INPUT_ALLOWANCE = 100000
MAX_PROMPT_BYTES = 32000
MAX_IMAGE_BYTES = 10 * 1024 * 1024
RESERVATION = Decimal('0.12')


def configured(*, held=False, api_key=None):
    if (not credential(api_key)
            or os.getenv('ANTHROPIC_MODEL', MODEL) != MODEL):
        raise failure('provider_configuration', 'Configure the Anthropic key and pinned model.', held=held)
    if (os.getenv('ANTHROPIC_PRICE_REVISION', PRICE_REVISION) != PRICE_REVISION
            or datetime.now(timezone.utc) >= PRICE_VALID_UNTIL):
        raise failure('provider_catalog_drift', 'The Anthropic pricing pin needs operator review.', held=held)
    try:
        if decimal_value(os.getenv('ANTHROPIC_CALL_RESERVATION_USD', '0.12')) != RESERVATION:
            raise ValueError('Reservation drift')
    except (ValueError, InvalidOperation):
        raise failure('provider_budget_configuration', 'Anthropic requires the pinned $0.12 reservation.', held=held) from None


def credential(api_key=None):
    # None selects the operator connection; an explicit empty key never falls back.
    return os.getenv('ANTHROPIC_API_KEY', '') if api_key is None else api_key


def headers(api_key=None):
    return {'x-api-key': credential(api_key), 'anthropic-version': '2023-06-01'}


def provider_error(response, held):
    status = response.status_code
    # Anthropic reports insufficient credits as invalid_request_error/400.
    # Match only this documented condition; never forward the upstream body.
    credit = False
    if status == 400:
        try:
            error = response.json().get('error', {})
            credit = (error.get('type') == 'invalid_request_error'
                      and isinstance(error.get('message'), str)
                      and 'credit balance is too low' in error['message'].lower())
        except (ValueError, AttributeError, TypeError):
            pass
    if credit or status == 402:
        return failure('provider_credits_exhausted', 'Anthropic credits are exhausted. Contact the operator.', held=held, status=402)
    if status in {401, 403}:
        return failure('provider_configuration', 'Anthropic credentials or access are not valid.', held=held)
    if status == 429:
        return failure('provider_rate_limited', 'Anthropic rate limit reached. No automatic retry was made.', held=held, status=429, retryable=not held)
    if status in {404, 503, 529}:
        return failure('provider_unavailable', 'The pinned Anthropic model is unavailable.', held=held, retryable=not held)
    return failure('provider_request_failed', 'Anthropic rejected the request. No automatic retry was made.', held=held, status=502)


def wire_schema(schema):
    schema = copy.deepcopy(schema)
    def visit(node):
        if isinstance(node, dict):
            # Unsupported decoder constraints are still enforced by Pydantic
            # against the complete original schema after generation.
            for key in ('minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum',
                        'multipleOf', 'minLength', 'maxLength', 'minItems', 'maxItems'):
                node.pop(key, None)
            if node.get('type') == 'object':
                node['additionalProperties'] = False
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)
    visit(schema)
    return schema


def jpeg_size(data):
    """Read a bounded JPEG header, without another heavyweight image decoder."""
    if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):
        raise ValueError('Not a JPEG')
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 255:
            raise ValueError('Invalid JPEG marker')
        while offset < len(data) and data[offset] == 255:
            offset += 1
        if offset >= len(data):
            break
        marker = data[offset]
        offset += 1
        if marker in {0xD9, 0xDA}:
            break
        if marker in {0x01, *range(0xD0, 0xD9)}:
            continue
        length = int.from_bytes(data[offset:offset + 2], 'big')
        if length < 2 or offset + length > len(data):
            break
        if marker in {0xC0, 0xC1, 0xC2} and length >= 8:
            return (int.from_bytes(data[offset + 5:offset + 7], 'big'),
                    int.from_bytes(data[offset + 3:offset + 5], 'big'))
        offset += length
    raise ValueError('Unsupported JPEG header')


def request_body(prompt, images, observations):
    if not isinstance(prompt, str) or not 1 <= len(prompt.encode()) <= MAX_PROMPT_BYTES:
        raise ValueError('Prompt exceeds bound')
    if not 1 <= len(images) <= MAX_IMAGES:
        raise ValueError('Image count exceeds bound')
    content = []
    total = 0
    for evidence, encoded in images:
        if not isinstance(encoded, str) or len(encoded) > MAX_IMAGE_BYTES * 4 // 3 + 4:
            raise ValueError('Image exceeds bound')
        data = base64.b64decode(encoded, validate=True)
        total += len(encoded)
        width, height = jpeg_size(data)
        if total > MAX_IMAGE_BYTES or not 1 <= width <= 960 or not 1 <= height <= 960:
            raise ValueError('Image batch or dimensions exceed bound')
        ident, timestamp = evidence['id'], evidence['timestamp_ms']
        if (not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', ident)
                or type(timestamp) is not int or timestamp < 0):
            raise ValueError('Invalid evidence identity')
        content.extend([{'type': 'text', 'text': f'Evidence {ident} at {timestamp}ms'},
                        {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': encoded}}])
    content.append({'type': 'text', 'text': prompt})
    schema = wire_schema(observations.model_json_schema())
    text_bytes = sum(len(part['text'].encode()) for part in content if part['type'] == 'text')
    if text_bytes + len(json.dumps(schema, ensure_ascii=False).encode()) > MAX_PROMPT_BYTES:
        raise ValueError('Combined prompt/schema exceeds bound')
    return {'model': MODEL, 'max_tokens': MAX_OUTPUT, 'stream': False, 'temperature': 0.1,
            'thinking': {'type': 'disabled'}, 'service_tier': 'standard_only',
            'messages': [{'role': 'user', 'content': content}],
            'output_config': {'format': {'type': 'json_schema', 'schema': schema}}}


def fingerprint(body, api_key=None):
    # Bind preflight to the exact credential as well as payload: key changes
    # after admission cannot redirect a reserved request to another account.
    key_hash = hashlib.sha256(credential(api_key).encode()).hexdigest()
    return hashlib.sha256((key_hash + json.dumps(body, sort_keys=True, separators=(',', ':'))).encode()).hexdigest()


def preflight(prompt, images, observations, *, api_key=None):
    """Count the exact input, then return admission for the caller to reserve.

    This uploads evidence to the free token-count endpoint; never call it from
    health checks. It does NOT send a billable Messages request or reserve money.
    """
    configured(api_key=api_key)
    try:
        body = request_body(prompt, images, observations)
    except (ValueError, KeyError, TypeError, AttributeError, binascii.Error):
        raise failure('provider_invalid_input', 'The evidence exceeds the Anthropic adapter limits.', status=422) from None
    counted_body = {key: body[key] for key in ('model', 'messages', 'thinking', 'output_config')}
    try:
        with httpx.Client(timeout=30, trust_env=False, follow_redirects=False) as client:
            response = client.post(BASE_URL + '/messages/count_tokens', headers=headers(api_key), json=counted_body)
        if response.status_code != 200:
            raise provider_error(response, False)
        count = response.json()['input_tokens']
        if type(count) is not int or count < 1:
            raise ValueError('Invalid token count')
        if count > 40000:
            raise failure('provider_budget_configuration', 'This evidence is too large for the Anthropic demo allowance.')
        # Count endpoint includes schema and image tokens. Double the estimate
        # and add 10k for unmeasured server overhead / counting differences.
        # Independently floor at UTF-8 bytes + published maximum 1568 visual
        # tokens/image + 10k, so ordinary text compression cannot reduce safety.
        text_bytes = sum(len(part['text'].encode()) for part in body['messages'][0]['content'] if part['type'] == 'text')
        schema_bytes = len(json.dumps(body['output_config'], ensure_ascii=False).encode())
        input_allowance = max(count * 2 + 10000, text_bytes + schema_bytes + len(images) * 1568 + 10000)
        if input_allowance > MAX_INPUT_ALLOWANCE:
            raise failure('provider_budget_configuration', 'This evidence is too large for the Anthropic demo allowance.')
        price_bound = input_allowance * INPUT_PRICE + MAX_OUTPUT * OUTPUT_PRICE
        if price_bound > RESERVATION:
            raise failure('provider_budget_configuration', 'The Anthropic estimate exceeds the call reservation.')
        return {'upper_usd': str(RESERVATION), 'price_bound_usd': str(price_bound),
                'counted_input_tokens': count, 'input_token_allowance': input_allowance,
                'request_sha256': fingerprint(body, api_key), 'price_revision': PRICE_REVISION}
    except httpx.TimeoutException:
        raise failure('provider_timeout', 'Anthropic token counting timed out; inference was not started.', retryable=True) from None
    except httpx.HTTPError:
        raise failure('provider_unavailable', 'Anthropic token counting failed; inference was not started.', retryable=True) from None
    except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
        raise failure('provider_catalog_drift', 'Anthropic token counting returned an invalid response; inference was not started.') from None


def review(prompt, images, observations, admission, *, api_key=None):
    """Caller MUST reserve admission['upper_usd'] before this function.

    Any failure keeps that reservation; there are no automatic retries.
    """
    configured(held=True, api_key=api_key)
    try:
        body = request_body(prompt, images, observations)
        if (fingerprint(body, api_key) != admission['request_sha256']
                or admission['price_revision'] != PRICE_REVISION
                or decimal_value(admission['upper_usd']) != RESERVATION
                or type(admission['input_token_allowance']) is not int
                or not 1 <= admission['input_token_allowance'] <= MAX_INPUT_ALLOWANCE
                or type(admission['counted_input_tokens']) is not int
                or not 1 <= admission['counted_input_tokens'] <= 40000
                or admission['input_token_allowance'] < admission['counted_input_tokens'] * 2 + 10000
                or decimal_value(admission['price_bound_usd']) != (
                    admission['input_token_allowance'] * INPUT_PRICE + MAX_OUTPUT * OUTPUT_PRICE)):
            raise ValueError('Preflight mismatch')
    except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation, binascii.Error):
        raise failure('provider_invalid_input', 'The Anthropic request no longer matches its preflight.', held=True, status=422) from None
    try:
        with httpx.Client(timeout=120, trust_env=False, follow_redirects=False) as client:
            response = client.post(BASE_URL + '/messages', headers=headers(api_key), json=body)
        if response.status_code != 200:
            raise provider_error(response, True)
        payload = response.json()
        if (payload['model'] != MODEL or payload['stop_reason'] != 'end_turn'
                or payload.get('role') != 'assistant' or payload.get('type') != 'message'):
            raise ValueError('Unexpected or incomplete response')
        content = payload['content']
        if len(content) != 1 or content[0]['type'] != 'text':
            raise ValueError('Unexpected output blocks')
        parsed = observations.model_validate_json(content[0]['text'])
        raw_usage = payload['usage']
        tokens = {}
        for field in ('input_tokens', 'output_tokens'):
            value = raw_usage[field]
            if type(value) is not int or value < 0:
                raise ValueError('Invalid token usage')
            tokens[field] = value
        for field in ('cache_creation_input_tokens', 'cache_read_input_tokens'):
            if raw_usage.get(field, 0) != 0:
                raise ValueError('Unexpected cache billing')
        if (tokens['input_tokens'] > admission['input_token_allowance']
                or tokens['output_tokens'] > MAX_OUTPUT):
            raise ValueError('Usage exceeds admission estimate')
        estimate = tokens['input_tokens'] * INPUT_PRICE + tokens['output_tokens'] * OUTPUT_PRICE
        generation_id = payload.get('id')
        if not isinstance(generation_id, str) or not re.fullmatch(r'msg_[A-Za-z0-9_-]{1,160}', generation_id):
            generation_id = None
        return parsed.model_dump()['issues'], {
            'provider': 'anthropic', 'model': MODEL, 'generation_id': generation_id,
            'tokens': tokens, 'actual_cost_usd': None, 'estimated_cost_usd': str(estimate),
            'price_bound_usd': admission['price_bound_usd'], 'reserved_cost_usd': admission['upper_usd'],
            'price_revision': PRICE_REVISION, 'counted_input_tokens': admission['counted_input_tokens'],
            'cost_note': 'Usage times pinned list prices, not an invoice. Full reservation retained. Token-count preflight is approximate and free.',
        }
    except httpx.TimeoutException:
        raise failure('provider_timeout', 'Anthropic timed out; its reservation remains held.', held=True, status=504) from None
    except httpx.HTTPError:
        raise failure('provider_transport_error', 'Anthropic transport failed; its reservation remains held.', held=True, status=502) from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, InvalidOperation):
        raise failure('provider_invalid_response', 'Anthropic returned invalid or incomplete output; its reservation remains held.', held=True, status=502) from None
