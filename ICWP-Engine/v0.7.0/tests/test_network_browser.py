import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build import build
from contract import parse
from operations import compile_deck
P=ROOT/'examples/network-v3.json';F=ROOT/'dist/network-v3.html';d,_=compile_deck(parse(P),P);states=[(s,c) for s in d['shots'] for c in s['cues']];n=0

def check(ok,label):
 global n
 assert ok,label
 n+=1
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)/'rebuilt.html';build(P,out);check(out.read_bytes()==F.read_bytes(),'determinism')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errs=[];req=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(F.read_text())
  def verify(i):
   s,c=states[i];em=c.get('emphasis',{});targets=set(em.get('targets',[]));
   check(pg.locator('.status').inner_text()==f'{i+1} / {len(states)}','counter')
   check(set(pg.locator('.canvas .visible').evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==set(c['show']),'visible')
   for mode,cls in [('focus','em-focused'),('confirm','em-confirmed')]:check(set(pg.locator('.canvas .'+cls).evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==(targets if em.get('mode')==mode else set()),'emphasis state')
   check(set(pg.locator('.canvas .em-context').evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==(set(c['show'])-targets if em.get('mode')=='focus' else set()),'context state')
   for e in s['elements']:
    if 'route' in e:check(pg.locator(f'[data-id={e["id"]}] path.trace').get_attribute('d')=='M'+' L'.join(' '.join(str(int(z)) if z==int(z) else str(z) for z in pt) for pt in e['route']),'route')
  for i in range(len(states)):
   verify(i)
   if w==1366 and states[i][1].get('emphasis'):pg.screenshot(path=str(ROOT/f'preview-network-{i+1}.png'))
   if i<len(states)-1:pg.keyboard.press('ArrowLeft')
  for i in reversed(range(len(states))):
   verify(i)
   if i:pg.keyboard.press('ArrowRight')
  i=next(i for i,(s,c) in enumerate(states) if c.get('emphasis',{}).get('targets')==['ga','gc','goal'])
  for _ in range(i):pg.keyboard.press('ArrowLeft')
  pg.keyboard.press('d');verify(i);check(pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'dark')
  if w==1366:pg.screenshot(path=str(ROOT/'preview-network-dark.png'))
  with pg.expect_popup() as pp:pg.locator('[data-action=presenter]').click()
  q=pp.value;check(q.locator('.mini').first.locator('.em-focused').count()==3,'presenter focus');check(q.locator('.mini').nth(1).locator('.em-confirmed').count()==5,'presenter next emphasis');pg.keyboard.press('b');check(q.locator('.mini').first.evaluate('(e)=>e.classList.contains("black-preview")'),'blackout');pg.keyboard.press('b');verify(i);q.close();check(not errs,'errors');check(not req,'network');ctx.close();print(f'{w}x{h}: PASS — {len(states)} cues, emphasis, routed relations, reverse and presenter')
 b.close()
print(f'Assertions passed: {n}')
