import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build import build
from contract import parse
from operations import compile_deck
P=ROOT/'examples/operations-v3.json';F=ROOT/'dist/operations-v3.html';d,_=compile_deck(parse(P),P);states=[(s,c) for s in d['shots'] for c in s['cues']];n=0

def check(x,label):
 global n
 assert x,label
 n+=1
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)/'rebuilt.html';build(P,out);check(out.read_bytes()==F.read_bytes(),'determinism')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errors=[];requests=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(F.read_text());
  def verify(i):
   s,c=states[i];check(pg.locator('.status').inner_text()==f'{i+1} / {len(states)}','counter');check(set(pg.locator('.canvas .visible').evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==set(c['show']),'visible');check(pg.locator('.stage').evaluate('(e)=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight'),'overflow');
   for el in s['elements']:
    patch=c.get('move',{}).get(el['id'],{});box=patch.get('box',el['box']);loc=pg.locator(f'[data-id="{el["id"]}"]');actual=loc.evaluate('(e)=>[e.style.left,e.style.top,e.style.width,e.style.height].map(parseFloat)');check(all(abs(a-b)<.02 for a,b in zip(actual,box)),f'geometry {i} {el["id"]} {actual} {box}')
  def transition(i,j):
   a,_=states[i];z,_=states[j];links=(z if j>i else a).get('continuity',[]) if a['id']!=z['id'] else []
   for k,link in enumerate(links):
    src=link['from'] if j>i else link['to'];pg.locator(f'[data-id="{src}"]').evaluate('(e,k)=>e.dataset.testIdentity=k',str(k))
   pg.keyboard.press('ArrowLeft' if j>i else 'ArrowRight');verify(j)
   for k,link in enumerate(links):
    dest=link['to'] if j>i else link['from'];check(pg.locator(f'[data-id="{dest}"]').get_attribute('data-test-identity')==str(k),'same DOM object across shot')
  verify(0)
  for i in range(len(states)-1):
   transition(i,i+1)
   if w==1366 and i+1 in (1,6,9,10,12):pg.screenshot(path=str(ROOT/f'preview-operations-state-{i+2}.png'))
  for i in reversed(range(1,len(states))):transition(i,i-1)
  pg.wait_for_timeout(650);verify(0);check(not errors,'JS errors');check(not requests,'network')
  if w==1366:
   with pg.expect_popup() as pp:pg.locator('[data-action=presenter]').click()
   q=pp.value;check(q.locator('.pn').inner_text()==states[0][1]['note'],'note');q.get_by_role('button',name='التالي',exact=True).click();verify(1);check(q.locator('.pn').inner_text()==states[1][1]['note'],'sync');check(pg.locator('.pn').count()==0,'privacy');q.close()
  ctx.close();print(f'{w}x{h}: PASS — all {len(states)} states, reverse, continuity identity')
 # Actual motion across boundary, not just final geometry.
 ctx=b.new_context(offline=True,viewport={'width':1366,'height':768},reduced_motion='no-preference');pg=ctx.new_page();pg.set_content(F.read_text());pg.keyboard.press('End');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(650);loc=pg.locator('[data-id="alignment"]');loc.evaluate('(e)=>e.dataset.identity="persistent"');pg.keyboard.press('ArrowRight');loc=pg.locator('[data-id="whole"]');check(loc.get_attribute('data-identity')=='persistent','reverse identity');pg.wait_for_timeout(140);mid=loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)');check(100<mid<320,f'actual intermediate position {mid}');pg.wait_for_timeout(500);check(abs(loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)')-320)<1,'final position');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(150);loc=pg.locator('[data-id="alignment"]');mid=loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)');check(100<mid<320,'forward motion');pg.wait_for_timeout(500);check(abs(loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)')-100)<1,'forward final');pg.keyboard.press('Home');check(pg.locator('[data-id="concept"]').get_attribute('data-identity') is None,'non-adjacent jump does not reuse');ctx.close();b.close()
print(f'Assertions passed: {n}')
