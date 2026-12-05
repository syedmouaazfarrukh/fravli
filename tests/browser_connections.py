"""Mocked session-key UI contract. No real key, provider call or backend is used."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.environ.get('FRAVLI_BROWSER_BASE', 'http://localhost:18739')
OUT = Path('/tmp/fravli-connections-qa')
OUT.mkdir(exist_ok=True)
FAKE_KEY = 'sk-ant-browser-test-not-a-real-key-1234567890'

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = context.new_page()
    state = {'connected': False, 'reject': False}
    calls = []
    errors = []
    page.on('pageerror', lambda error: (errors.append(str(error)), print('Browser error:', str(error))))

    def api(route):
        path = route.request.url.split('/api', 1)[1]
        method = route.request.method
        calls.append((method, path))
        if path == '/session':
            route.fulfill(json={'csrf_token': 'test-csrf'})
        elif path == '/demo-budget':
            route.fulfill(json={'status': 'available', 'remaining_usd': '4.96', 'limit_usd': '5.40',
                               'allocated_usd': '0', 'held_usd': '.44', 'per_review_limit_usd': '.44'})
        elif path == '/profiles':
            route.fulfill(json={'profiles': [
                {'id': 'fixture', 'name': 'Fixture', 'available': True, 'mode': 'fixture', 'description': 'Sample notes'},
                {'id': 'anthropic-frames', 'name': 'Anthropic frames', 'available': state['connected'], 'mode': 'live',
                 'minimum_allowance_usd': '.24', 'description': 'Sampled frames and transcript'}]})
        elif path == '/connections/anthropic':
            if method in ('PUT', 'DELETE'):
                assert route.request.headers['x-csrf-token'] == 'test-csrf'
                if method == 'PUT':
                    assert route.request.post_data_json == {'api_key': FAKE_KEY, 'consent': True}
                    if state['reject']:
                        # Even a malicious/error response echoing the key must not reach the UI.
                        route.fulfill(status=400, json={'detail': FAKE_KEY})
                        return
                state['connected'] = method == 'PUT'
            route.fulfill(json={'enabled': True, 'connected': state['connected'], 'expires_at': None,
                               'model': 'claude-haiku-4-5', 'validation': 'not_tested', 'message': ''})
        else:
            raise AssertionError(f'Unexpected API request: {method} {path}')

    page.route('**/api/**', api)
    page.goto(BASE + '/studio/new', wait_until='networkidle')
    expect(page.get_by_text('AI not connected', exact=True)).to_be_visible(timeout=30000)
    page.get_by_label('Review spending limit and AI connection', exact=True).click()
    expect(page.get_by_label('Spending limit breakdown')).to_contain_text('not money or credit')
    expect(page.get_by_label('Spending limit breakdown')).to_contain_text('$4.96 remaining of $5.40')
    page.keyboard.press('Escape')
    page.get_by_role('link', name='Connect Anthropic', exact=True).click()
    field = page.get_by_label('Anthropic API key', exact=True)
    expect(field).to_be_visible()
    assert field.get_attribute('type') == 'password'
    assert field.get_attribute('autocomplete') == 'off'
    field.fill(FAKE_KEY)
    expect(page.get_by_role('button', name='Save session key')).to_be_disabled()
    page.get_by_role('checkbox').check()
    page.get_by_role('button', name='Save session key').click()
    expect(page.get_by_text('Saved · live test pending', exact=True)).to_be_visible()
    expect(page.get_by_label('Replace Anthropic API key', exact=True)).to_have_value('')
    assert FAKE_KEY not in page.content()
    assert FAKE_KEY not in page.evaluate('JSON.stringify({...localStorage,...sessionStorage})')
    assert not any(path in ('/assets', '/reviews') for _, path in calls)
    page.screenshot(path=str(OUT / 'connected-desktop.png'), full_page=True)
    for width in (320, 390, 768):
        page.set_viewport_size({'width': width, 'height': 844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(OUT / 'connected-mobile.png'), full_page=True)
    page.get_by_role('button', name='Disconnect key').click()
    expect(page.get_by_text('AI not connected', exact=True)).to_be_visible(timeout=30000)
    state['reject'] = True
    field = page.get_by_label('Anthropic API key', exact=True)
    field.fill(FAKE_KEY)
    page.get_by_role('checkbox').check()
    page.get_by_role('button', name='Save session key').click()
    expect(page.get_by_role('region', name='Your Anthropic connection').get_by_role('alert')).to_contain_text('The key could not be saved')
    expect(field).to_have_value('')
    assert FAKE_KEY not in page.content()
    assert FAKE_KEY not in page.evaluate('JSON.stringify({...localStorage,...sessionStorage})')
    assert not errors, errors
    context.close()
    browser.close()

print('PASS: consent, CSRF, save/disconnect, error redaction, no browser key retention, no generation, truthful limit, responsive layout')
