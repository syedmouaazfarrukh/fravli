"""Scorecards, source attribution and navigation with fully intercepted API calls.

Uses only the repository-owned video. No real uploads, jobs or provider calls.
Run against the built local studio with /tmp/fravli-browser-venv/bin/python.
"""
import copy
import os
import re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get('FRAVLI_BASE_URL', 'http://localhost:18730').rstrip('/')
OUTPUT = Path(os.environ.get('FRAVLI_BROWSER_OUTPUT', '/tmp/fravli-scorecard-qa'))
OUTPUT.mkdir(parents=True, exist_ok=True)
MEDIA = (ROOT / 'apps/studio/public/demo.mp4').read_bytes()
REVIEW_ID = '22222222-2222-4222-8222-222222222222'
ASSET_ID = '33333333-3333-4333-8333-333333333333'
REVIEW = dict(id=REVIEW_ID, asset_id=ASSET_ID, filename='owned-scorecards.mp4',
              status='partial', stage='review', profile_id='openrouter-frames', mode='live',
              duration_ms=6000, created_at='2026-12-02T10:00:00Z', media_ready=True,
              evidence=[dict(id='speech-1', timestamp_ms=2000, kind='transcript', text='A test line.')],
              coverage=[dict(category='story', status='partial', reason='Automatic transcript only.')])
ASSESSMENTS = [
    dict(category='character_consistency', status='assessed', score=4,
         rationale='Minor wardrobe variation in the inspected shots.', evidence_ids=[],
         checks=['Compared sampled shots.'], limitations=['Not a continuous inspection.']),
    dict(category='continuity', status='not_assessed', score=None,
         rationale='Insufficient comparable views.', evidence_ids=[], checks=[], limitations=[]),
    dict(category='visual_defect', status='assessed', score=5,
         rationale='No material defects in the inspected frames.', evidence_ids=[], checks=[], limitations=[]),
    dict(category='lip_sync', status='not_applicable', score=None,
         rationale='No visible speaker in the assessed sequence.', evidence_ids=[], checks=[], limitations=[]),
    dict(category='audio', status='not_assessed', score=None,
         rationale='No audio assessment was run.', evidence_ids=[], checks=[], limitations=[]),
    dict(category='story', status='assessed', score=3,
         rationale='The transition leaves the central action unexplained.', evidence_ids=['speech-1'],
         checks=['Reviewed dialogue chronology.'], limitations=['Automatic speech recognition can be wrong.']),
]
ISSUES = [dict(id='story-note', start_ms=3000, end_ms=4000, category='story', severity='minor',
               description='The action needs a clearer transition.', evidence_ids=['speech-1'])]

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 1366, 'height': 768}, service_workers='block')
    page = context.new_page()
    state = {'review': copy.deepcopy(REVIEW), 'issues': []}
    errors, unexpected, mutations = [], [], []
    page.on('pageerror', lambda error: errors.append(str(error)))

    def route_api(route):
        request = route.request
        path = urlparse(request.url).path
        if request.method != 'GET':
            mutations.append((request.method, path))
            route.fulfill(status=405, json={'detail': 'No mutations allowed.'})
        elif path == '/api/session':
            route.fulfill(json={'csrf_token': 'mocked-csrf'})
        elif path == '/api/profiles':
            route.fulfill(json={'profiles': [dict(id=profile, name=profile, description='Mocked available profile.', available=True, mode='live') for profile in ['anthropic-frames', 'openrouter-frames', 'openrouter-episode']], 'limits': {'max_duration_seconds': 240}})
        elif path == '/api/demo-budget':
            route.fulfill(json={'status': 'available', 'remaining_usd': '.56', 'limit_usd': '2',
                                'allocated_usd': '.96', 'held_usd': '.48', 'per_review_limit_usd': '.24'})
        elif path == f'/api/reviews/{REVIEW_ID}':
            route.fulfill(json=state['review'])
        elif path == f'/api/reviews/{REVIEW_ID}/issues':
            route.fulfill(json={'issues': state['issues']})
        elif path == f'/api/assets/{ASSET_ID}/media':
            headers = {'Accept-Ranges': 'bytes', 'Content-Type': 'video/mp4'}
            match = re.fullmatch(r'bytes=(\d+)-(\d*)', request.headers.get('range', ''))
            if match:
                start = int(match.group(1))
                end = min(int(match.group(2)) if match.group(2) else len(MEDIA)-1, len(MEDIA)-1)
                headers['Content-Range'] = f'bytes {start}-{end}/{len(MEDIA)}'
                route.fulfill(status=206, headers=headers, body=MEDIA[start:end+1])
            else:
                route.fulfill(status=200, headers=headers, body=MEDIA)
        else:
            unexpected.append(path)
            route.fulfill(status=404, json={'detail': 'Unconfigured mock route.'})

    context.route('**/api/**', route_api)

    def load():
        page.goto(BASE + '/studio/reviews/' + REVIEW_ID, wait_until='networkidle')
        expect(page.get_by_role('heading', name=REVIEW['filename'])).to_be_visible()
        expect(page.locator('.assessment-card')).to_have_count(6)

    page.goto(BASE + '/studio/new', wait_until='networkidle')
    expect(page.get_by_label('Review profile', exact=True)).to_have_value('openrouter-episode')
    assert not mutations, 'Selecting an available episode profile must not start a review'
    load()
    expect(page.locator('.assessment-card').filter(has_text='Not assessed')).to_have_count(6)
    card = page.get_by_role('button', name='Character consistency: Not assessed. View details', exact=True)
    card.click()
    dialog = page.get_by_role('dialog', name='Character consistency', exact=True)
    expect(dialog).to_contain_text('A score cannot be inferred')
    expect(dialog).to_contain_text('not an official Foxelli score')
    expect(dialog.locator('dd')).to_have_text(['40%', '25%', '15%', '10%', '10%'])
    page.keyboard.press('Escape')
    expect(dialog).to_have_count(0)
    expect(card).to_be_focused()

    state['review']['assessments'] = copy.deepcopy(ASSESSMENTS)
    state['review']['rating_rubric_version'] = 'fravli-category-v1'
    state['issues'] = ISSUES
    load()
    expect(page.get_by_role('button', name='Character consistency: 4 of 5, provisional. View details', exact=True)).to_be_visible()
    expect(page.get_by_role('button', name='Visual defects: 5 of 5, provisional. View details', exact=True)).to_be_visible()
    page.get_by_role('button', name='Lip sync: Not applicable. View details', exact=True).click()
    expect(page.get_by_role('dialog')).to_contain_text('Foxelli includes lip sync within visual defects')
    page.get_by_role('button', name='Close assessment details').click()
    story = page.get_by_role('button', name='Story: 3 of 5, provisional. View details', exact=True)
    story.click()
    dialog = page.get_by_role('dialog', name='Story', exact=True)
    expect(dialog).to_contain_text('The transition leaves the central action unexplained.')
    expect(dialog).to_contain_text('Automatic speech recognition can be wrong.')
    expect(dialog).to_contain_text('fravli-category-v1')
    expect(dialog).to_contain_text('Foxelli · additional')
    page.screenshot(path=str(OUTPUT / 'score-dialog.png'), animations='disabled')
    page.wait_for_function('document.querySelector("video")?.readyState >= 2')
    dialog.get_by_role('button', name='Inspect 00:02 · Transcript', exact=True).click()
    page.wait_for_function('Math.abs(document.querySelector("video").currentTime-2)<.15')
    assert page.locator('video').evaluate('(v)=>v.paused')
    expect(page.get_by_role('dialog')).to_have_count(0)
    story.click()
    page.get_by_role('dialog').get_by_role('button', name='00:03 The action needs a clearer transition.', exact=True).click()
    expect(page.get_by_role('tab', name='Findings', exact=False)).to_have_attribute('aria-selected', 'true')
    expect(page.locator('#issue-story-note')).to_have_class(re.compile('selected'))
    page.wait_for_function('Math.abs(document.querySelector("video").currentTime-3)<.15')
    page.screenshot(path=str(OUTPUT / 'score-desktop.png'), full_page=True, animations='disabled')
    assert page.locator('.review-layout').bounding_box()['y'] < 390
    assert page.locator('.findings-panel').bounding_box()['y'] + page.locator('.findings-panel').bounding_box()['height'] < 768
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.get_by_role('button', name='Dark theme', exact=True).click()
    story.click()
    page.screenshot(path=str(OUTPUT / 'score-dark.png'), animations='disabled')
    page.keyboard.press('Escape')
    page.set_viewport_size({'width': 320, 'height': 740})
    page.wait_for_function('document.querySelector(".sidebar").getBoundingClientRect().right <= 1')
    page.screenshot(path=str(OUTPUT / 'score-mobile.png'), full_page=True, animations='disabled')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    story.click()
    assert page.get_by_role('dialog', name='Story', exact=True).bounding_box()['width'] <= 320
    assert page.get_by_role('dialog', name='Story', exact=True).evaluate('(d)=>d.scrollWidth<=d.clientWidth')
    page.screenshot(path=str(OUTPUT / 'score-mobile-dialog.png'), animations='disabled')
    page.keyboard.press('Escape')

    # Invalid or contradictory data must never become a valid numeric score.
    state['review']['assessments'][0]['score'] = 7
    state['review']['assessments'][1]['score'] = 5
    load()
    expect(page.get_by_role('button', name='Character consistency: Not assessed. View details', exact=True)).to_be_visible()
    expect(page.get_by_role('button', name='Continuity: Not assessed. View details', exact=True)).to_be_visible()
    # Episode image totals include context, detail and dense views, so the
    # regular frame pool is not a denominator for the total supplied images.
    state['review']['profile_id'] = 'openrouter-episode'
    state['review']['usage'] = dict(sampled_frames=48, available_frames=30,
                                   temporal_frames=12, detail_frames=8, episode_review=True)
    load()
    expect(page.locator('.review-summary')).to_contain_text('48 images supplied')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    coverage_panel = page.get_by_role('tabpanel', name='Coverage', exact=True)
    expect(coverage_panel).to_contain_text('48 images supplied: 28 context, 8 detail and 12 dense-window images.')
    expect(coverage_panel).to_contain_text('30 regular frames were available for context selection.')
    expect(coverage_panel).to_contain_text('not continuous video coverage')
    expect(coverage_panel).not_to_contain_text('48 of 30')
    del state['review']['usage']['temporal_frames']
    del state['review']['usage']['detail_frames']
    load()
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(coverage_panel).to_contain_text('48 images supplied. 30 regular frames')
    expect(coverage_panel).not_to_contain_text('undefined')
    state['review']['profile_id'] = 'openrouter-frames'
    state['review']['usage'] = dict(sampled_frames=24, available_frames=30)
    load()
    expect(page.locator('.review-summary')).to_contain_text('24 frames reviewed')
    page.get_by_role('tab', name='Coverage', exact=True).click()
    expect(coverage_panel).to_contain_text('Visual scan: 24 of 30 extracted frames.')
    state['review']['mode'] = 'fixture'
    load()
    expect(page.locator('.assessment-card').filter(has_text='Not assessed')).to_have_count(6)
    assert not errors, errors
    assert not unexpected, unexpected
    assert not mutations, mutations
    browser.close()
print('Scorecards passed: legacy/fixture safety, ratings, source/rubrics, modal/focus, evidence seek, desktop/mobile/dark. No model calls.')
