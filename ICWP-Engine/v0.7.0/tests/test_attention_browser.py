import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build import build
from contract import parse
from operations import compile_deck
P=ROOT/'examples/attention-v3.json';F=ROOT/'dist/attention-v3.html';d,_=compile_deck(parse(P),P);states=[(s,c) for s in d['shots'] for c in s['cues']];n=0

def check(ok,label):
 global n
 assert ok,label
 n+=1

def read(cv):
 return cv.evaluate('''cv=>{const es=[...cv.querySelectorAll('.element')];let r=cv.querySelector('.attention-region');return {visible:es.filter(e=>e.classList.contains('visible')).map(e=>e.dataset.id),groups:Object.fromEntries(['focused','confirmed','spotlight','path','zoom','context'].map(k=>[k,es.filter(e=>e.classList.contains('em-'+k)).map(e=>e.dataset.id)])),region:r?['left','top','width','height'].map(k=>parseFloat(r.style[k])):null,scales:Object.fromEntries(es.map(e=>[e.dataset.id,e.style.transform]))}}''')

def verify(cv,i):
 s,c=states[i];em=c.get('emphasis',{});mode=em.get('mode');targets=set(em.get('targets',[]));r=read(cv);check(set(r['visible'])==set(c['show']),'visible');
 for m,cls in [('focus','focused'),('confirm','confirmed'),('spotlight','spotlight'),('path','path'),('zoom','zoom')]:check(set(r['groups'][cls])==(targets if mode==m else set()),cls)
 check(set(r['groups']['context'])==(set(c['show'])-targets if mode in ['focus','spotlight','path','zoom'] else set()),'context');check(r['region']==em.get('region'),'spotlight bounds');
 for k,transform in r['scales'].items():check(transform==(f"scale({em['factor']})" if mode=='zoom' and k in targets else ''),'zoom reset')

with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'rebuilt.html';build(P,out);check(out.read_bytes()==F.read_bytes(),'deterministic')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errs=[];req=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(F.read_text());cv=pg.locator('.canvas');
  for i in range(len(states)):
   verify(cv,i);check(pg.locator('.status').inner_text()==f'{i+1} / {len(states)}','counter');mode=states[i][1].get('emphasis',{}).get('mode')
   if w==1366 and mode in ('spotlight','path','zoom','reset'):
    pg.screenshot(path=str(ROOT/f'preview-attention-{i+1}.png'))
   if i<len(states)-1:pg.keyboard.press('ArrowLeft')
  for i in reversed(range(len(states))):
   verify(cv,i)
   if i:pg.keyboard.press('ArrowRight')
  idx=next(i for i,(s,c) in enumerate(states) if c.get('emphasis',{}).get('mode')=='spotlight')
  for _ in range(idx):pg.keyboard.press('ArrowLeft')
  pg.keyboard.press('d');verify(cv,idx);check(pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'dark')
  if w==1366:pg.screenshot(path=str(ROOT/'preview-spotlight-dark.png'))
  with pg.expect_popup() as pp:pg.locator('[data-action=presenter]').click()
  q=pp.value;verify(q.locator('.mini .canvas').nth(0),idx);verify(q.locator('.mini .canvas').nth(1),idx+1);q.get_by_role('button',name='التالي',exact=True).click();verify(cv,idx+1);pg.keyboard.press('b');check(q.locator('.mini').first.evaluate('(e)=>e.classList.contains("black-preview")'),'black preview');pg.keyboard.press('b');verify(cv,idx+1);q.close();pg.wait_for_timeout(650);verify(cv,idx+1);check(not errs,'JS errors');check(not req,'HTTP requests');ctx.close();print(f'{w}x{h}: PASS — {len(states)} states, both directions, presenter and dark theme',flush=True)
 ctx=b.new_context(offline=True,viewport={'width':1366,'height':768},reduced_motion='no-preference');pg=ctx.new_page();pg.set_content(F.read_text());idx=next(i for i,(s,c) in enumerate(states) if c.get('emphasis',{}).get('mode')=='zoom');
 for _ in range(idx-1):pg.keyboard.press('ArrowLeft')
 pg.wait_for_timeout(600);el=pg.locator('[data-id=main]');el.evaluate('(e)=>e.dataset.identity="same"');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(140);scale=lambda:el.evaluate('(e)=>new DOMMatrix(getComputedStyle(e).transform).a');check(1<scale()<1.35,'actual intermediate scale');pg.wait_for_timeout(550);check(abs(scale()-1.35)<.001,'final scale');check(el.get_attribute('data-identity')=='same','same DOM');pg.keyboard.press('ArrowLeft');pg.wait_for_timeout(140);check(1<scale()<1.35,'reset intermediate scale');pg.wait_for_timeout(550);check(abs(scale()-1)<.001,'reset scale');pg.keyboard.press('ArrowRight');pg.wait_for_timeout(600);check(abs(scale()-1.35)<.001,'reverse restore zoom');pg.keyboard.press('m');pg.keyboard.press('ArrowRight');check(abs(scale()-1)<.001,'reduced motion');ctx.close();b.close()
print(f'Assertions passed: {n}')
