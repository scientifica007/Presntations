from pathlib import Path
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json, os
root=Path(__file__).resolve().parent
html=root/'ICWP-001-v1.0.0-rc1.html'
m=json.loads((root/'mapping.json').read_text()); plan=json.loads((root/'cue-plan.json').read_text()); expected=[len(x['notes']) for x in plan]
assert len(expected)==43 and sum(expected)==168
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--allow-file-access-from-files'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce'); page=ctx.new_page();errs=[];req=[]
  page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.set_content(html.read_text());mode='set_content (file URL blocked by administrator)'
  page.locator('.shot.active').wait_for();page.evaluate('document.fonts.ready');page.evaluate('Promise.all([...document.images].map(i=>i.decode()))')
  result=page.evaluate('''(expected)=>{let failures=[];const check=(s,c)=>{let a=document.querySelector('.shot.active');let r=a.getBoundingClientRect();if(+document.documentElement.dataset.shot!==s+1||+document.documentElement.dataset.cue!==c+1||document.querySelectorAll('.shot.active').length!==1||config[s].notes.length!==expected[s])failures.push([s,c,'state']);if([...a.querySelectorAll('[data-cue]')].some(e=>e.classList.contains('shown')!==(Number(e.dataset.cue)<=c&&(e.dataset.until===undefined||c<=Number(e.dataset.until)))))failures.push([s,c,'reveal']);if(document.documentElement.scrollWidth>innerWidth||r.top< -1||r.bottom>innerHeight+1)failures.push([s,c,'overflow',r.top,r.bottom]);if(a.querySelector('.camera')&&a.querySelector('.camera').dataset.state!==String(c))failures.push([s,c,'camera']);};let states=expected.flatMap((n,s)=>Array.from({length:n},(_,c)=>[s,c]));for(let i=0;i<states.length;i++){check(...states[i]);if(i<states.length-1)step(1)}for(let i=states.length-1;i>=0;i--){check(...states[i]);if(i>0)step(-1)}return failures}''',expected)
  assert not result,(w,h,result[:20]);assert not errs and not req,(errs,req)
  page.keyboard.press('Space');assert page.locator('html').get_attribute('data-shot')=='2';page.keyboard.press('ArrowRight');assert page.locator('html').get_attribute('data-shot')=='1'
  for name,s in m['new'].items():
   for c in (0,expected[s-1]-1):
    page.evaluate('(args)=>go(...args)',[s-1,c]);page.wait_for_timeout(30)
    if w==1366:page.screenshot(path=str(root/f'preview-{name}-{c+1}.png'))
  assert page.evaluate("shots.filter(x=>x.dataset.shot==='specialty').every(x=>x.nextElementSibling.classList.contains('crosscase'))")
  assert page.evaluate("[...document.images].every(i=>i.complete&&i.naturalWidth>0)")
  print(f'{w}x{h}: PASS | {mode} | 168 states forward/back | keyboard smoke | image decode | no overflow | JS errors=0 | HTTP requests=0',flush=True);ctx.close()
 ctx=b.new_context(viewport={'width':1366,'height':768},offline=True,reduced_motion='reduce');page=ctx.new_page();errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 page.set_content(html.read_text())
 with page.expect_popup() as pop:page.keyboard.press('p')
 popup=pop.value;popup.locator('#pcount').wait_for();assert popup.locator('#pcount').inner_text().startswith('1/')
 assert popup.frame_locator('#current').locator('.shot.active').get_attribute('data-shot')=='chapter';assert popup.frame_locator('#upnext').locator('.shot.active').get_attribute('data-original')=='1'
 page.keyboard.press('n');assert not page.locator('#notes').is_visible();popup.locator('#pnext').click();assert page.locator('html').get_attribute('data-shot')=='2';page.keyboard.press('Space');assert popup.locator('#pcount').inner_text().startswith('3/')
 popup.locator('#jump').select_option(str(m['chapters'][-1]-1));assert page.locator('.shot.active').get_attribute('data-shot')=='chapter'
 page.evaluate('(args)=>go(...args)',[m['new']['prompt']-1,4]);assert popup.frame_locator('#current').locator('.shot.active').get_attribute('data-new')=='prompt';assert popup.frame_locator('#upnext').locator('.shot.active').get_attribute('data-new')=='solution';assert page.locator('.shot.active').get_attribute('data-new')=='prompt';popup.screenshot(path=str(root/'presenter-preview.png'))
 page.evaluate('(args)=>go(...args)',[m['original']['5']-1,2]);assert popup.frame_locator('#current').locator('.camera').get_attribute('data-state')=='2';assert popup.frame_locator('#upnext').locator('.camera').get_attribute('data-state')=='3'
 popup.locator('#pblack').click();assert page.locator('body').evaluate('(e)=>e.classList.contains("blackout")');assert popup.frame_locator('#current').locator('body').evaluate('(e)=>e.classList.contains("blackout")');popup.locator('#pblack').click();popup.locator('#pclose').click();page.wait_for_timeout(100);assert not page.locator('body').evaluate('(e)=>e.classList.contains("presenter-mode")');assert not errs,errs
 print('Presenter: PASS | current/next, chapter jump, manual control, camera, workshop answer not exposed on audience, blackout, notes isolation, close',flush=True);ctx.close();b.close()
