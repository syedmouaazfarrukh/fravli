"""Public errors are fixed copy, never raw provider bodies or exception strings."""
import httpx

MESSAGES = {
    'provider_connection_expired': 'Your Anthropic connection expired, was removed or changed, or the server restarted. Reconnect in Settings and start a new review. This review cannot switch to another key.',
    'demo_budget_exhausted': 'The shared demo allowance is exhausted or too small for this review. Contact the demo owner for more allowance. You can still try the free fixture.',
    'demo_expired': 'This demo has expired. Contact the demo owner to extend access. The free fixture is still available.',
    'review_budget_exceeded': 'This review would exceed its AI budget. Contact the demo owner to adjust the review limit.',
    'daily_budget_exhausted': 'Today’s AI allowance is too small for this review. Try another day or contact the demo owner.',
    'budget_unavailable': 'The demo allowance could not be checked. AI reviews are paused until it is available. You can still use the free fixture.',
    'provider_credits_exhausted': 'The AI provider has no usable credit for this request. Contact the demo owner to fund or replace the provider connection. Your demo allowance is separate.',
    'provider_configuration': 'The AI provider connection needs attention. Contact the demo owner to check the API key and permissions.',
    'provider_request_blocked': 'The AI provider blocked this request. This can involve permissions, provider limits or content policy; it does not necessarily mean the API key is invalid. No automatic retry was made. Contact the demo owner.',
    'provider_rate_limited': 'The AI provider is handling too many requests. No automatic retry was made. Contact the demo owner before starting another paid review.',
    'provider_unavailable': 'The selected AI model is unavailable. Contact the demo owner to check the provider connection.',
    'provider_timeout': 'The AI provider took too long to reply. The result and charge are uncertain, so the reserved allowance remains held. Contact the demo owner before retrying.',
    'provider_transport_error': 'The AI connection was interrupted. The result and charge are uncertain, so the reserved allowance remains held. Contact the demo owner before retrying.',
    'provider_catalog_drift': 'The model’s price or capabilities changed. AI reviews are paused until the demo owner checks the connection.',
    'provider_budget_configuration': 'The AI spending limit needs attention. Contact the demo owner. No new AI request was authorized.',
    'provider_invalid_input': 'The selected video evidence could not be sent for analysis. Contact the demo owner for help.',
    'provider_invalid_response': 'The AI response could not be validated. No findings were published. The reserved allowance remains held; contact the demo owner before retrying.',
    'provider_invalid_evidence': 'The AI findings did not match the video evidence. No findings were published. Contact the demo owner before retrying.',
    'provider_request_failed': 'The AI request failed. No automatic retry was made. Contact the demo owner to check the provider before another paid review.',
}
MESSAGES['demo_budget_unavailable'] = MESSAGES['budget_unavailable']
DEFAULT = 'This review could not be completed. Contact the demo owner for help before starting another paid review.'


def detail(code):
    return {'code': code if code in MESSAGES else 'review_failed',
            'message': MESSAGES.get(code, DEFAULT), 'retryable': False}


def public_failure(exc, kind='review'):
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            body = exc.response.json()
            info = body.get('detail', {})
            code = info.get('code')
            if code == 'provider_timeout' and info.get('reservation_held') is False:
                return 'The AI provider could not be checked in time. No AI request was started. Please try again later.'
            return MESSAGES.get(code, DEFAULT)
        except (ValueError, AttributeError, TypeError):
            return DEFAULT
    if kind == 'media' and isinstance(exc, ValueError):
        # Decoder failures originate in controlled code; never forward arbitrary text.
        from .common import MAX_DURATION
        allowed = {
            'The video could not be decoded; export a standard MP4 or WebM and retry',
            'The upload has no video stream',
            'Video resolution exceeds the 4096×4096 pixel limit',
            f'Upload a video between 0 and {MAX_DURATION} seconds long',
        }
        if str(exc) in allowed:
            return str(exc)
        return 'The video could not be prepared for review. Export a standard MP4 or WebM and try again.'
    return DEFAULT
