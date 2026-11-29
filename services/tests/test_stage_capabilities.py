"""Workers receive the minimum storage permissions needed for their stage."""
import pytest
from fastapi import HTTPException
from fravli.common import verify_capability
from fravli.orchestrator import stage_capability


def test_review_and_ai_evidence_grants_cannot_write_or_delete(monkeypatch):
    monkeypatch.setenv('MEDIA_SIGNING_KEY','s'*64)
    grant=stage_capability('asset','review')
    verify_capability(grant,'asset','read')
    for operation in ['write','delete']:
        with pytest.raises(HTTPException) as error:
            verify_capability(grant,'asset',operation)
        assert error.value.status_code==403


def test_media_grant_can_prepare_only_its_asset(monkeypatch):
    monkeypatch.setenv('MEDIA_SIGNING_KEY','s'*64)
    grant=stage_capability('asset','media')
    verify_capability(grant,'asset','read')
    verify_capability(grant,'asset','write')
    with pytest.raises(HTTPException):
        verify_capability(grant,'other-asset','write')
    with pytest.raises(HTTPException):
        verify_capability(grant,'asset','delete')
