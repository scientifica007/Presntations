"""Fast regression: every old example, all states, browser forward/reverse."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from operations import compile_deck
from contract import parse
n=0
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=b.new_context(offline=True,viewport={'width':1366,'height':768},reduced_motion='reduce');pg=ctx.new_page();err=[];pg.on('pageerror',lambda e:err.append(str(e)))
 for path in sorted((ROOT/'examples').glob('*.json')):
  if path.stem in ('network-v3','attention-v3'):continue
  d,_=compile_deck(parse(path),path);states=[c for s in d['shots'] for c in s['cues']];pg.set_content((ROOT/'dist'/f'{path.stem}.html').read_text());
  seq=list(range(len(states)))+list(reversed(range(len(states)-1)))
  for k,i in enumerate(seq):
   expected=states[i]['show'];actual=pg.locator('.canvas .visible').evaluate_all('(es)=>es.map(e=>e.dataset.id)');assert set(actual)==set(expected),path;assert pg.locator('.status').inner_text()==f'{i+1} / {len(states)}';n+=2
   if k+1<len(seq):pg.keyboard.press('ArrowLeft' if seq[k+1]>i else 'ArrowRight')
  print(path.stem,'PASS')
 assert not err,err
 b.close()
print('Assertions passed:',n)
