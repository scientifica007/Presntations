from pathlib import Path
import json, tempfile, subprocess, os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
count=0
def check(cond,label):
 global count
 assert cond,label
 count+=1

def run():
 global count
 with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
  context=browser.new_context(viewport={'width':1440,'height':960},accept_downloads=True,offline=True)
  page=context.new_page(); errors=[]; network=[]; page.on('pageerror',lambda e:errors.append(str(e))); page.on('request',lambda r:network.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.set_content((ROOT/'ICWP-Studio-v0.2.0-alpha2.html').read_text());page.wait_for_selector('#shots button');page.frame_locator('#preview').locator('.element.visible').first.wait_for()
  check(page.locator('#shots button').count()==3,'demo shots');check(page.frame_locator('#preview').locator('.element.visible').inner_text()=='هل يكفي المتوسط لوصف مجموعة؟','demo preview')
  page.screenshot(path=str(ROOT/'preview-studio.png'),full_page=True)
  page.on('dialog',lambda d:d.accept());page.locator('#new').click();check(page.locator('#shots button').count()==1,'new')
  def edit(id,value):
   l=page.locator('#'+id);l.fill(str(value));l.dispatch_event('change')
  edit('deckTitle','اختبار: من الهدف إلى الدليل');edit('shotTitle','السؤال');edit('elementText','ما الغاية؟');edit('note','اسأل المشاركين وانتظر.');check(page.frame_locator('#preview').locator('.element.visible').inner_text()=='ما الغاية؟','edit preview')
  page.locator('#addElement').click();edit('elementText','اكتساب الكفاءة');page.locator('#color').select_option('warm');check(page.locator('#visibility input:checked').count()==1,'new element hidden')
  page.locator('#addCue').click();page.locator('#visibility input').nth(1).check();check(page.locator('#visibility input:checked').count()==2,'cumulative cue');edit('note','ناقش الدليل.');
  page.locator('#prevCue').click();check(page.locator('#visibility input:checked').count()==1,'previous cue');page.locator('#nextCue').click();check(page.locator('#visibility input:checked').count()==2,'next cue')
  page.locator('#position').select_option('bottom');check(page.locator('#y').input_value()=='650','position preset');edit('x',1500);check(page.locator('#status').get_attribute('class')=='status error','invalid geometry');check(page.locator('#x').input_value()=='100','rollback geometry');page.locator('#dark').click();page.frame_locator('#preview').locator('body.dark').wait_for(state='attached',timeout=4000);check(page.frame_locator('#preview').locator('body').evaluate("e=>e.classList.contains('dark')"),'dark preview')
  page.screenshot(path=str(ROOT/'preview-editor-dark.png'),full_page=True)
  page.locator('#addShot').click();edit('shotTitle','الخلاصة');edit('elementText','الدليل يحدد الحكم');page.locator('#upShot').click();check(page.locator('#shots button').first.inner_text()=='1 — الخلاصة','reorder up');page.locator('#downShot').click();check(page.locator('#shots button').last.inner_text()=='2 — الخلاصة','reorder down')
  with page.expect_download() as d:page.locator('#save').click()
  project=Path(td)/'project.json';d.value.save_as(project);raw=json.loads(project.read_text());check(raw['title']=='اختبار: من الهدف إلى الدليل','save title');check(len(raw['shots'])==2 and len(raw['shots'][0]['cues'])==2,'save structure');check(raw['shots'][0]['cues'][0]['note']=='اسأل المشاركين وانتظر.','note preserved')
  page.locator('#new').click();page.locator('#import').set_input_files(str(project));page.wait_for_function("document.querySelector('#deckTitle').value==='اختبار: من الهدف إلى الدليل'");check(page.locator('#shots button').count()==2,'import roundtrip');check(page.locator('#elementText').input_value()=='ما الغاية؟','import text')
  with page.expect_download() as d:page.locator('#save').click()
  saved2=Path(td)/'again.json';d.value.save_as(saved2);check(project.read_bytes()==saved2.read_bytes(),'byte-identical save roundtrip')
  # The full frozen compiler independently accepts the saved project.
  engine=Path(os.environ.get('ICWP_ENGINE',str(ROOT.parent/'ICWP-Engine-v0.8.0')))
  if engine.exists():
   result=subprocess.run(['python',str(engine/'build.py'),str(project),'--check'],capture_output=True,text=True);check(result.returncode==0 and json.loads(result.stdout)['status']=='PASS','canonical compiler')
  with page.expect_download() as d:page.locator('#export').click()
  html=Path(td)/'presentation.html';d.value.save_as(html);(ROOT/'example-export.html').write_bytes(html.read_bytes());(ROOT/'example-project.json').write_bytes(project.read_bytes())
  viewer=context.new_page();viewer.on('pageerror',lambda e:errors.append(str(e)));viewer.on('request',lambda r:network.append(r.url) if r.url.startswith(('http:','https:')) else None);viewer.set_content(html.read_text());viewer.wait_for_selector('.element.visible');check(viewer.locator('.element.visible').count()==1,'export initial');viewer.keyboard.press('Space');check(viewer.locator('.element.visible').count()==2,'export reveal');check('اكتساب الكفاءة' in viewer.locator('.element.visible').all_inner_texts(),'export text');viewer.keyboard.press('Space');check(viewer.locator('.element.visible').inner_text()=='الدليل يحدد الحكم','export next shot');viewer.keyboard.press('ArrowRight');check(viewer.locator('.element.visible').count()==2,'export reverse');viewer.keyboard.press('d');check(viewer.locator('body').evaluate("e=>e.classList.contains('dark')"),'export dark');
  # Preview note is absent from visible audience DOM; presenter displays it separately.
  check('ناقش الدليل.' not in viewer.locator('body').inner_text(),'audience note separation');
  with context.expect_page() as pop: viewer.keyboard.press('p')
  presenter=pop.value;presenter.wait_for_selector('.pn');check(presenter.locator('.pn').inner_text()=='ناقش الدليل.','presenter note');presenter.close();viewer.close()
  # Unsupported import is rejected without mutating the open project.
  bad=Path(td)/'bad.json';bad.write_text(json.dumps({**raw,'schema':3}));page.locator('#import').set_input_files(str(bad));page.wait_for_function("document.querySelector('#status').classList.contains('error')");check(page.locator('#deckTitle').input_value()==raw['title'],'reject unsupported without loss')
  bad.write_text(json.dumps({**raw,'shots':[{**raw['shots'][0],'elements':[{**raw['shots'][0]['elements'][0],'box':[1590,0,40,40]}]}]}));page.locator('#import').set_input_files(str(bad));page.wait_for_timeout(100);check(page.locator('#status').get_attribute('class')=='status error','reject invalid box')
  # Literal hostile text is data, not executable markup.
  edit('elementText','</script><script>window.evil=1</script>');check(page.frame_locator('#preview').locator('.element.visible').inner_text()=='</script><script>window.evil=1</script>','escaped preview text');check(page.evaluate('window.evil===undefined'),'no injected script')
  with page.expect_download() as discard_save:page.locator('#save').click()
  page.locator('#demo').click();page.locator('#shots button').nth(1).click();page.locator('#cues button').last.click();page.frame_locator('#preview').locator('.element.visible').nth(4).wait_for();page.screenshot(path=str(ROOT/'preview-studio-complete.png'),full_page=True)
  for width,height in [(1920,1080),(1366,768),(360,760)]:
   page.set_viewport_size({'width':width,'height':height});page.wait_for_timeout(150);check(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),f'no horizontal overflow {width}');check(page.frame_locator('#preview').locator('.element.visible').count()==5,f'preview {width}')
  check(errors==[],f'JS errors {errors}');check(network==[],f'external requests {network}');browser.close()
 print(f'PASS: {count} explicit browser assertions; HTML content loaded directly (file:// blocked by environment); offline; 0 page errors; 0 HTTP requests. Independent compiler check included when baseline present.')
if __name__=='__main__':run()
