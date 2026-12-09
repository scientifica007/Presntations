import sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse
from build import build
P=ROOT/'examples/branch-v3.json';d=compile_deck(parse(P),P)[0];states=[(s,c) for s in d['shots'] for c in s['cues']];n=len(states);checks=0

def check(ok,msg):
 global checks
 assert ok,msg
 checks+=1
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)/'test.html';build(P,out);check(out.read_bytes()==(ROOT/'dist/branch-v3.html').read_bytes(),'determinism')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(1920,1080),(1366,768),(360,760)]:
  ctx=b.new_context(offline=True,viewport={'width':w,'height':h},reduced_motion='reduce');pg=ctx.new_page();errors=[];http=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda r:http.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content((ROOT/'dist/branch-v3.html').read_text())
  def verify(i):
   check(pg.locator('.status').inner_text()==f'{i+1} / {n}',f'counter {i}');check(set(pg.locator('.canvas .visible').evaluate_all('(es)=>es.map(e=>e.dataset.id)'))==set(states[i][1]['show']),f'visibility {i}')
  verify(0);pg.keyboard.press('ArrowLeft');verify(1);check(not pg.locator('[data-action=next]').is_disabled(),'fork next enabled');pg.wait_for_timeout(200);verify(1);check(pg.locator('.local-routes').is_hidden(),'local options initially hidden');check(pg.locator('[data-action=routes]').is_visible(),'local route control');pg.keyboard.press('Space');verify(2);pg.locator('[data-action=next]').click();verify(12);pg.keyboard.press('ArrowRight');verify(2);pg.keyboard.press('ArrowRight');verify(1)
  pg.locator('[data-action=routes]').click();check(pg.locator('.local-routes button').count()==2,'local choices');check(pg.locator('.local-routes').is_visible(),'local menu visible');
  if w==1366:pg.screenshot(path=str(ROOT/'preview-branch-local.png'))
  pg.locator('.local-routes button').nth(1).click();verify(3);pg.keyboard.press('ArrowRight');verify(1);check(pg.locator('.local-routes').is_hidden(),'menu closed');pg.locator('[data-action=routes]').click();pg.keyboard.press('Escape');check(pg.locator('.local-routes').is_hidden(),'escape closes menu');pg.keyboard.press('h');check(pg.locator('[data-action=routes]').is_hidden(),'quiet hides options');pg.keyboard.press('h');pg.keyboard.press('b');check(pg.locator('[data-action=routes]').is_hidden(),'black hides options');pg.keyboard.press('b');pg.locator('[data-action=next]').click();verify(2);pg.keyboard.press('ArrowRight');verify(1)
  with pg.expect_popup() as pop:pg.locator('[data-action=presenter]').click()
  q=pop.value;q.on('pageerror',lambda e:errors.append(str(e)));check(q.locator('.branch-controls button').count()==2,'choices');check(q.locator('.mini').nth(1).locator('.visible').count()>0,'default preview');check(not q.locator('[data-action=next]').is_disabled(),'presenter default enabled');check(pg.locator('[data-action=routes]').is_hidden(),'private options when popup active')
  if w==1366:q.screenshot(path=str(ROOT/'preview-branch-presenter.png'));pg.screenshot(path=str(ROOT/'preview-branch-question.png'))
  q.locator('[data-action=next]').click();verify(2);pg.keyboard.press('ArrowRight');verify(1)
  q.locator('.branch-controls button').nth(0).click();verify(2);check(q.locator('.mini').nth(1).locator('.visible').evaluate_all('(es)=>es.map(e=>e.textContent)')==[states[12][0]['elements'][0]['text']],'redirect preview');q.locator('[data-action=next]').click();verify(12);pg.keyboard.press('ArrowRight');verify(2);pg.keyboard.press('ArrowRight');verify(1);check(q.locator('.branch-controls button').count()==2,'fork restored');pg.keyboard.press('2');verify(3)
  for i in range(4,15):pg.keyboard.press('ArrowLeft');verify(i)
  check(pg.locator('[data-action=next]').is_disabled(),'terminal');check(pg.locator('.em-confirmed').count()==1,'reinforcement')
  if w==1366:pg.screenshot(path=str(ROOT/'preview-branch-final.png'))
  for i in reversed(range(3,14)):pg.keyboard.press('ArrowRight');verify(i)
  pg.keyboard.press('ArrowRight');verify(1);pg.keyboard.press('ArrowRight');verify(0);check(pg.locator('[data-action=prev]').is_disabled(),'history exhausted');pg.keyboard.press('d');check(pg.locator('body').evaluate('(e)=>e.classList.contains("dark")'),'dark');pg.keyboard.press('b');check(q.locator('.mini').first.evaluate('(e)=>e.classList.contains("black-preview")'),'blackout sync');pg.keyboard.press('b');q.locator('select').select_option('4');verify(12);check(pg.locator('[data-action=prev]').is_disabled(),'direct jump resets history');pg.keyboard.press('Home');verify(0);q.close();pg.keyboard.press('ArrowLeft');verify(1);check(pg.locator('[data-action=routes]').is_visible(),'local control restored');check(not errors,errors);check(not http,http);ctx.close();print(f'{w}x{h}: PASS short route, detailed route, reverse history, private choices and direct jump',flush=True)
 b.close()
print(f'Assertions passed: {checks}')
