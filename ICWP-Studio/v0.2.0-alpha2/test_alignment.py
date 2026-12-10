from pathlib import Path
from playwright.sync_api import sync_playwright
import json, tempfile, subprocess, os
R=Path(__file__).resolve().parent
n=0
def check(v,label):
 global n
 assert v,label
 n+=1
with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 c=browser.new_context(viewport={'width':1536,'height':980},offline=True,accept_downloads=True)
 page=c.new_page();errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
 page.set_content((R/'ICWP-Studio-v0.2.0-alpha2.html').read_text());page.wait_for_selector('.visual-hit');page.locator('#shots button').nth(1).click();page.locator('#cues button').last.click();page.locator('#elements button').nth(2).click()
 def box():return [int(page.locator('#'+k).input_value()) for k in ('x','y','w','h')]
 def align(a):page.locator(f'[data-align="{a}"]').click()
 check(page.locator('#alignRef option').count()==5,'stage and four visible references');check(page.locator('.guide-line.match.y').count()>=2,'shared horizontal guide');check('مستوى أفقي مشترك' in page.locator('#guideInfo').inner_text(),'level info')
 page.locator('#guides').uncheck();check(page.locator('.guide-line').count()==0,'guides off');page.locator('#guides').check();check(page.locator('.guide-line').count()>0,'guides on')
 page.locator('#alignRef').select_option('median');align('y:1');check(box()==[800,480,700,150],'same center y');align('y:0');check(box()[1]==480,'top align');page.locator('#alignRef').select_option('');align('x:1');check(box()==[450,480,700,150],'stage center x');align('y:1');check(box()==[450,375,700,150],'stage center y');align('x:2');check(box()[0]==900,'stage right')
 page.locator('#cleanPreview').click();check(page.locator('#visualOverlay').evaluate("e=>getComputedStyle(e).visibility")=='hidden','clean');page.locator('#cleanPreview').click();check(page.locator('#visualOverlay').evaluate("e=>getComputedStyle(e).visibility")=='visible','return edit')
 # Start from clear space, then move close to stage center; snapping is opt-in.
 for k,v in [('x',800),('y',500)]:
  page.locator('#'+k).fill(str(v));page.locator('#'+k).dispatch_event('change')
 page.locator('#snapGuides').check();b=page.locator('.visual-hit[data-index="2"]').bounding_box();o=page.locator('#visualOverlay').bounding_box();x=b['x']+b['width']/2;y=b['y']+b['height']/2;page.mouse.move(x,y);page.mouse.down();page.mouse.move(x-0*o['width']/1600,y-15*o['height']/900,steps=6);page.mouse.up();check(box()[1]==480,'snap to visible reference')
 page.screenshot(path=str(R/'alignment-editor.png'),full_page=True);page.locator('#dark').click();page.frame_locator('#preview').locator('body.dark').wait_for(state='attached');page.screenshot(path=str(R/'alignment-dark.png'),full_page=True)
 page.locator('#dark').click();page.locator('#cues button').first.click();check(page.locator('#alignRef option').count()==2,'hidden references omitted');check(page.locator('[data-align="x:1"]').is_disabled(),'hidden selection disabled');page.locator('#cues button').last.click()
 # Import the owner's original file, compare exact data and rendering, no write to original.
 if os.getenv('ICWP_OWNER_JSON') and os.getenv('ICWP_OWNER_HTML'):
  original=Path(os.environ['ICWP_OWNER_JSON']);page.locator('#import').set_input_files(str(original));page.wait_for_function("document.querySelector('#deckTitle').value==='عرض 01'");check(page.locator('#deckTitle').input_value()=='عرض 01','owner import');
  with page.expect_download() as d:page.locator('#save').click()
  f=Path(td)/'owner.json';d.value.save_as(f);check(json.loads(f.read_text())==json.loads(original.read_text()),'owner project lossless');res=subprocess.run(['python',os.environ['ICWP_ENGINE']+'/build.py',str(f),'--check'],capture_output=True,text=True);check(res.returncode==0 and json.loads(res.stdout)['status']=='PASS','owner compiler')
  with page.expect_download() as d:page.locator('#export').click()
  html=Path(td)/'owner.html';d.value.save_as(html);check('guide-layer' not in html.read_text() and 'cleanPreview' not in html.read_text(),'guides absent export');check(html.read_bytes()==Path(os.environ['ICWP_OWNER_HTML']).read_bytes(),'owner export byte identical')
 check(errors==[],str(errors));check(requests==[],str(requests));browser.close()
print(f'PASS: {n} alignment, palette-isolation and owner round-trip browser assertions; offline; 0 JS errors; 0 HTTP requests')
