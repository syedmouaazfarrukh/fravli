"""Allowance unit/contract checks. Mocked SQL is not proof of concurrent admission."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from fravli import orchestrator
from fravli.budget import (BudgetConfig, BudgetDenied, BudgetUnavailable, allowance,
                           check_admission, money)


def config(total='2', review='.20', daily='2', expiry=None):
    return BudgetConfig(Decimal(total), Decimal(review), Decimal(daily), expiry)


@pytest.mark.parametrize('bad', ['NaN', 'sNaN', 'Infinity', '-Infinity', '-.01', '', 'invalid', '1e1000', '1e-1000'])
def test_invalid_money_rejected(bad):
    with pytest.raises(BudgetUnavailable):
        money(bad)


def test_defaults_and_exact_decimal_totals(monkeypatch):
    for key in ['DEMO_BUDGET_USD','REVIEW_BUDGET_USD','DAILY_BUDGET_USD','DEMO_EXPIRES_AT']:
        monkeypatch.delenv(key, raising=False)
    limits=BudgetConfig.from_env()
    assert limits == config(review=".24")
    view=allowance(limits, Decimal('.10'), Decimal('.20'))
    assert view['remaining_usd']=='1.70'
    assert view['allocated_usd']=='0.10'
    assert view['status']=='available'
    check_admission(limits,Decimal('.10'),Decimal('1.90'),Decimal('.10'),Decimal('1.90'))
    assert allowance(limits,Decimal('2'),Decimal('0'))['status']=='exhausted'
    assert allowance(limits,Decimal('2.5'),Decimal('.1'))['remaining_usd']=='0'


@pytest.mark.parametrize('key', ['DEMO_BUDGET_USD','REVIEW_BUDGET_USD','DAILY_BUDGET_USD'])
@pytest.mark.parametrize('value', ['NaN','-1','oops'])
def test_bad_configuration_fails_closed(monkeypatch,key,value):
    monkeypatch.setenv(key,value)
    with pytest.raises(BudgetUnavailable):
        BudgetConfig.from_env()


@pytest.mark.parametrize('stamp', ['2026-12-01', '2026-12-01T00:00:00', '2026-12-01T00:00:00+02:00',
                                    '2026-12-01T00:00:00+00:00', '2026-13-01T00:00:00Z'])
def test_expiry_requires_explicit_strict_utc(monkeypatch,stamp):
    monkeypatch.setenv('DEMO_EXPIRES_AT',stamp)
    with pytest.raises(BudgetUnavailable):
        BudgetConfig.from_env()


def test_expiry_boundary_and_midnight_do_not_restore_allowance(monkeypatch):
    monkeypatch.setenv('DEMO_EXPIRES_AT','2026-12-03T00:00:00Z')
    limits=BudgetConfig.from_env()
    expiry=limits.expires_at
    assert allowance(limits,Decimal('1'),Decimal('0'),expiry-timedelta(microseconds=1))['status']=='available'
    assert allowance(limits,Decimal('1'),Decimal('0'),expiry)['status']=='expired'
    with pytest.raises(BudgetDenied) as err:
        check_admission(limits,Decimal('.1'),Decimal('1'),Decimal('0'),Decimal('0'),expiry)
    assert err.value.detail['code']=='demo_expired'
    # Daily spend can be zero after midnight; durable lifetime spend still denies.
    with pytest.raises(BudgetDenied) as err:
        check_admission(config(),Decimal('.1'),Decimal('2'),Decimal('0'),Decimal('0'))
    assert err.value.detail['code']=='demo_budget_exhausted'


@pytest.mark.parametrize('total,review,daily,code', [
    ('1.95','0','0','demo_budget_exhausted'),
    ('1','.15','1','review_budget_exceeded'),
    ('1','0','1.95','daily_budget_exhausted'),
])
def test_denials_are_stable_and_not_retryable(total,review,daily,code):
    with pytest.raises(BudgetDenied) as err:
        check_admission(config(),Decimal('.1'),Decimal(total),Decimal(review),Decimal(daily))
    assert err.value.detail['code']==code
    assert err.value.detail['retryable'] is False


@pytest.mark.parametrize('value', ['NaN','Infinity','-.1','20.01'])
def test_reservation_rejects_bad_wire_amounts(value):
    with pytest.raises(ValidationError):
        orchestrator.Reservation(call_id='call',job_id='job',stage_id='stage',worker='worker',fence=1,upper_usd=value)


class Cursor:
    def __init__(self,row): self.row=row
    def fetchone(self): return self.row


class Connection:
    def __init__(self,old=None): self.queries=[];self.old=old
    def execute(self,query,args=None):
        self.queries.append((query,args))
        if 'WHERE call_id=' in query: return Cursor(self.old)
        if 'AS allocated' in query: return Cursor({'allocated':Decimal('.3'),'held':Decimal('.2')})
        if 'AS used' in query: return Cursor({'used':Decimal('0')})
        return Cursor(None)


def install_connection(monkeypatch,conn):
    @contextmanager
    def db(): yield conn
    monkeypatch.setattr(orchestrator,'database',db)
    monkeypatch.setattr(orchestrator,'authorize',lambda *args:None)
    monkeypatch.setattr(orchestrator,'locked_stage',lambda *args:{'job_id':'job'})
    for key in ['DEMO_BUDGET_USD','REVIEW_BUDGET_USD','DAILY_BUDGET_USD','DEMO_EXPIRES_AT']:
        monkeypatch.delenv(key,raising=False)


def body():
    return orchestrator.Reservation(call_id='call',job_id='job',stage_id='stage',worker='worker',fence=1,upper_usd='.1')


def test_admission_lock_precedes_every_budget_read_and_insert(monkeypatch):
    conn=Connection();install_connection(monkeypatch,conn)
    assert orchestrator.reserve(body(),None)=={'admitted':True}
    queries=[q for q,args in conn.queries]
    lock=next(i for i,q in enumerate(queries) if 'pg_advisory_xact_lock' in q)
    assert all(i>lock for i,q in enumerate(queries) if 'sum(reserved_usd)' in q or 'INSERT INTO workflow.calls' in q)
    lifetime=next(q for q in queries if 'sum(reserved_usd)' in q and 'WHERE' not in q)
    assert lifetime.endswith('FROM workflow.calls')
    assert isinstance(conn.queries[-1][1][-1],Decimal)


def test_cached_call_still_returns_without_new_admission(monkeypatch):
    conn=Connection({'status':'settled','result':{'issues':[]}});install_connection(monkeypatch,conn)
    monkeypatch.setenv('DEMO_BUDGET_USD','0')
    assert orchestrator.reserve(body(),None)=={'cached':{'issues':[]}}
    assert not any('INSERT' in q for q,args in conn.queries)


def test_uncertain_call_is_never_repeated(monkeypatch):
    conn=Connection({'status':'reserved','result':None});install_connection(monkeypatch,conn)
    with pytest.raises(HTTPException) as err:
        orchestrator.reserve(body(),None)
    assert err.value.status_code==409


def test_budget_endpoint_totals_and_unavailable(monkeypatch):
    conn=Connection();install_connection(monkeypatch,conn)
    value=orchestrator.demo_budget(None)
    assert value['allocated_usd']=='0.3' and value['held_usd']=='0.2'
    assert value['remaining_usd']=='1.5'
    assert 'WHERE created_at' not in conn.queries[-1][0]
    monkeypatch.setenv('DEMO_BUDGET_USD','broken')
    assert orchestrator.demo_budget(None)['status']=='unavailable'
    assert orchestrator.demo_budget(None)['remaining_usd']=='0'
    with pytest.raises(HTTPException) as err:
        orchestrator.reserve(body(),None)
    assert err.value.status_code==503


def test_budget_authentication_is_not_swallowed(monkeypatch):
    def denied(*args): raise HTTPException(401,'denied')
    monkeypatch.setattr(orchestrator,'authorize',denied)
    with pytest.raises(HTTPException) as err:
        orchestrator.demo_budget(None)
    assert err.value.status_code==401
