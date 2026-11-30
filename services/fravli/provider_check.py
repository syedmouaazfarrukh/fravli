"""Operator-only Gemini metadata check. Never generates content or uploads media."""
import json
import os
import re

import httpx


def check_gemini():
    key = os.getenv('GEMINI_API_KEY', '')
    model = os.getenv('GEMINI_MODEL', '')
    if not key:
        return {'status': 'missing_key', 'message': 'Run python3 scripts/connect_gemini.py locally.'}
    if not re.fullmatch(r'[A-Za-z0-9._-]+', model) or model in {'.', '..'}:
        return {'status': 'invalid_model', 'message': 'Set GEMINI_MODEL to a model ID, not a URL.'}
    try:
        # No redirects/proxies: the credential goes only to the official endpoint.
        with httpx.Client(timeout=20, trust_env=False, follow_redirects=False) as client:
            response = client.get(
                f'https://generativelanguage.googleapis.com/v1beta/models/{model}',
                headers={'x-goog-api-key': key})
            if response.status_code != 200:
                return {'status': 'provider_rejected', 'http_status': response.status_code,
                        'message': 'Check model access, API key restrictions and account configuration.'}
            payload = response.json()
        methods = payload.get('supportedGenerationMethods') if isinstance(payload, dict) else None
        if not isinstance(methods, list) or 'generateContent' not in methods:
            return {'status': 'unsupported', 'message': 'Model metadata does not advertise generateContent.'}
        return {'status': 'metadata_ok', 'model': model,
                'message': 'Model metadata is accessible. Image/schema support, quota and billing still need a live review.'}
    except (httpx.HTTPError, ValueError, TypeError):
        # Provider bodies and exception strings can contain credentials or requests.
        return {'status': 'check_failed', 'message': 'Network failure or invalid model metadata; no automatic retry.'}


def main():
    result = check_gemini()
    result.update(generation_calls=0, media_uploaded=False)
    print(json.dumps(result))
    return 0 if result['status'] == 'metadata_ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
