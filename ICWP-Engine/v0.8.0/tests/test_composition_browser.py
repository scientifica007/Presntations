import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build import build
from contract import parse
from operations import compile_deck
P=ROOT/'examples/composition-v3.json';F=ROOT/'dist/composition-v3.html';d,_=compile_deck(parse(P),P);states=[(s,c) for s in d['shots'] for c in s['cues']];n=0

def check(ok,label):
 global n
 assert ok,label
 n+=1

def verify(pg,i):
 s,c=states[i];cv=pg.locator('.canvas');em=c.get('emphasis',{});mode=em.get('mode');targets=set(em.get('targets',[]));actual=cv.locator('.element').evaluate_all('es=>es.map(e=>({id:e.dataset.id,text:e.textContent,visible:e.classList.contains("visible"),focus:e.classList.contains("em-focused"),confirm:e.classList.contains("em-confirmed")}))');read=lambda k:{e['id'] for e in actual if e[k]}
 check(read('visible')==set(c['show']),'visible');check(read('focus')==(targets if mode=='focus' else set()),'focus');check(read('confirm')==(targets if mode=='confirm' else set()),'confirmation');check(pg.locator('.status').inner_text()==f'{i+1} / {len(states)}','counter')
 check({e['id']:e['text'] for e in actual}=={e['id']:e['text'] for e in s['elements']},'binding')
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'rebuilt.html';build(P,out);check(out.read_bytes()==F.read_bytes(),'deterministic build')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errs=[];http=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:http.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(F.read_text())
  for i,(s,c) in enumerate(states):
   verify(pg,i)
   if w==1366 and c['id'] in ('focus-parts','confirm-summary','common-focus','compare-confirm'):pg.screenshot(path=str(ROOT/f'preview-{s["id"]}-{c["id"]}.png'))
   if i<len(states)-1:pg.keyboard.press('Space')
  pg.keyboard.press('d');verify(pg,len(states)-1);check(pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'dark');
  if w==1366:pg.screenshot(path=str(ROOT/'preview-dark.png'))
  with pg.expect_popup() as pp:pg.locator('[data-action=presenter]').click()
  q=pp.value;q.locator('[data-action=prev]').click();verify(pg,len(states)-2);q.locator('[data-action=next]').click();verify(pg,len(states)-1);check(q.locator('.mini .em-confirmed').count()==2,'presenter confirmation');q.close()
  for i in reversed(range(len(states)-1)):
   pg.keyboard.press('ArrowRight');verify(pg,i)
  check(not errs,errs);check(not http,http);ctx.close();print(f'{w}x{h}: PASS — all {len(states)} states forward and reverse, presenter and dark',flush=True)
 b.close()
print('Assertions passed:',n)
