import httpx
import pytest
from fastapi import HTTPException
from fravli import api
from fravli.errors import MESSAGES, DEFAULT, public_failure


def error(payload, status=502):
    request=httpx.Request('POST','https://internal.invalid')
    return httpx.HTTPStatusError('secret-exception',request=request,
                                response=httpx.Response(status,json=payload,request=request))


@pytest.mark.parametrize('code',list(MESSAGES))
def test_known_errors_map_without_forwarding_provider_text(code):
    message=public_failure(error({'detail':{'code':code,'message':'secret-provider-text'}}))
    assert message==MESSAGES[code]
    assert len(message)<=250
    assert 'secret' not in message


@pytest.mark.parametrize('payload',[{}, {'detail':'secret'}, {'detail':None}, {'detail':{'code':'secret'}}, []])
def test_unknown_response_never_leaks(payload):
    assert public_failure(error(payload))==DEFAULT


def test_exception_text_is_not_published():
    assert public_failure(ValueError('secret path and provider response'))==DEFAULT
    assert 'secret' not in public_failure(ValueError('secret'),'media')
    assert public_failure(ValueError('The upload has no video stream'),'media')=='The upload has no video stream'


def budget(status='available',remaining='2'):
    return {'status':status,'remaining_usd':remaining,'per_review_limit_usd':'.20'}


PROFILE={'id':'openrouter-frames','minimum_allowance_usd':'.12'}
@pytest.mark.parametrize('value,code',[(budget('expired'),'demo_expired'),(budget('exhausted'),'demo_budget_exhausted'),
    (budget('unavailable'),'budget_unavailable'),(budget(remaining='.119'),'demo_budget_exhausted')])
def test_paid_admission_has_meaningful_fail_closed_error(value,code):
    with pytest.raises(HTTPException) as exc: api.check_review_allowance(PROFILE,value)
    assert exc.value.detail['code']==code
    assert exc.value.detail['message']==MESSAGES[code]


def test_fixture_still_works_and_exact_allowance_is_admitted():
    api.check_review_allowance({'id':'fixture'},budget('unavailable'))
    api.check_review_allowance(PROFILE,budget(remaining='.12'))


@pytest.mark.parametrize('value',[{},None,{'status':'available','limit_usd':'NaN'}])
def test_malformed_budget_response_fails_closed(monkeypatch,value):
    monkeypatch.setattr(api,'rpc',lambda *args,**kwargs:value)
    assert api.read_demo_budget()['status']=='unavailable'


def test_metadata_timeout_does_not_claim_a_held_reservation():
    value=public_failure(error({'detail':{'code':'provider_timeout','reservation_held':False}}))
    assert 'No AI request was started' in value
    assert 'held' not in value


def test_existing_paid_request_replays_even_when_budget_is_unavailable(monkeypatch):
    from contextlib import contextmanager
    class Result:
        def fetchone(self): return {'id':'original','asset_id':'asset','profile_id':'openrouter-frames'}
    class Connection:
        def execute(self,*args): return Result()
    @contextmanager
    def db(): yield Connection()
    monkeypatch.setattr(api,'database',db)
    monkeypatch.setattr(api,'profiles',lambda connection=None:[{**PROFILE,'available':True}])
    monkeypatch.setattr(api,'read_demo_budget',lambda:pytest.fail('Replay must not read current budget'))
    from starlette.requests import Request
    request=Request({'type':'http','headers':[(b'idempotency-key',b'repeat-request')]})
    result=api.review(api.StartReview(asset_id='asset',profile_id='openrouter-frames'),request,{'id':'owner'})
    assert result=={'id':'original'}
