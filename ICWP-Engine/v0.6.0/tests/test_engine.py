import copy, json, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from build import load,build
checks=0

def check(ok,msg):
 global checks
 assert ok,msg
 checks+=1

def invalid(deck,change,label):
 d=copy.deepcopy(deck);change(d)
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'deck.json';p.write_text(json.dumps(d,ensure_ascii=False));(Path(tmp)/'synthetic-card.png').write_bytes((ROOT/'examples/synthetic-card.png').read_bytes())
  try:load(p)
  except ValueError:check(True,label)
  else:raise AssertionError(label)

raw=json.loads((ROOT/'examples/pedagogy.json').read_text())
invalid(raw,lambda d:d['shots'][0]['cues'][0]['show'].append('a'),'question-before-answer')
invalid(raw,lambda d:d['shots'][3]['cues'][1]['show'].append('act'),'arrow-before-target')
invalid(raw,lambda d:d['shots'][0]['cues'][0]['show'].append('missing'),'unknown ID')
invalid(raw,lambda d:d['shots'][0]['elements'][0].update(box=[0,0,2000,10]),'out-of-bounds box')
invalid(raw,lambda d:d['shots'][2]['elements'][0].update(asset='../outside.png'),'asset path')
invalid(raw,lambda d:d['shots'][2]['cues'][1]['move']['page'].update(zoom=10),'invalid zoom')
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for name in ['pedagogy','statistics','pedagogy-v2','statistics-v2','practice-v2']:
  path=ROOT/'dist'/f'{name}.html';d=load(ROOT/'examples'/f'{name}.json');states=[(s,c) for s in d['shots'] for c in s['cues']]
  with tempfile.TemporaryDirectory() as tmp:
   out=Path(tmp)/'rebuilt.html';build(ROOT/'examples'/f'{name}.json',out);check(out.read_bytes()==path.read_bytes(),'deterministic build')
  for w,h in [(1920,1080),(1366,768),(360,760)]:
   ctx=browser.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errors=[];requests=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(path.read_text());
   def verify(i):
    s,c=states[i];check(pg.locator('.status').inner_text()==f'{i+1} / {len(states)}','counter');check(set(pg.locator('.canvas .visible').evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==set(c['show']),'visible elements');check(pg.locator('.stage').evaluate('(e)=>e.scrollWidth<=e.clientWidth && e.scrollHeight<=e.clientHeight'),'stage overflow');
    for eid,patch in c.get('move',{}).items():
     el=pg.locator(f'[data-id="{eid}"]');
     if 'box' in patch:check(el.evaluate('(e)=>[e.style.left,e.style.top,e.style.width,e.style.height].map(parseFloat)')==patch['box'],'geometry');
     if 'zoom' in patch:check(el.locator('img').evaluate('(e)=>e.style.transform')==f"scale({patch['zoom']})",'zoom')
   for i in range(len(states)):
    verify(i)
    if i<len(states)-1:pg.keyboard.press('ArrowLeft')
   for i in reversed(range(len(states))):
    verify(i)
    if i>0:pg.keyboard.press('ArrowRight')
   check(pg.locator('.toolbar').evaluate('(e)=>e.scrollWidth<=e.clientWidth'),'toolbar overflow');pg.wait_for_timeout(600);check(pg.locator('.status').inner_text()==f'1 / {len(states)}','no automatic advancement');
   if w==1366:
    pg.screenshot(path=str(ROOT/f'preview-{name}.png'))
    with pg.expect_popup() as pop:pg.locator('[data-action=presenter]').click()
    q=pop.value;q.on('pageerror',lambda e:errors.append(str(e)));check(q.locator('.pn').inner_text()==states[0][1]['note'],'private current note');check(set(q.locator('.mini').nth(1).locator('.visible').evaluate_all('(els)=>els.map(e=>e.dataset.id)'))==set(states[1][1]['show']),'next preview');check(pg.locator('.pn').count()==0,'notes absent in audience');q.get_by_role('button',name='التالي',exact=True).click();verify(1);pg.keyboard.press('ArrowRight');check(q.locator('.pn').inner_text()==states[0][1]['note'],'reverse sync');q.locator('select').select_option(str(len(d['shots'])-1));i=next(i for i,(s,c) in enumerate(states) if s['id']==d['shots'][-1]['id']);verify(i);q.screenshot(path=str(ROOT/f'preview-{name}-presenter.png'));q.close();pg.keyboard.press('Home');verify(0);pg.keyboard.press('b');check(pg.locator('body').evaluate('(e)=>e.classList.contains("blackout")'),'blackout');pg.keyboard.press('b');check(not pg.locator('body').evaluate('(e)=>e.classList.contains("blackout")'),'restore');pg.keyboard.press('m');check(pg.locator('body').evaluate('(e)=>e.classList.contains("no-motion")'),'reduced motion');
    if name=='pedagogy':
     for idx in [5,14]:
      pg.keyboard.press('Home');
      for _ in range(idx):pg.keyboard.press('ArrowLeft')
      verify(idx);pg.screenshot(path=str(ROOT/f'preview-pedagogy-state-{idx+1}.png'))
   check(not errors,f'JS errors: {errors}');check(not requests,f'network: {requests}');print(f'{name} {w}x{h}: PASS — {len(states)} states forward/back, no auto advancement, JS errors=0, HTTP requests=0',flush=True);ctx.close()
 browser.close()
print(f'Assertions passed: {checks}')
