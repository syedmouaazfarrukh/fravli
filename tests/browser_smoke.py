"""Headless real-browser fixture workflow. Requires Playwright Chromium and a running local stack."""
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

base = os.environ.get('FRAVLI_BASE_URL', 'http://localhost:18730').rstrip('/')
video = Path(os.environ.get('FRAVLI_TEST_VIDEO', 'apps/studio/public/demo.mp4')).resolve()
out = Path(os.environ.get('FRAVLI_BROWSER_OUTPUT', '/tmp/fravli-studio-qa'))
out.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    response = page.goto(base + '/studio/new', wait_until='networkidle')
    assert response.status == 200
    page.get_by_label('Review profile',exact=True).select_option('fixture')
    page.get_by_label('Choose video file').set_input_files(str(video))
    page.get_by_role('button', name='Start fixture review').click()
    page.wait_for_url('**/studio/reviews/*', timeout=30000)
    page.get_by_role('button', name=re.compile('Jump to')).wait_for(timeout=90000)
    page.wait_for_load_state('networkidle')
    review_id = page.url.rstrip('/').split('/')[-1]
    review = page.request.get(base + '/api/reviews/' + review_id).json()
    assert review['status'] == 'partial', review
    assert review['mode'] == 'fixture'
    assert review['usage']['provider_calls'] == 0
    assert page.get_by_text('These are demonstration notes, not AI findings about your video.').is_visible()
    page.wait_for_function('document.querySelector("video")?.readyState >= 1')
    assert abs(page.locator('video').evaluate('(video)=>video.duration') * 1000 - review['duration_ms']) < 250
    page.get_by_role('button', name=re.compile('Jump to')).click()
    expected = review['issues'][0]['start_ms'] / 1000
    page.wait_for_function('(expected)=>Math.abs(document.querySelector("video").currentTime-expected)<0.2', arg=expected)
    page.wait_for_function('!document.querySelector("video").seeking && document.querySelector("video").readyState >= 3')
    assert page.locator('video').evaluate('(video)=>video.paused'), 'Finding selection must not force autoplay'
    # Explicit playback is a separate user-like action after the no-autoplay assertion.
    page.locator('video').evaluate('(video)=>video.play()')
    page.wait_for_function('(expected)=>document.querySelector("video").currentTime > expected + 0.25', arg=expected)
    page.locator('video').evaluate('(video)=>video.pause()')
    assert page.locator('.evidence-images img').first.evaluate('(image)=>image.complete && image.naturalWidth > 0')
    page.screenshot(path=str(out / 'review-light-desktop.png'), full_page=True, animations='disabled')
    page.get_by_role('button', name='Dark theme', exact=True).click()
    assert page.locator('html').get_attribute('data-theme') == 'dark'
    page.screenshot(path=str(out / 'review-dark-desktop.png'), full_page=True, animations='disabled')
    page.reload(wait_until='networkidle')
    page.get_by_role('button', name=re.compile('Jump to')).wait_for()
    assert page.locator('html').get_attribute('data-theme') == 'dark'
    assert page.url.endswith(review_id)
    page.get_by_role('button', name=re.compile('Jump to')).click()
    page.wait_for_function('!document.querySelector("video").seeking && document.querySelector("video").readyState >= 3')
    page.locator('video').evaluate('(video)=>video.play()')
    page.wait_for_function('(expected)=>document.querySelector("video").currentTime > expected + 0.25', arg=expected)
    page.locator('video').evaluate('(video)=>video.pause()')
    page.get_by_role('button', name='Light theme', exact=True).click()
    page.get_by_role('button', name='Collapse sidebar').click()
    page.get_by_role('button', name='Expand sidebar').wait_for()
    page.screenshot(path=str(out / 'review-collapsed.png'), full_page=True, animations='disabled')
    page.get_by_role('button', name='Expand sidebar').click()
    for width in (390, 320, 768):
        page.set_viewport_size({'width': width, 'height': 844})
        if width <= 760:
            page.wait_for_function('document.querySelector("aside.sidebar").getBoundingClientRect().right <= 1')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}px'
        page.screenshot(path=str(out / f'review-{width}.png'), full_page=True, animations='disabled')
    page.set_viewport_size({'width': 1440, 'height': 1000})
    page.get_by_role('button', name='Delete uploaded video').click()
    dialog = page.get_by_role('dialog')
    assert dialog.is_visible()
    page.get_by_role('button', name='Keep video').click()
    assert not page.get_by_role('dialog').count()
    csrf = page.request.get(base + '/api/session').json()['csrf_token']
    deleted = page.request.delete(base + '/api/assets/' + review['asset_id'], headers={'Origin': base, 'X-CSRF-Token': csrf})
    assert deleted.status == 200
    assert not errors, errors
    print(f'PASS fixture upload, actual media/evidence, seek without autoplay, explicit playback, reload, theme persistence, sidebar, 320/390/768 layouts, delete dialog; screenshots={out}')
    context.close()
    browser.close()
