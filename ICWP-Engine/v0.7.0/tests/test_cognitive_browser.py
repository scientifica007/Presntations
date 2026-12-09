import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build import build
from contract import parse
from operations import compile_deck
P=ROOT/'examples/cognitive-v3.json';F=ROOT/'dist/cognitive-v3.html';d,_=compile_deck(parse(P),P);states=[(s,c) for s in d['shots'] for c in s['cues']];n=0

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
    patch=c.get('move',{}).get(el['id'],{});box=patch.get('box',el['box']);loc=pg.locator(f'[data-id="{el["id"]}"]');actual=loc.evaluate('(e)=>[e.style.left,e.style.top,e.style.width,e.style.height].map(parseFloat)');check(all(abs(a-b)<.02 for a,b in zip(actual,box)),f'geometry {i} {el["id"]}')
  for i in range(len(states)):
   verify(i)
   if w==1366 and i in (9,21,31):pg.screenshot(path=str(ROOT/f'preview-state-{i+1}.png'))
   if i<len(states)-1:pg.keyboard.press('ArrowLeft')
  pg.keyboard.press('d');check(pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'dark theme');
  # Actual text foreground and background contrast for the declared dark palette, against the lightest stage point.
  for role in ['ink','accent','warm','muted']:
   contrast=pg.evaluate('''role=>{let hex=getComputedStyle(document.body).getPropertyValue('--'+role).trim();function lum(h){let a=h.match(/[0-9a-f]{2}/gi).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*a[0]+.7152*a[1]+.0722*a[2]}return (lum(hex)+.05)/(lum('#1b2b34')+.05)}''',role);check(contrast>=4.5,'dark contrast '+role)
  if w==1366:pg.screenshot(path=str(ROOT/'preview-dark.png'))
  with pg.expect_popup() as pp:pg.locator('[data-action=presenter]').click()
  q=pp.value;check(q.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'presenter theme');pg.keyboard.press('b');check(pg.locator('.canvas').evaluate('(e)=>getComputedStyle(e).display')=='none','blackout hides content');check(q.locator('.mini').first.evaluate('(e)=>e.classList.contains("black-preview")'),'current preview matches blackout');check(pg.locator('.toolbar').evaluate('(e)=>getComputedStyle(e).color')=='rgb(243, 245, 239)','blackout readable controls');
  if w==1366:pg.screenshot(path=str(ROOT/'preview-blackout.png'))
  pg.keyboard.press('b');check(not q.locator('.mini').first.evaluate('(e)=>e.classList.contains("black-preview")'),'preview restored');verify(len(states)-1);q.close();pg.keyboard.press('d');check(not pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'light restored')
  for i in reversed(range(len(states))):
   verify(i)
   if i:pg.keyboard.press('ArrowRight')
  pg.wait_for_timeout(650);verify(0);check(not errors,'JS errors');check(not requests,'network');ctx.close();print(f'{w}x{h}: PASS — all {len(states)} states, forward/reverse, themes, blackout, presenter')
 ctx=b.new_context(offline=True,viewport={'width':1366,'height':768},reduced_motion='no-preference');pg=ctx.new_page();pg.set_content(F.read_text());
 i=next(i for i,(s,c) in enumerate(states) if s['id']=='classify' and c.get('move'));pg.keyboard.press('Home')
 for _ in range(i-1):pg.keyboard.press('ArrowLeft')
 pg.wait_for_timeout(650);loc=pg.locator('[data-id=i1]');loc.evaluate('(e)=>e.dataset.identity="keep"');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(140);mid=loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)');check(365<mid<735,'actual classification movement');check(loc.get_attribute('data-identity')=='keep','same DOM');pg.wait_for_timeout(550);check(abs(loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)')-365)<1,'classification endpoint');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(140);mid=loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)');check(365<mid<735,'reverse movement');pg.wait_for_timeout(550);check(abs(loc.evaluate('(e)=>parseFloat(getComputedStyle(e).top)')-735)<1,'reverse endpoint');ctx.close();b.close()
print(f'Assertions passed: {n}')
