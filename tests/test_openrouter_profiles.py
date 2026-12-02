"""Profiles disclose selected route and never advertise unsupported audio."""
from decimal import Decimal
from fravli.common import profiles


def configured(monkeypatch,model):
    for key,value in {'ENABLE_LIVE_AI':'true','ENABLE_OPENROUTER':'true',
                      'ENABLE_OPENROUTER_EPISODE':'true','ENABLE_VISUAL_VERIFICATION':'true',
                      'OPENROUTER_MODEL':model,'OPENROUTER_CALL_RESERVATION_USD':'0.24'}.items():
        monkeypatch.setenv(key,value)
    return {p['id']:p for p in profiles()}


def test_haiku_frames_with_budget_and_audio_unavailable(monkeypatch):
    values=configured(monkeypatch,'anthropic/claude-haiku-4.5')
    assert values['openrouter-frames']['available']
    assert 'Claude Haiku 4.5' in values['openrouter-frames']['description']
    assert Decimal(values['openrouter-frames']['minimum_allowance_usd'])==Decimal('.48')
    assert not values['openrouter-episode']['available']
    assert 'not direct audio' in values['openrouter-episode']['reason']


def test_lite_episode_remains_configurable(monkeypatch):
    values=configured(monkeypatch,'google/gemini-2.5-flash-lite')
    assert values['openrouter-frames']['available'] and values['openrouter-episode']['available']
    assert 'Gemini Flash Lite' in values['openrouter-frames']['description']
    monkeypatch.setenv('ENABLE_OPENROUTER_EPISODE','false')
    assert not next(p for p in profiles() if p['id']=='openrouter-episode')['available']


def test_unknown_model_is_unavailable_without_echoing_configuration(monkeypatch):
    values=configured(monkeypatch,'private-invalid-value')
    for key in ['openrouter-frames','openrouter-episode']:
        assert not values[key]['available']
        assert 'private-invalid-value' not in str(values[key])
    monkeypatch.setenv('ENABLE_LIVE_AI','false')
    assert next(p for p in profiles() if p['id']=='fixture')['available']
    assert not any(p['available'] for p in profiles() if p['mode']=='live')


def test_haiku_default_reservation_matches_preflight(monkeypatch):
    configured(monkeypatch, 'anthropic/claude-haiku-4.5')
    monkeypatch.delenv('OPENROUTER_CALL_RESERVATION_USD', raising=False)
    frame = next(p for p in profiles() if p['id'] == 'openrouter-frames')
    assert Decimal(frame['minimum_allowance_usd']) == Decimal('.48')
