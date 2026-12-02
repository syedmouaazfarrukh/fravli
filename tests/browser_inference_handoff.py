"""Mocked browser contract for selecting AI and upgrading a fixture; no inference."""
from playwright.sync_api import sync_playwright, expect

BASE='http://localhost:18730'
FIXTURE_ID='11111111-1111-4111-8111-111111111111'
LIVE_ID='22222222-2222-4222-8222-222222222222'
ASSET='33333333-3333-4333-8333-333333333333'
FIXTURE={'id':'fixture','name':'Demo fixture','description':'Simulated findings only','available':True,'mode':'fixture'}
LIVE={'id':'openrouter-frames','name':'OpenRouter · sampled frames','description':'Selected frames are sent to the configured cloud model.','available':True,'mode':'live','minimum_allowance_usd':'0.12'}
ISSUE={'id':'simulated-note','start_ms':0,'end_ms':1000,'category':'visual_defect','severity':'minor',
       'description':'[SIMULATED] Old fixture finding must never appear in the AI review.','evidence_ids':[]}

def budget(status='available'):
    return {'status':status,'remaining_usd':'2' if status=='available' else '0','limit_usd':'2',
            'allocated_usd':'0','held_usd':'0','per_review_limit_usd':'.20','expires_at':None}

def review(rid):
    fixture=rid==FIXTURE_ID
    return {'id':rid,'asset_id':ASSET,'filename':'owned-sample.mp4','status':'partial','stage':'review',
            'profile_id':'fixture' if fixture else 'openrouter-frames','mode':'fixture' if fixture else 'live',
            'duration_ms':6000,'created_at':'2026-12-02T10:00:00Z','coverage':[], 'media_ready':False}

with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000})
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    state={'profiles':[FIXTURE,LIVE],'budget':budget(),'delay':False,'reject':False}
    posts=[];pending=[];uploads=[]
    def route_api(route):
        path=route.request.url.split('/api',1)[1]
        if path=='/session': route.fulfill(json={'csrf_token':'test-csrf'});return
        if path=='/profiles':route.fulfill(json={'profiles':state['profiles'],'limits':{'max_duration_seconds':240}});return
        if path=='/demo-budget':route.fulfill(json=state['budget']);return
        if path=='/assets': uploads.append(route.request.url);route.fulfill(status=201,json={'id':ASSET});return
        if path=='/reviews' and route.request.method=='POST':
            body=route.request.post_data_json;posts.append((body,route.request.headers.get('idempotency-key')))
            if body['profile_id']=='fixture':route.fulfill(status=202,json={'id':FIXTURE_ID});return
            if state['reject']:route.fulfill(status=503,json={'detail':'Controlled service failure; check Library before retrying.'});return
            route.fulfill(status=202,json={'id':LIVE_ID});return
        if path==f'/reviews/{FIXTURE_ID}/issues' and state['delay']:
            pending.append(route);return
        if path.endswith('/issues'):
            route.fulfill(json={'issues':[ISSUE] if FIXTURE_ID in path else []});return
        if path in {f'/reviews/{FIXTURE_ID}',f'/reviews/{LIVE_ID}'}:
            route.fulfill(json=review(path.split('/')[-1]));return
        route.fulfill(status=404,json={'detail':'Test route not configured'})
    page.route('**/api/**',route_api)
    page.goto(BASE+'/studio/new',wait_until='networkidle')
    expect(page.get_by_label('Review profile',exact=True)).to_have_value('openrouter-frames')
    assert not posts and not uploads, 'Selecting a default must not start work'
    # The sample CTA must explicitly select the free fixture despite the AI default.
    page.get_by_role('button',name='Try a sample',exact=True).click()
    page.wait_for_url('**/studio/reviews/'+FIXTURE_ID)
    expect(page.get_by_role('button',name='Run AI review',exact=True)).to_be_enabled()
    assert posts[0][0]['profile_id']=='fixture'
    assert len(uploads)==1
    # One click reuses the upload; explicit retry retains the same idempotency key.
    state['reject']=True
    for _ in range(2):
        page.get_by_role('button',name='Run AI review',exact=True).click()
        expect(page.locator('main').get_by_role('alert')).to_contain_text('Controlled service failure')
        expect(page.get_by_role('button',name='Run AI review',exact=True)).to_be_enabled()
    assert len(posts)==3 and posts[1]==posts[2]
    assert posts[1][0]=={'asset_id':ASSET,'profile_id':'openrouter-frames'}
    assert posts[1][1]==f'fixture-to-ai:{FIXTURE_ID}:openrouter-frames'
    assert len(uploads)==1
    # Let an old fixture issues request finish after navigation to the new AI review.
    state['reject']=False;state['delay']=True
    page.reload(wait_until='domcontentloaded')
    expect(page.get_by_role('button',name='Run AI review',exact=True)).to_be_enabled()
    page.wait_for_function("document.querySelector('.fixture-upgrade') !== null")
    assert pending
    page.get_by_role('button',name='Run AI review',exact=True).click()
    page.wait_for_url('**/studio/reviews/'+LIVE_ID)
    expect(page.get_by_role('heading',name='No findings retained')).to_be_visible()
    for request in pending:request.fulfill(json={'issues':[ISSUE]})
    # A same-origin roundtrip lets the old response callback settle before inspection.
    page.evaluate("async()=>{await fetch('/api/demo-budget'); await new Promise(requestAnimationFrame);}")
    expect(page.locator('.issue-card')).to_have_count(0)
    expect(page.locator('.fixture-banner')).to_have_count(0)
    expect(page.get_by_role('button',name='Run AI review',exact=True)).to_have_count(0)
    assert len(uploads)==1
    state['delay']=False
    # Expired allowance blocks conversion and still leaves the free fixture available.
    state['budget']=budget('expired')
    page.goto(BASE+'/studio/reviews/'+FIXTURE_ID,wait_until='networkidle')
    expect(page.get_by_role('button',name='Run AI review',exact=True)).to_be_disabled()
    before=len(posts)
    page.set_viewport_size({'width':320,'height':844})
    expect(page.get_by_role('button',name='Open navigation')).to_be_visible()
    expect(page.locator('aside.sidebar')).to_have_attribute('inert','')
    page.wait_for_function("document.querySelector('aside.sidebar').getBoundingClientRect().right <= 0")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path='/tmp/fravli-fixture-upgrade-mobile.png',full_page=True)
    assert len(posts)==before
    # A clone with no connected AI still defaults to fixture and offers no conversion.
    state['profiles']=[FIXTURE,{**LIVE,'available':False}]
    page.goto(BASE+'/studio/new',wait_until='networkidle')
    expect(page.get_by_label('Review profile',exact=True)).to_have_value('fixture')
    assert not errors,errors
    context.close();browser.close()
print('PASS AI default, no implicit call, fixture sample, existing-upload conversion, stable retry key, stale response fence, allowance block, mobile layout and offline fallback')
