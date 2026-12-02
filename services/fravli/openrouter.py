"""Fixed, operator-funded frame adapter. No fallback, retries, tools or user endpoints.

Pins checked against the public endpoint catalog on 2026-12-02:
https://openrouter.ai/api/v1/models/google/gemini-2.5-flash-lite/endpoints
https://openrouter.ai/api/v1/models/anthropic/claude-haiku-4.5/endpoints
Routing/price caps: https://openrouter.ai/docs/guides/routing/provider-selection
Schema: https://openrouter.ai/docs/guides/features/structured-outputs
"""
import copy
import logging
import re
import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import httpx
from fastapi import HTTPException
from pydantic import ValidationError

log = logging.getLogger('fravli.openrouter')

BASE_URL = 'https://openrouter.ai/api/v1'
MAX_OUTPUT = 2048
MAX_IMAGES = 48
REQUIRED_PARAMETERS = {'reasoning', 'structured_outputs', 'response_format', 'max_tokens', 'temperature'}


@dataclass(frozen=True)
class ModelPolicy:
    provider: str
    display_name: str
    response_providers: frozenset
    context: int
    max_completion_tokens: int
    prices: dict
    frame_reservation_cap: Decimal
    supports_episode: bool = False


POLICIES = {
    'google/gemini-2.5-flash-lite': ModelPolicy(
        'google-ai-studio', 'Google AI Studio', frozenset({None, 'Google', 'Google AI Studio'}),
        1048576, 65535, {
            'prompt': '0.0000001', 'completion': '0.0000004', 'image': '0.0000001',
            'audio': '0.0000003', 'input_audio_cache': '0.00000003', 'web_search': '0.014',
            'internal_reasoning': '0.0000004', 'input_cache_read': '0.00000001',
            'input_cache_write': '0.0000000833333333333333', 'discount': '0',
        }, Decimal('0.12'), True),
    'anthropic/claude-haiku-4.5': ModelPolicy(
        'anthropic', 'Anthropic', frozenset({'Anthropic'}), 200000, 64000, {
            'prompt': '0.000001', 'completion': '0.000005', 'web_search': '0.01',
            'input_cache_read': '0.0000001', 'input_cache_write': '0.00000125',
            'input_cache_write_1h': '0.000002', 'discount': '0',
        }, Decimal('0.24')),
}
ALLOWED_MODELS = frozenset(POLICIES)
# Select once at process startup. A request cannot silently change its route or
# borrow another model's prices, context, response aliases or admission limits.
MODEL = os.getenv('OPENROUTER_MODEL', 'google/gemini-2.5-flash-lite')
POLICY = POLICIES.get(MODEL)
CONFIGURED = POLICY is not None
PROVIDER = POLICY.provider if CONFIGURED else None
CONTEXT = POLICY.context if CONFIGURED else 0
PRICES = POLICY.prices if CONFIGURED else {}
SUPPORTS_EPISODE = POLICY.supports_episode if CONFIGURED else False
FRAME_RESERVATION_CAP = POLICY.frame_reservation_cap if CONFIGURED else Decimal('0')


def failure(code, message, *, held=False, status=503, retryable=False):
    return HTTPException(status, {'code': code, 'message': message,
                                 'retryable': retryable, 'reservation_held': held})


def provider_error(status, held):
    if status == 402:
        return failure('provider_credits_exhausted', 'OpenRouter credits are exhausted. The operator must add credits.', held=held, status=402)
    if status == 401:
        return failure('provider_configuration', 'OpenRouter credentials or access are not valid.', held=held)
    if status == 403:
        return failure('provider_request_blocked', 'OpenRouter blocked this request. The operator must check provider permissions, limits or content policy; the API key is not necessarily invalid.', held=held, status=403)
    if status == 429:
        return failure('provider_rate_limited', 'OpenRouter rate limit reached. No automatic retry was made.', held=held, status=429, retryable=not held)
    if status in {404, 503}:
        return failure('provider_unavailable', 'The pinned model/provider is unavailable under the required routing policy.', held=held, retryable=not held)
    return failure('provider_request_failed', 'OpenRouter rejected the request. No automatic retry was made.', held=held, status=502)


def retained_provider_error(response, admission, code=None):
    """Keep bounded error evidence privately; never forward a provider's prose."""
    error = provider_error(response.status_code if code is None else code, True)
    error.private_usage = {'provider':'openrouter', 'model':MODEL,
                           'actual_cost_usd':None, 'reserved_cost_usd':admission['upper_usd']}
    error.private_audit = {'validation_stage':'provider_error', 'http_status':response.status_code,
                           'response_text':response.text if len(response.content) <= 64 * 1024 else None}
    log.warning('openrouter rejected response http_status=%s', response.status_code)
    return error


def decimal_value(value):
    if isinstance(value, bool):
        raise ValueError('Invalid decimal')
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError('Invalid decimal')
    return number


def validate_catalog(payload, episode=False):
    """Reject pricing/capability drift before any spend reservation or inference."""
    if not CONFIGURED:
        raise ValueError('Model is not allowlisted')
    if episode and not SUPPORTS_EPISODE:
        raise ValueError('Episode input is unavailable for the pinned model')
    data = payload['data']
    if data['id'] != MODEL or not {'text', 'image'} <= set(data['architecture']['input_modalities']):
        raise ValueError('Model/input drift')
    if episode and 'audio' not in data['architecture']['input_modalities']:
        raise ValueError('Audio input is unavailable')
    if data['architecture']['output_modalities'] != ['text']:
        raise ValueError('Output drift')
    endpoints = data['endpoints']
    selected = [e for e in endpoints if e['tag'] == PROVIDER]
    if len(selected) != 1:
        raise ValueError('Missing or ambiguous pinned endpoint')
    endpoint = selected[0]
    if (endpoint['model_id'] != MODEL or endpoint['provider_name'] != POLICY.display_name
            or endpoint['context_length'] != CONTEXT or endpoint['max_completion_tokens'] != POLICY.max_completion_tokens
            or endpoint.get('max_prompt_tokens') is not None or endpoint.get('service_tier') is not None
            or endpoint.get('supports_implicit_caching') is not False
            or not REQUIRED_PARAMETERS <= set(endpoint['supported_parameters'])):
        raise ValueError('Endpoint capability drift')
    pricing = endpoint['pricing']
    if set(pricing) - set(PRICES) - {'request'}:
        raise ValueError('Unknown price component')
    if any(decimal_value(pricing[k]) != Decimal(v) for k, v in PRICES.items()):
        raise ValueError('Price drift')
    request_price = decimal_value(pricing.get('request', '0'))
    if request_price != 0:
        raise ValueError('Request price drift')
    # Full advertised context bounds ALL input tokens, including vision tokens.
    # Add the listed image charge for every image as well (conservative even if
    # the catalog's image rate represents modality tokens). Output includes any
    # reasoning tokens; reasoning is explicitly disabled. No audio/search/tools/
    # explicit cache writes; implicit caching is checked off above.
    upper = (CONTEXT * max(Decimal(PRICES['prompt']), Decimal(PRICES.get('image', '0')), Decimal(PRICES['audio']) if episode else Decimal(0))
             + MAX_IMAGES * Decimal(PRICES.get('image', '0'))
             + (8192 if episode else MAX_OUTPUT) * max(Decimal(PRICES['completion']), Decimal(PRICES.get('internal_reasoning', '0')))
             + request_price)
    # Base slugs also match variants. Exclude every other catalogued variant;
    # max_price additionally rejects the more expensive priority tier.
    excluded = sorted(e['tag'] for e in endpoints if e['tag'].startswith(PROVIDER + '/'))
    return upper, excluded


def preflight(episode=False):
    if not CONFIGURED or not os.getenv('OPENROUTER_API_KEY') or os.getenv('OPENROUTER_MODEL', MODEL) != MODEL:
        raise failure('provider_configuration', 'Configure the OpenRouter key and the pinned model.')
    if episode and not SUPPORTS_EPISODE:
        raise failure('provider_configuration', 'The pinned OpenRouter model supports the frame profile only.')
    try:
        with httpx.Client(timeout=20, trust_env=False, follow_redirects=False) as client:
            response = client.get(BASE_URL + '/models/' + MODEL + '/endpoints')
        if response.status_code != 200:
            raise provider_error(response.status_code, False)
        upper, excluded = validate_catalog(response.json(), episode=episode)
        reservation = Decimal('0.32') if episode else decimal_value(os.getenv('OPENROUTER_CALL_RESERVATION_USD', str(FRAME_RESERVATION_CAP)))
        cap = Decimal('0.32') if episode else FRAME_RESERVATION_CAP
        if not upper <= reservation <= cap:
            raise failure('provider_budget_configuration', f'The call reservation must cover the validated model bound and stay within the ${cap} cap.')
        return {**({'episode':True} if episode else {}), 'upper_usd': str(reservation), 'price_bound_usd': str(upper), 'excluded_providers': excluded}
    except httpx.TimeoutException:
        raise failure('provider_timeout', 'OpenRouter metadata check timed out; inference was not started.', retryable=True) from None
    except httpx.HTTPError:
        raise failure('provider_unavailable', 'OpenRouter metadata could not be checked; inference was not started.', retryable=True) from None
    except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
        raise failure('provider_catalog_drift', 'OpenRouter model pricing or capabilities need operator review; inference was not started.') from None


def strict_schema(schema):
    schema = copy.deepcopy(schema)
    def visit(node):
        if isinstance(node, dict):
            # Gemini's constrained decoder can reject bounded nested arrays as
            # an excessive state graph. Keep wire shape/types/enums strict; the
            # full Pydantic schema still enforces these bounds after generation.
            for key in ('default', 'minLength', 'maxLength', 'minItems', 'maxItems',
                        'minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum'):
                node.pop(key, None)
            if node.get('type') == 'object':
                node['additionalProperties'] = False
                node['required'] = list(node.get('properties', {}))
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)
    visit(schema)
    return schema


def schema_diagnostics(error, model):
    """Log schema field names/error codes only; never model text or error inputs."""
    names = set()
    def fields(node):
        if isinstance(node, dict):
            names.update(node.get('properties', {}))
            for value in node.values():
                fields(value)
        elif isinstance(node, list):
            for value in node:
                fields(value)
    fields(model.model_json_schema())
    return [{'path': [part if type(part) is int or part in names else '<field>'
                      for part in item['loc']], 'type': item['type']}
            for item in error.errors(include_url=False, include_context=False, include_input=False)[:12]]


def review(prompt, images, observations, admission, audio=None, full_response=False, response_parser=None):
    """Caller has reserved the logical call. Every failure keeps that reservation."""
    if not CONFIGURED or os.getenv('OPENROUTER_MODEL', MODEL) != MODEL:
        raise failure('provider_configuration', 'Configure the OpenRouter key and the pinned model.', held=True)
    if not SUPPORTS_EPISODE and (admission.get('episode') or audio is not None):
        raise failure('provider_invalid_input', 'The pinned OpenRouter model supports the frame profile only.', held=True, status=422)
    if not 1 <= len(images) <= MAX_IMAGES:
        raise failure('provider_invalid_input', 'Frame count is outside the adapter limit.', held=True, status=422)
    content = [{'type': 'text', 'text': prompt}]
    for evidence, encoded in images:
        content.extend([{'type': 'text', 'text': f'Evidence {evidence["id"]} at {evidence["timestamp_ms"]}ms'},
                        {'type': 'image_url', 'image_url': {'url': 'data:image/jpeg;base64,' + encoded}}])
    if audio is not None:
        if not admission.get('episode') or len(audio)>12*1024*1024:
            raise failure('provider_invalid_input', 'Audio input exceeds the bounded episode profile.', held=True, status=422)
        content.append({'type':'input_audio', 'input_audio':{'data':audio,'format':'wav'}})
    max_output = 8192 if admission.get('episode') else MAX_OUTPUT
    body = {
        'model': MODEL, 'stream': False, 'max_tokens': max_output, 'temperature': 0.1,
        'reasoning': {'enabled': False},
        'messages': [{'role': 'user', 'content': content}],
        'response_format': {'type': 'json_schema', 'json_schema': {
            'name': 'fravli_observations', 'strict': True, 'schema': strict_schema(observations.model_json_schema())}},
        'provider': {'order': [PROVIDER], 'only': [PROVIDER], 'ignore': admission['excluded_providers'],
                     'data_collection': 'deny', 'require_parameters': True, 'allow_fallbacks': False,
                     'max_price': {'prompt': float(Decimal(PRICES['prompt']) * 1000000),
                                   'completion': float(Decimal(PRICES['completion']) * 1000000),
                                   **({'image': float(PRICES['image'])} if 'image' in PRICES else {}),
                                   'request': 0}},
    }
    validation_stage = 'transport'
    response_text = None
    validated_usage = None
    diagnostics = []
    try:
        with httpx.Client(timeout=120, trust_env=False, follow_redirects=False) as client:
            response = client.post(BASE_URL + '/chat/completions',
                                   headers={'Authorization': 'Bearer ' + os.getenv('OPENROUTER_API_KEY', '')}, json=body)
        if response.status_code != 200:
            raise retained_provider_error(response, admission)
        validation_stage = 'response_shape'
        payload = response.json()
        # Operator diagnostics contain identifiers/status only, never prompts,
        # media, completions, credentials or provider exception bodies.
        generation_id = payload.get('id')
        if not isinstance(generation_id, str) or not re.fullmatch(r'gen-[A-Za-z0-9-]{1,160}', generation_id):
            generation_id = None
        reported_provider = payload.get('provider')
        provider_label = reported_provider if isinstance(reported_provider, str) and reported_provider in POLICY.response_providers else 'unrecognized'
        log.info('openrouter response status=%s generation_id=%s provider=%s', response.status_code, generation_id, provider_label)
        if payload.get('error'):
            code = payload['error'].get('code')
            raise retained_provider_error(response, admission, code)
        validation_stage = 'response_route'
        # Response aliases belong only to the startup-selected route policy.
        # Haiku requires the Anthropic display name, including when omitted.
        if payload['model'] != MODEL or reported_provider not in POLICY.response_providers:
            raise ValueError('Unexpected response route')
        validation_stage = 'usage'
        raw_usage = payload.get('usage') or {}
        tokens = {}
        for field in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            value = raw_usage.get(field)
            if value is not None:
                if type(value) is not int or value < 0:
                    raise ValueError('Invalid token usage')
                tokens[field] = value
        if tokens.get('prompt_tokens', 0) > CONTEXT or tokens.get('completion_tokens', 0) > max_output:
            raise ValueError('Provider exceeded pinned limits')
        cost = raw_usage.get('cost')
        actual = decimal_value(cost) if cost is not None else None
        if actual is not None and actual > Decimal(admission['upper_usd']):
            raise ValueError('Provider exceeded reserved cost')
        validated_usage = {
            'provider': 'openrouter', 'model': MODEL, 'upstream_provider': reported_provider,
            'requested_route': PROVIDER, 'generation_id': generation_id,
            'tokens': tokens, 'actual_cost_usd': str(actual) if actual is not None else None,
            'estimated_cost_usd': None, 'price_bound_usd': admission['price_bound_usd'],
            'reserved_cost_usd': admission['upper_usd'],
            'cost_note': 'Provider-reported usage.cost; reservation retained independently. Missing cost is unknown.',
        }
        validation_stage = 'output_completion'
        choices = payload['choices']
        if len(choices) != 1:
            raise ValueError('Ambiguous model output')
        response_text = choices[0]['message']['content']
        if choices[0]['finish_reason'] != 'stop':
            raise ValueError('Incomplete model output')
        validation_stage = 'output_schema'
        try:
            if response_parser is not None:
                parsed = response_parser(response_text)
            else:
                parsed = observations.model_validate_json(response_text).model_dump()
        except ValidationError as exc:
            diagnostics = schema_diagnostics(exc, observations)
            log.warning('openrouter schema diagnostics=%s', diagnostics)
            raise
        return (parsed if full_response else parsed['issues']), validated_usage
    except httpx.TimeoutException:
        raise failure('provider_timeout', 'OpenRouter timed out; its reservation remains held.', held=True, status=504) from None
    except httpx.HTTPError:
        raise failure('provider_transport_error', 'OpenRouter transport failed; its reservation remains held.', held=True, status=502) from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, InvalidOperation):
        log.warning('openrouter validation failed stage=%s', validation_stage)
        error = failure('provider_invalid_response', 'OpenRouter returned invalid or incomplete output; its reservation remains held.', held=True, status=502)
        # Private exception attributes are never part of HTTP detail or logs.
        # The gateway persists them only to the fenced, operator-only held call.
        if validated_usage is not None:
            error.private_usage = validated_usage
            error.private_audit = {'validation_stage':validation_stage, 'schema_diagnostics':diagnostics,
                                   'response_text':response_text if isinstance(response_text, str) and len(response_text.encode('utf-8')) <= 256 * 1024 else None}
        raise error from None
