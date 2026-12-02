"""Fixture-only browser regressions using controlled response interception; never model accuracy evidence."""
import asyncio,json,re,os
from pathlib import Path
from playwright.async_api import async_playwright,expect
BASE=os.environ.get('FRAVLI_BASE_URL','http://localhost:18730').rstrip('/')
OUT=Path(os.environ.get('FRAVLI_BROWSER_OUTPUT','/tmp/fravli-targeted-ui'));OUT.mkdir(parents=True,exist_ok=True)
ROOT=Path(__file__).resolve().parents[1]
async def main():
 async with async_playwright() as pw:
  browser=await pw.chromium.launch(headless=True)
  ctx=await browser.new_context(viewport={'width':1440,'height':1000})
  page=await ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  await page.goto(BASE+'/studio/new',wait_until='networkidle')
  await expect(page.get_by_role('button',name='Choose a video',exact=True)).to_be_enabled()
  await page.get_by_role('button',name='Collapse sidebar',exact=True).click()
  for name in ['New review','Library','Settings']:
   await expect(page.locator('aside.sidebar').get_by_role('link',name=name,exact=True)).to_have_count(1)
  print('PASS collapsed navigation accessible names',flush=True)
  await page.set_viewport_size({'width':390,'height':844})
  await expect(page.locator('aside.sidebar')).to_have_attribute('inert','')
  await page.get_by_role('button',name='Open navigation').click()
  await expect(page.locator('.main-shell')).to_have_attribute('inert','')
  assert await page.evaluate("document.querySelector('aside.sidebar').contains(document.activeElement)")
  for _ in range(18):
   await page.keyboard.press('Tab')
   assert await page.evaluate("document.querySelector('aside.sidebar').contains(document.activeElement)")
  await page.keyboard.press('Shift+Tab')
  assert await page.evaluate("document.querySelector('aside.sidebar').contains(document.activeElement)")
  await page.keyboard.press('Escape')
  await expect(page.get_by_role('button',name='Open navigation')).to_be_focused()
  await expect(page.locator('aside.sidebar')).to_have_attribute('inert','')
  print('PASS mobile closed inert, open focus loop, Escape and focus return',flush=True)
  await page.set_viewport_size({'width':1440,'height':1000})
  await page.get_by_label('Review profile',exact=True).select_option('fixture')
  await page.get_by_label('Choose video file').set_input_files(str(ROOT/'apps/studio/public/demo.mp4'))
  await page.get_by_role('button',name='Start fixture review',exact=True).click()
  await page.wait_for_url('**/studio/reviews/*',timeout=30000)
  rid=page.url.split('/')[-1]
  for _ in range(60):
   r=await ctx.request.get(BASE+'/api/reviews/'+rid);review=await r.json()
   if review['status'] in ['partial','completed','failed']:break
   await asyncio.sleep(.5)
  assert review['status'] in ['partial','completed'],review
  # Use two actual prepared evidence moments in a clearly synthetic UI test response.
  manifest=review['evidence'];assert len(manifest)>=2
  async def pair(route):
   response=await route.fetch();data=await response.json()
   assert data['issues'];data['issues'][0]['evidence_ids']=[manifest[0]['id'],manifest[-1]['id']]
   await route.fulfill(response=response,json=data)
  await page.route('**/api/reviews/*/issues',pair)
  await page.reload(wait_until='networkidle')
  await expect(page.get_by_role('button',name=re.compile('Seek evidence 1'))).to_be_visible(timeout=15000)
  for index,item in enumerate([manifest[0],manifest[-1]],1):
   button=page.get_by_role('button',name=re.compile(f'Seek evidence {index} at'))
   await button.click()
   await expect(page.locator('video')).to_have_js_property('currentTime',item['timestamp_ms']/1000)
  print('PASS paired real-manifest evidence timestamps and independent seek (injected fixture issue)',flush=True)
  await page.screenshot(path=str(OUT/'evidence.png'),full_page=True)
  async def reject_delete(route):await route.fulfill(status=503,json={'detail':'Controlled deletion failure for UI regression'})
  await page.route('**/api/assets/*',reject_delete)
  await page.get_by_role('button',name='Delete uploaded video').click()
  await page.get_by_role('dialog').get_by_role('button',name='Delete video',exact=True).click()
  await expect(page.get_by_role('dialog')).to_have_count(0)
  await expect(page.locator('.error-banner[role=alert]')).to_contain_text('Controlled deletion failure')
  print('PASS deletion error visible after modal closes',flush=True)
  await page.unroute('**/api/assets/*',reject_delete)
  session=await (await ctx.request.get(BASE+'/api/session')).json();csrf=session['csrf_token']
  deleted=await ctx.request.delete(BASE+'/api/assets/'+review['asset_id'],headers={'Origin':BASE,'X-CSRF-Token':csrf})
  assert deleted.status==200,deleted.status
  await page.unroute('**/api/reviews/*/issues',pair)
  await page.goto(BASE+'/studio/new',wait_until='networkidle')
  entered=asyncio.Event();release=asyncio.Event();race={};calls=[]
  page.on('request',lambda r:calls.append((r.method,r.url)))
  async def hold_review(route):
   if route.request.method!='POST':await route.continue_();return
   response=await route.fetch();race.update(await response.json());entered.set()
   await release.wait();await route.fulfill(response=response)
  await page.route('**/api/reviews',hold_review)
  await page.get_by_label('Review profile',exact=True).select_option('fixture')
  await page.get_by_label('Choose video file').set_input_files(str(ROOT/'apps/studio/public/demo.mp4'))
  await page.get_by_role('button',name='Start fixture review',exact=True).click()
  await asyncio.wait_for(entered.wait(),20)
  await expect(page.get_by_text('Starting your review',exact=True)).to_be_visible()
  await page.get_by_role('button',name='Cancel upload',exact=True).click();release.set()
  await expect(page.get_by_role('button',name='Choose a video',exact=True)).to_be_visible(timeout=20000)
  assert page.url.endswith('/studio/new')
  assert ('POST',BASE+'/api/reviews/'+race['id']+'/cancel') in calls,calls
  race_review=await ctx.request.get(BASE+'/api/reviews/'+race['id'])
  assert race_review.status==404,race_review.status
  assert any(method=='DELETE' and '/api/assets/' in url for method,url in calls)
  print('PASS cancel during review POST response: cancel+delete dispatched, no navigation, revoked review404',flush=True)
  assert not errors,errors
  await browser.close()
asyncio.run(main())
