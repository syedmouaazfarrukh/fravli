"""Local-browser allowance UX contracts; provider/errors mocked, never calls AI."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE='http://localhost:18730'
VIDEO=str(Path('apps/studio/public/demo.mp4').resolve())
OUT=Path('/tmp/fravli-allowance-qa');OUT.mkdir(exist_ok=True)
PROFILE={'id':'openrouter-frames','name':'OpenRouter · sampled frames','description':'Cloud frame review',
         'available':True,'mode':'live','minimum_allowance_usd':'0.12'}
FIXTURE={'id':'fixture','name':'Demo fixture','description':'Free fixture','available':True,'mode':'fixture'}
def budget(status='available',remaining='2'):
    return {'status':status,'remaining_usd':remaining,'limit_usd':'2','allocated_usd':'0',
            'held_usd':'0','per_review_limit_usd':'.20','expires_at':None}

def setup(browser,value):
    context=browser.new_context(viewport={'width':1440,'height':1000})
    page=context.new_page()
    page.route('**/api/profiles',lambda r:r.fulfill(json={'profiles':[FIXTURE,PROFILE],'limits':{'max_duration_seconds':240}}))
    page.route('**/api/demo-budget',lambda r:r.fulfill(json=value))
    page.goto(BASE+'/studio/new',wait_until='networkidle')
    page.get_by_label('Review spending limit and AI connection', exact=True).click()
    expect(page.get_by_label('Refresh review spending limit')).to_be_enabled()
    page.keyboard.press('Escape')
    page.get_by_label('Review profile',exact=True).select_option('openrouter-frames')
    page.get_by_label('Choose video file').set_input_files(VIDEO)
    return context,page

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    for state,remaining in [('available','2'),('exhausted','0'),('expired','1'),('unavailable','0'),('available','.11')]:
        context,page=setup(browser,budget(state,remaining))
        start=page.get_by_role('button',name='Start review',exact=True)
        if state=='available' and remaining=='2': expect(start).to_be_enabled()
        else: expect(start).to_be_disabled()
        page.screenshot(path=str(OUT/f'{state}-{remaining}.png'),full_page=True)
        page.get_by_label('Review profile',exact=True).select_option('fixture')
        expect(page.get_by_role('button',name='Start fixture review')).to_be_enabled()
        page.set_viewport_size({'width':320,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        context.close()
    # Cancellation during the new allowance preflight must prevent any upload.
    context,page=setup(browser,budget())
    pending=[];uploads=[]
    page.unroute('**/api/demo-budget')
    def delay_once(route):
        if not pending: pending.append(route)
        else: route.fulfill(json=budget())
    page.route('**/api/demo-budget',delay_once)
    page.route('**/api/assets',lambda r:(uploads.append(r.request.url),r.fulfill(json={'id':'fake-asset'})))
    page.get_by_role('button',name='Start review',exact=True).click()
    expect(page.get_by_role('button',name='Cancel upload')).to_be_visible()
    page.get_by_role('button',name='Cancel upload').click()
    assert pending
    for route in pending: route.fulfill(json=budget())
    expect(page.get_by_role('button',name='Start review',exact=True)).to_be_visible()
    assert not uploads
    context.close()
    # The allowance is checked again immediately before upload.
    context,page=setup(browser,budget())
    uploads=[]
    page.unroute('**/api/demo-budget')
    page.route('**/api/demo-budget',lambda r:r.fulfill(json=budget('exhausted','0')))
    page.route('**/api/assets',lambda r:(uploads.append(r.request.url),r.fulfill(json={'id':'fake-asset'})))
    page.get_by_role('button',name='Start review',exact=True).click()
    expect(page.locator('main').get_by_role('alert')).to_contain_text('Not enough demo allowance')
    assert not uploads
    context.close()
    # Structured API errors render their user message rather than [object Object].
    context,page=setup(browser,budget())
    page.route('**/api/assets',lambda r:r.fulfill(json={'id':'fake-asset'}))
    message='The AI provider has no usable credit. Contact the demo owner.'
    page.route('**/api/reviews',lambda r:r.fulfill(status=402,json={'detail':{'code':'provider_credits_exhausted','message':message,'retryable':False}}))
    page.get_by_role('button',name='Start review',exact=True).click()
    expect(page.locator('main').get_by_role('alert')).to_contain_text(message)
    assert '[object Object]' not in page.locator('main').inner_text()
    page.screenshot(path=str(OUT/'provider-credits-error.png'),full_page=True)
    context.close();browser.close()
print(f'PASS allowance states, mobile layout, fixture access, cancel/preflight, structured errors; screenshots={OUT}')
