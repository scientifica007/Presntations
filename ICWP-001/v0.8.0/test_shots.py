from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
html=root/'ICWP-001-v0.8.0.html'
expected=[1,2,5,2,5,5,4,4,7,6,8,5,6,8,9,9,2,4,5,5,5,5,5,6,6]
states=[(s,c) for s,n in enumerate(expected,1) for c in range(1,n+1)]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce');page=ctx.new_page();errs=[];req=[]
  page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None)
  try:page.goto(html.as_uri());assert page.locator('.shot.active').count()==1;method='file://'
  except Exception:page.close();page=ctx.new_page();page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None);page.set_content(html.read_text());method='set_content'
  def state():return tuple(map(int,page.locator('html').evaluate('(e)=>[e.dataset.shot,e.dataset.cue]')))
  def check(s,c):
   assert state()==(s,c),(state(),s,c)
   assert page.locator('.shot.active').count()==1
   assert page.locator('.shot.active').evaluate('(s,c)=>[...s.querySelectorAll("[data-cue]")].every(e=>e.classList.contains("shown")===((Number(e.dataset.cue)<c && (e.dataset.until===undefined || c-1<=Number(e.dataset.until)))))',c)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
   assert page.locator('.shot.active').evaluate('(s)=>{let r=s.getBoundingClientRect();return r.top>=-1&&r.bottom<=innerHeight+1}'),(w,h,s,c)
   if s==3:
    assert page.locator(".shot.active h2").is_visible()
    assert page.locator(".shot.active .term").evaluate_all('els=>els.map(e=>e.classList.contains("shown"))')==[c>=2,c>=3,c>=4]
   if s in (5,6):
    cam=page.locator('.shot.active .camera');assert cam.get_attribute('data-state')==str(c-1)
    assert cam.locator('img').evaluate('(e)=>e.complete&&e.naturalWidth>0')
    assert cam.locator('.mark').evaluate('(e)=>getComputedStyle(e).opacity')==('1' if c==3 else '0')
    assert cam.locator('.extract-fr').evaluate('(e)=>getComputedStyle(e).opacity')==('1' if c>=4 else '0')
    assert cam.locator('.extract-ar').evaluate('(e)=>getComputedStyle(e).opacity')==('1' if c==5 else '0')
    if c==3:assert cam.evaluate('(e)=>{let a=e.getBoundingClientRect(),r=e.querySelector(".mark").getBoundingClientRect();return r.left>=a.left&&r.right<=a.right&&r.top>=a.top&&r.bottom<=a.bottom}'),(w,h,s,c,'mark')
   if s==9:
    assert page.locator('.level-map [data-cue]').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=2,c>=3,c>=4,c>=5,c>=6]
   if s==10:
    assert page.locator('.content-map [data-cue]').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=2,c>=3,c>=4,c>=5]
   if s==11:
    assert page.locator('.timeline .milestone').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=4,c>=5,c>=6,c>=7]
   if s==12:
    assert page.locator('.practice-goal').evaluate('(e)=>e.classList.contains("shown")')==(c>=2)
    assert page.locator('.practice-link').evaluate('(e)=>e.classList.contains("shown")')==(c>=3)
    assert page.locator('.practice-action').evaluate('(e)=>e.classList.contains("shown")')==(c>=4)
   if s==14:
    assert page.locator('.criteria .criterion').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=5,c>=6,c>=7]
    assert page.locator('.proof .link').evaluate('(e)=>e.classList.contains("shown")')==(c>=3)
   if s==15:
    assert page.locator('.compare-grid .route .link').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=4,c>=7]
    assert page.locator('.compare-grid .route .term').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=3,c>=5,c>=6,c>=8]
   if s==16:
    assert page.locator('.cycle-map .term').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=2,c>=4,c>=6,c>=8]
    assert page.locator('.cycle-map .link').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=3,c>=5,c>=7]
    assert page.locator('.cycle-return').evaluate('(e)=>e.classList.contains("shown")')==(c>=9)
   if s==24:
    assert page.locator('.domains').evaluate('(e)=>e.classList.contains("shown")')==(c==2)
    assert page.locator('.general-core .core-item').evaluate_all('es=>es.map(e=>e.classList.contains("shown"))')==[c>=3,c>=4,c>=5]
   if s in (19,21):
    assert page.locator('.shot.active .case-flow .link').evaluate('(e)=>e.classList.contains("shown")')==(c>=3)
  assert page.locator('.thesis span').all_text_contents()==['ليس المهم ما قدمناه فقط','بل ما اكتسبه المتكون']
  assert page.locator('.pair [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2]
  assert page.locator('.shot').last.locator('.chain [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2,3,4]
  for i,(s,c) in enumerate(states):
   check(s,c)
   if w==1366 and s in range(17,25) and c in (1,expected[s-1]):page.screenshot(path=str(root/f'preview-{s}-{c}.png'))
   if i<len(states)-1:page.keyboard.press('Space')
  for i,(s,c) in enumerate(reversed(states)):
   check(s,c)
   if i<len(states)-1:page.keyboard.press('ArrowRight')
  page.keyboard.press('End');assert state()==states[-1];page.keyboard.press('Home');assert state()==states[0]
  page.keyboard.press('n');assert page.locator('#notes').is_visible();page.keyboard.press('Escape');assert not page.locator('#notes').is_visible()
  page.keyboard.press('h');assert page.locator('body').evaluate('(e)=>e.classList.contains("quiet")');page.keyboard.press('h')
  page.keyboard.press('b');assert page.locator('body').evaluate('(e)=>e.classList.contains("blackout")');page.keyboard.press('b')
  page.keyboard.press('m');assert page.locator('body').evaluate('(e)=>e.classList.contains("no-motion")')
  assert not errs and not req,(errs,req)
  print(f'{w}x{h}: PASS | {method} | {len(states)} states forward/back | 2 real pages | markers inside frame | no overflow | JS errors=0 | external requests=0')
  ctx.close()
 # Normal motion: check a real transform and extraction animation, plus no auto advance.
 ctx=b.new_context(viewport={'width':1366,'height':768},offline=True,reduced_motion='no-preference');page=ctx.new_page();page.set_content(html.read_text());page.evaluate('go(4,0)');page.wait_for_timeout(350)
 initial=page.locator('.shot.active .paper-layer').evaluate('(e)=>getComputedStyle(e).transform');page.keyboard.press('Space');page.wait_for_timeout(350)
 middle=page.locator('.shot.active .paper-layer').evaluate('(e)=>getComputedStyle(e).transform');page.wait_for_timeout(600);final=page.locator('.shot.active .paper-layer').evaluate('(e)=>getComputedStyle(e).transform');assert len({initial,middle,final})==3
 page.keyboard.press('Space');page.wait_for_timeout(350);page.keyboard.press('Space');assert page.locator('.shot.active .extract-fr').evaluate('(e)=>e.getAnimations().some(a=>a.playState==="running")');page.wait_for_timeout(1000);assert page.locator('html').get_attribute('data-cue')=='4';page.keyboard.press('Space');assert page.locator('html').get_attribute('data-cue')=='5'
 print('Normal motion: PASS | actual camera transform interpolated | extraction animation runs | no automatic advance')
 page.evaluate('go(11,1)');page.wait_for_timeout(400)
 initial=page.locator('.practice-goal').evaluate('(e)=>e.getBoundingClientRect().y');page.keyboard.press('Space');page.wait_for_timeout(250)
 middle=page.locator('.practice-goal').evaluate('(e)=>e.getBoundingClientRect().y');page.wait_for_timeout(600);final=page.locator('.practice-goal').evaluate('(e)=>e.getBoundingClientRect().y');assert initial>middle>final,(initial,middle,final)
 assert page.locator('html').get_attribute('data-cue')=='3';page.keyboard.press('Space');assert page.locator('.practice-action').evaluate('(e)=>e.classList.contains("shown")')
 print('Design motion: PASS | same goal moves from center to reference position | arrow before activity | no auto advance')
 ctx.close();b.close()
