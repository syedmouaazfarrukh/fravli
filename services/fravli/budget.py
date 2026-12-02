"""Conservative demo allowances: Decimal arithmetic over durable reservations."""
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

ZERO = Decimal('0')
EXPLANATION = ('Shared lifetime demo allowance, not a provider wallet or invoice. '
               'Completed calls retain their conservative reservation; uncertain calls remain held. '
               'The allowance does not reset at midnight or service restart.')


class BudgetUnavailable(ValueError):
    pass


class BudgetDenied(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.detail = {'code': code, 'message': message, 'retryable': False}


def money(value):
    """Never pass through binary floating-point arithmetic or accept nonfinite amounts."""
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise BudgetUnavailable('Invalid allowance amount') from None
    if not result.is_finite() or result < ZERO:
        raise BudgetUnavailable('Invalid allowance amount')
    # Bound precision before arithmetic: otherwise Decimal's context can silently
    # round sub-cent overshoots or hostile exponent strings. Twelve fractional
    # places are well below provider price precision and keep sums exact.
    parts = result.as_tuple()
    if len(parts.digits) > 24 or not -12 <= parts.exponent <= 12 or result.adjusted() > 11:
        raise BudgetUnavailable('Allowance amount exceeds supported precision')
    return result


def decimal_string(value):
    return format(value, 'f')


@dataclass(frozen=True)
class BudgetConfig:
    lifetime: Decimal
    per_review: Decimal
    daily: Decimal
    expires_at: datetime | None = None

    @classmethod
    def from_env(cls):
        expiry = os.getenv('DEMO_EXPIRES_AT', '')
        parsed = None
        if expiry:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z', expiry):
                raise BudgetUnavailable('DEMO_EXPIRES_AT must be a UTC timestamp ending in Z')
            try:
                parsed = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
            except ValueError:
                raise BudgetUnavailable('Invalid demo expiry') from None
        return cls(money(os.getenv('DEMO_BUDGET_USD', '2')),
                   money(os.getenv('REVIEW_BUDGET_USD', '0.24')),
                   money(os.getenv('DAILY_BUDGET_USD', '2')), parsed)


def allowance(config, allocated, held, now=None):
    allocated, held = money(allocated), money(held)
    now = now or datetime.now(timezone.utc)
    remaining = max(ZERO, config.lifetime - allocated - held)
    expired = config.expires_at is not None and now >= config.expires_at
    return {'limit_usd': decimal_string(config.lifetime),
            'allocated_usd': decimal_string(allocated), 'held_usd': decimal_string(held),
            'remaining_usd': decimal_string(remaining),
            'per_review_limit_usd': decimal_string(config.per_review),
            'status': 'expired' if expired else 'available' if remaining > ZERO else 'exhausted',
            'expires_at': config.expires_at.isoformat().replace('+00:00', 'Z') if config.expires_at else None,
            'explanation': EXPLANATION}


def unavailable_allowance():
    return {'limit_usd': '0', 'allocated_usd': '0', 'held_usd': '0', 'remaining_usd': '0',
            'per_review_limit_usd': '0', 'status': 'unavailable', 'expires_at': None,
            'explanation': 'Allowance information is unavailable; new calls are blocked. '
                           'Displayed zeros are placeholders, not measured spending. ' + EXPLANATION}


def check_admission(config, upper, lifetime_used, review_used, daily_used, now=None):
    upper, lifetime_used, review_used, daily_used = map(money, (upper, lifetime_used, review_used, daily_used))
    if upper > Decimal('20'):
        raise BudgetUnavailable('Reservation exceeds maximum')
    now = now or datetime.now(timezone.utc)
    if config.expires_at is not None and now >= config.expires_at:
        raise BudgetDenied('demo_expired', 'This demo has expired. Contact the demo owner to continue.')
    if lifetime_used + upper > config.lifetime or lifetime_used >= config.lifetime:
        raise BudgetDenied('demo_budget_exhausted', 'The shared demo allowance is exhausted or too small for this review.')
    if review_used + upper > config.per_review:
        raise BudgetDenied('review_budget_exceeded', 'This review would exceed its allowed AI budget.')
    if daily_used + upper > config.daily:
        raise BudgetDenied('daily_budget_exhausted', 'The daily AI allowance is too small for this review.')
