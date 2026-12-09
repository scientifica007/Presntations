from pathlib import Path
from playwright.sync_api import sync_playwright
import json
root=Path(__file__).resolve().parent
html=root/'ICWP-001-v0.9.0.html'
m=json.loads((root/'mapping.json').read_text()); orig={int(k):v for k,v in m['original'].items()}
expected=[1]*37
for i,n in enumerate([1,2,5,2,5,5,4,4,7,6,8,5,6,8,9,9,2,4,5,5,5,5,5,6,6],1):expected[orig[i]-1]=n
states=[(s,c) for s,n in enumerate(expected,1) for c in range(1,n+1)]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce');page=ctx.new_page();errs=[];req=[]
  page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.set_content(html.read_text());assert page.locator('.shot.active').count()==1
  assert page.evaluate('config.length===shots.length'); assert page.evaluate('config.map(c=>c.notes.length)')==expected
  def check(s,c):
   assert page.locator('html').evaluate('(e)=>[+e.dataset.shot,+e.dataset.cue]')==[s,c]
   assert page.locator('.shot.active').count()==1
   assert page.locator('.shot.active').evaluate('(s,c)=>[...s.querySelectorAll("[data-cue]")].every(e=>e.classList.contains("shown")===((Number(e.dataset.cue)<c && (e.dataset.until===undefined || c-1<=Number(e.dataset.until)))))',c)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
   assert page.locator('.shot.active').evaluate('(s)=>{let r=s.getBoundingClientRect();return r.top>=-1&&r.bottom<=innerHeight+1}'),(w,h,s,c)
   if s in (orig[5],orig[6]):
    cam=page.locator('.shot.active .camera');assert cam.get_attribute('data-state')==str(c-1);assert cam.locator('img').evaluate('(e)=>e.complete&&e.naturalWidth>0')
   if s==orig[3]:assert page.locator('.shot.active .term').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=2,c>=3,c>=4]
  for i,(s,c) in enumerate(states):
   check(s,c)
   if w==1366 and s in m['chapters']+m['specialties']:page.screenshot(path=str(root/f'preview-{s}.png'))
   if i<len(states)-1:page.keyboard.press('Space')
  for i,(s,c) in enumerate(reversed(states)):
   check(s,c)
   if i<len(states)-1:page.keyboard.press('ArrowRight')
  assert page.evaluate("shots.filter(x=>x.dataset.shot==='specialty').every(x=>x.nextElementSibling.classList.contains('crosscase'))")
  assert not errs and not req,(errs,req)
  print(f'{w}x{h}: PASS | offline HTML content | {len(states)} states forward/back | no overflow | images loaded | JS errors=0 | external requests=0',flush=True);ctx.close()
 ctx=b.new_context(viewport={'width':1366,'height':768},offline=True,reduced_motion='reduce');page=ctx.new_page();errs=[];page.on('pageerror',lambda e:errs.append(str(e)));page.set_content(html.read_text())
 with page.expect_popup() as pop:page.keyboard.press('p')
 popup=pop.value;popup.locator('#pcount').wait_for();popup.screenshot(path=str(root/'presenter-preview.png'))
 assert popup.locator('#pcount').inner_text().startswith('1/')
 assert popup.frame_locator('#current').locator('.shot.active').get_attribute('data-shot')=='chapter'
 assert popup.frame_locator('#upnext').locator('.shot.active').get_attribute('data-original')=='1'
 page.keyboard.press('n');assert not page.locator('#notes').is_visible()
 popup.locator('#pnext').click();assert page.locator('html').get_attribute('data-shot')=='2';assert popup.frame_locator('#current').locator('.shot.active').get_attribute('data-original')=='1'
 page.keyboard.press('Space');assert popup.locator('#pcount').inner_text().startswith('3/')
 popup.locator('#jump').select_option(str(m['chapters'][-1]-1));assert page.locator('.shot.active').get_attribute('data-shot')=='chapter'
 page.evaluate(f'go({orig[5]-1},2)');assert popup.frame_locator('#current').locator('.camera').get_attribute('data-state')=='2';assert popup.frame_locator('#upnext').locator('.camera').get_attribute('data-state')=='3'
 popup.locator('#pblack').click();assert page.locator('body').evaluate('(e)=>e.classList.contains("blackout")');assert popup.frame_locator('#current').locator('body').evaluate('(e)=>e.classList.contains("blackout")');popup.locator('#pblack').click()
 popup.locator('#pclose').click();page.wait_for_timeout(100);assert not page.locator('body').evaluate('(e)=>e.classList.contains("presenter-mode")');assert not errs,errs
 print('Presenter: PASS | popup, current/next previews, camera state, two-way sync, chapter jump, blackout, closing restores controls, N keeps notes off audience');ctx.close();b.close()
