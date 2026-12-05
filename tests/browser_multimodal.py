"""Mocked multimodal studio contracts; all /api traffic stays in this process.

Requires the built local studio and Playwright Chromium. The media response is
the repository's owned six-second demo, served by the route mock with Range
support. No uploads, actual reviews, transcription or provider calls occur.
"""
import os
from pathlib import Path
import re
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('FRAVLI_BASE_URL', 'http://localhost:18730').rstrip('/')
OUTPUT = Path(os.environ.get('FRAVLI_BROWSER_OUTPUT', '/tmp/fravli-multimodal-qa'))
OUTPUT.mkdir(parents=True, exist_ok=True)
MEDIA = (ROOT / 'apps/studio/public/demo.mp4').read_bytes()
REVIEW_ID = '22222222-2222-4222-8222-222222222222'
ASSET_ID = '33333333-3333-4333-8333-333333333333'
PROFILES = [
    {'id': 'fixture', 'name': 'Demo fixture', 'description': 'Simulated findings only.',
     'available': True, 'mode': 'fixture'},
    {'id': 'openrouter-frames', 'name': 'OpenRouter · sampled frames',
     'description': 'Selected frames are sent to the configured cloud model.',
     'available': True, 'mode': 'live', 'minimum_allowance_usd': '0.12'},
    {'id': 'anthropic-frames', 'name': 'Anthropic · frames and dialogue',
     'description': 'Selected frames and available dialogue are sent to Anthropic.',
     'available': True, 'mode': 'live', 'minimum_allowance_usd': '0.12'},
]
STORY_TEXT = 'I will return before sunrise.'
SECOND_TEXT = 'The door was already open.'
AUDIO_TEXT = 'The measured signal clips at this interval; inspect the original audio.'
ISSUES = [
    {'id': 'story-note', 'start_ms': 2000, 'end_ms': 2500, 'category': 'story', 'severity': 'minor',
     'description': 'Check whether this dialogue transition explains the character’s next action.',
     'evidence_ids': ['speech-1'], 'verification': 'baseline_unverified'},
    {'id': 'audio-note', 'start_ms': 4000, 'end_ms': 4500, 'category': 'audio', 'severity': 'minor',
     'description': 'Inspect the sustained clipping in this measured audio segment.',
     'evidence_ids': ['audio-1'], 'verification': 'baseline_unverified'},
]
REVIEW = {
    'id': REVIEW_ID, 'asset_id': ASSET_ID, 'filename': 'owned-multimodal-sample.mp4',
    'status': 'partial', 'stage': 'review', 'profile_id': 'anthropic-frames', 'mode': 'live',
    'duration_ms': 6000, 'created_at': '2026-12-02T10:00:00Z', 'media_ready': True,
    'evidence': [
        {'id': 'speech-1', 'timestamp_ms': 1000, 'end_ms': 1800, 'kind': 'transcript', 'text': STORY_TEXT},
        {'id': 'audio-1', 'timestamp_ms': 3000, 'end_ms': 4500, 'kind': 'audio', 'text': AUDIO_TEXT},
    ],
    'transcript': {'status': 'ready', 'segments': [
        {'id': 'speech-1', 'start_ms': 1000, 'end_ms': 1800, 'text': STORY_TEXT},
        {'id': 'speech-2', 'start_ms': 5000, 'end_ms': 5700, 'text': SECOND_TEXT},
    ]},
    'usage': {'rejected_candidates': 1, 'sampled_frames': 48, 'available_frames': 175,
              'verification': {'status':'completed','selected':2,'accepted':1,'omitted':1,'capacity_withheld':0}},
    'coverage': [
        {'category': 'character_consistency', 'status': 'partial', 'reason': 'Sampled frames only.'},
        {'category': 'continuity', 'status': 'partial', 'reason': 'Sampled frames only.'},
        {'category': 'visual_defect', 'status': 'partial', 'reason': 'Sampled frames only.'},
        {'category': 'lip_sync', 'status': 'unsupported', 'reason': 'No validated audiovisual detector.'},
        {'category': 'audio', 'status': 'partial', 'reason': 'Signal checks only; editorial intent is not determined.'},
        {'category': 'story', 'status': 'partial', 'reason': 'Sampled frames and automatic dialogue; human review required.'},
    ],
}


def seeked(page, seconds):
    page.wait_for_function(
        '(time) => {const v=document.querySelector("video"); return v && !v.seeking && v.readyState >= 2 && Math.abs(v.currentTime-time)<0.15;}',
        arg=seconds,
    )
    assert page.locator('video').evaluate('(video) => video.paused'), 'Seeking must not force autoplay'


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 1440, 'height': 1000}, service_workers='block')
    page = context.new_page()
    errors, requests, mutations, unexpected = [], [], [], []
    page.on('pageerror', lambda error: errors.append(str(error)))

    def route_api(route):
        request = route.request
        path = urlparse(request.url).path
        requests.append(path)
        if request.method != 'GET':
            mutations.append((request.method, path))
            route.fulfill(status=405, json={'detail': 'No mutations are allowed in this mocked test.'})
            return
        if path == '/api/session':
            route.fulfill(json={'csrf_token': 'mocked-csrf'})
        elif path == '/api/profiles':
            route.fulfill(json={'profiles': PROFILES, 'limits': {'max_duration_seconds': 240}})
        elif path == '/api/demo-budget':
            route.fulfill(json={'status': 'available', 'remaining_usd': '2', 'limit_usd': '2',
                                'allocated_usd': '0', 'held_usd': '0', 'per_review_limit_usd': '.20', 'expires_at': None})
        elif path == f'/api/reviews/{REVIEW_ID}':
            route.fulfill(json=REVIEW)
        elif path == f'/api/reviews/{REVIEW_ID}/issues':
            route.fulfill(json={'issues': ISSUES})
        elif path == f'/api/assets/{ASSET_ID}/media':
            requested_range = request.headers.get('range')
            headers = {'Accept-Ranges': 'bytes', 'Content-Type': 'video/mp4'}
            if requested_range:
                match = re.fullmatch(r'bytes=(\d+)-(\d*)', requested_range)
                if not match:
                    route.fulfill(status=416, headers={'Content-Range': f'bytes */{len(MEDIA)}'})
                    return
                start = int(match.group(1))
                end = min(int(match.group(2)) if match.group(2) else len(MEDIA) - 1, len(MEDIA) - 1)
                if start > end:
                    route.fulfill(status=416, headers={'Content-Range': f'bytes */{len(MEDIA)}'})
                    return
                headers['Content-Range'] = f'bytes {start}-{end}/{len(MEDIA)}'
                route.fulfill(status=206, headers=headers, body=MEDIA[start:end + 1])
            else:
                route.fulfill(status=200, headers=headers, body=MEDIA)
        else:
            unexpected.append(path)
            route.fulfill(status=404, json={'detail': 'Mock route not configured.'})

    # Intercept every API call, including anything accidentally added by the UI.
    context.route('**/api/**', route_api)
    page.goto(BASE + '/studio/new', wait_until='networkidle')
    expect(page.get_by_label('Review profile', exact=True)).to_have_value('anthropic-frames')
    assert not mutations, 'Choosing the preferred Anthropic profile must not start work'

    page.goto(BASE + '/studio/reviews/' + REVIEW_ID, wait_until='networkidle')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(page.get_by_role('status').filter(has_text='AI suggestion(s) were omitted')).to_be_visible()
    expect(page.get_by_role('heading', name='owned-multimodal-sample.mp4')).to_be_visible()
    expect(page.locator('.review-caution').filter(has_text='48 of 175')).to_contain_text('retained 1 of 2')
    expect(page.locator('.review-caution').filter(has_text='48 of 175')).to_contain_text('not human verification')
    expect(page.locator('.issue-card')).to_have_count(2)
    page.wait_for_function('document.querySelector("video")?.readyState >= 2')
    story = page.locator('.issue-card').filter(has_text=ISSUES[0]['description'])
    audio = page.locator('.issue-card').filter(has_text=ISSUES[1]['description'])

    page.get_by_role('tab', name='Findings', exact=False).click()
    story.locator('.issue-select').click()
    seeked(page, 2)
    expect(story.locator('.text-evidence')).to_contain_text('Automatic transcript')
    expect(story.locator('.text-evidence')).to_contain_text(STORY_TEXT)
    expect(story.locator('img')).to_have_count(0)
    story.get_by_role('button', name='Seek evidence 1 at 00:01', exact=True).click()
    seeked(page, 1)

    audio.locator('.issue-select').click()
    seeked(page, 4)
    expect(audio.locator('.text-evidence')).to_contain_text('Audio signal observation')
    expect(audio.locator('.text-evidence')).to_contain_text(AUDIO_TEXT)
    expect(audio.locator('img')).to_have_count(0)
    audio.get_by_role('button', name='Seek evidence 1 at 00:03', exact=True).click()
    seeked(page, 3)

    transcript = page.locator('.transcript-details')
    page.get_by_role('tab', name='Transcript', exact=True).click()
    expect(transcript).to_be_visible()
    expect(transcript).to_contain_text('Speech recognition can make mistakes.')
    expect(transcript).to_contain_text('not a verified script')
    transcript.get_by_role('button').filter(has_text=SECOND_TEXT).click()
    seeked(page, 5)
    transcript.get_by_role('button').filter(has_text=STORY_TEXT).click()
    seeked(page, 1)

    coverage = page.locator('.coverage-details')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(coverage).to_be_visible()
    for category, status in [('Audio', 'Partial'), ('Story', 'Partial'), ('Lip Sync', 'Unsupported')]:
        row = coverage.locator('.coverage-row').filter(has=page.get_by_text(category, exact=True))
        expect(row).to_contain_text(status)
    assert not [path for path in requests if path.startswith('/api/evidence/')], 'Text evidence must never request image endpoints'
    page.screenshot(path=str(OUTPUT / 'multimodal-desktop.png'), full_page=True, animations='disabled')

    # Both working surfaces are above the fold at a laptop viewport.
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.get_by_role('tab', name='Findings', exact=False).click()
    page.evaluate('window.scrollTo(0,0)')
    bounds = page.locator('.review-layout').bounding_box()
    assert bounds['y'] < 390 and bounds['y'] + bounds['height'] < 900, bounds
    page.screenshot(path=str(OUTPUT / 'workspace-desktop.png'), animations='disabled')
    page.get_by_role('tab', name='Findings', exact=False).focus()
    page.keyboard.press('ArrowRight')
    expect(page.get_by_role('tab', name='Transcript')).to_be_focused()
    expect(page.get_by_role('tab', name='Transcript')).to_have_attribute('aria-selected', 'true')
    page.keyboard.press('End')
    expect(page.get_by_role('tab', name='Coverage')).to_be_focused()
    page.get_by_label('Review spending limit and AI connection', exact=True).click()
    expect(page.get_by_label('Allowance breakdown')).to_be_visible()
    page.get_by_label('Refresh review spending limit').click()
    page.keyboard.press('Escape')
    expect(page.get_by_label('Allowance breakdown')).not_to_be_visible()
    expect(page.get_by_label('Review spending limit and AI connection', exact=True)).to_be_focused()
    page.get_by_role('button', name='Dark theme', exact=True).click()
    page.screenshot(path=str(OUTPUT / 'workspace-dark.png'), animations='disabled')
    page.get_by_role('button', name='Light theme', exact=True).click()
    page.locator('.review-panel-body').evaluate('(el)=>el.scrollTop=el.scrollHeight')
    page.get_by_role('tab', name='Transcript').click()
    assert page.locator('.review-panel-body').evaluate('(el)=>el.scrollTop') == 0
    page.locator('.marker').first.click()
    expect(page.get_by_role('tab', name='Findings', exact=False)).to_have_attribute('aria-selected','true')
    seeked(page, 2)
    page.get_by_role('tab', name='Coverage').click()
    page.set_viewport_size({'width':1366,'height':768})
    page.evaluate('window.scrollTo(0,0)')
    small_bounds=page.locator('.review-layout').bounding_box()
    assert small_bounds['y']+small_bounds['height'] < 768, small_bounds
    page.set_viewport_size({'width': 320, 'height': 844})
    expect(page.get_by_role('button', name='Open navigation')).to_be_visible()
    expect(page.locator('aside.sidebar')).to_have_attribute('inert', '')
    page.wait_for_function('document.querySelector("aside.sidebar").getBoundingClientRect().right <= 0')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile layout overflows'
    page.get_by_role('tab', name='Findings', exact=False).click()
    audio.locator('.issue-select').click()
    expect(audio.locator('.text-evidence')).to_contain_text(AUDIO_TEXT)
    page.get_by_role('tab', name='Transcript', exact=True).click()
    transcript.get_by_role('button').filter(has_text=SECOND_TEXT).click()
    seeked(page, 5)
    page.screenshot(path=str(OUTPUT / 'multimodal-mobile.png'), full_page=True, animations='disabled')

    REVIEW['usage']['verification'].update(status='unavailable',error_code='provider_credits_exhausted')
    page.reload(wait_until='networkidle')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(page.locator('.review-caution').filter(has_text='48 of 175')).to_contain_text('no usable credit')
    REVIEW['usage']['verification'].update(status='not_needed',error_code=None)
    page.reload(wait_until='networkidle')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(page.locator('.review-caution').filter(has_text='48 of 175')).to_contain_text('does not establish')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    REVIEW['issues'] = []
    ISSUES.clear()
    page.set_viewport_size({'width': 1440, 'height': 900})
    page.reload(wait_until='networkidle')
    expect(page.get_by_text('No findings retained', exact=True)).to_be_visible()
    page.screenshot(path=str(OUTPUT / 'workspace-empty.png'), animations='disabled')
    page.get_by_role('button', name='Explore coverage').click()
    expect(page.get_by_role('tab', name='Coverage')).to_have_attribute('aria-selected','true')
    expect(page.get_by_role('tab', name='Coverage')).to_be_focused()
    assert not mutations, mutations
    assert not unexpected, unexpected
    assert not errors, errors
    assert not [path for path in requests if path.startswith('/api/evidence/')]
    context.close()
    browser.close()

print('PASS mocked Anthropic default/no automatic calls, text evidence/seek, transcript disclaimer/seek, honest coverage, no image requests for speech/audio, 320px layout')
