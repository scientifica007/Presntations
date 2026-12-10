from pathlib import Path
from playwright.sync_api import sync_playwright
import json, tempfile, subprocess, os
R=Path(__file__).resolve().parent
n=0
def check(v,label):
 global n
 assert v,label
 n+=1

def run():
 with tempfile.TemporaryDirectory() as td,sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
  context=browser.new_context(viewport={'width':1440,'height':960},offline=True,accept_downloads=True)
  page=context.new_page(); errors=[]; requests=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.set_content((R/'ICWP-Studio-v0.2.0-alpha1.html').read_text());page.wait_for_selector('.visual-hit');page.frame_locator('#preview').locator('.element.visible').first.wait_for()
  check(page.locator('.visual-hit').count()==1,'initial visible only');check(page.locator('.visual-handle').count()==4,'four handles')
  page.locator('#shots button').nth(1).click();page.locator('#cues button').last.click();page.wait_for_selector('.visual-hit:nth-child(5)')
  def box():return [int(page.locator('#'+k).input_value()) for k in ('x','y','w','h')]
  def hit(i):return page.locator(f'.visual-hit[data-index="{i}"]')
  def drag(target,dx,dy):
   b=target.bounding_box();o=page.locator('#visualOverlay').bounding_box();x=b['x']+b['width']/2;y=b['y']+b['height']/2
   page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx*o['width']/1600,y+dy*o['height']/900,steps=8);page.mouse.up()
  def near(a,b,tol=3):return all(abs(x-y)<=tol for x,y in zip(a,b))
  hit(2).click();check(page.locator('#elements button').nth(2).get_attribute('aria-current')=='true','selection sync');check(box()==[800,480,700,150],'exact selected box')
  # Compare overlay to actual runtime geometry at the same viewport.
  target=page.frame_locator('#preview').locator('[data-id="mean"]');target.wait_for();a=hit(2).bounding_box();b=target.bounding_box();check(all(abs(a[k]-b[k])<=2 for k in a),'overlay and runtime geometry')
  drag(hit(2),-100,-60);check(near(box(),[700,420,700,150]),'scaled move');check(page.locator('#elements button').nth(2).get_attribute('aria-current')=='true','selection after move')
  prev=box();drag(page.locator('.visual-handle.se'),80,40);check(near(box(),[prev[0],prev[1],prev[2]+80,prev[3]+40]),'resize se')
  prev=box();drag(page.locator('.visual-handle.nw'),50,30);check(near(box(),[prev[0]+50,prev[1]+30,prev[2]-50,prev[3]-30]),'resize nw')
  page.locator('#elements button').nth(3).click();check(hit(3).get_attribute('aria-pressed')=='true','list to overlay')
  page.locator('#cues button').first.click();check(page.locator('.visual-hit').count()==1 and page.locator('.visual-handle').count()==0,'hidden selection not revealed')
  page.locator('#cues button').last.click();page.locator('#elements button').nth(2).click();page.locator('#dark').click();page.frame_locator('#preview').locator('body.dark').wait_for(state='attached');check(page.locator('.visual-handle').count()==4,'dark handles')
  page.screenshot(path=str(R/'visual-dark.png'),full_page=True)
  page.locator('#dark').click();page.set_viewport_size({'width':1366,'height':768});page.wait_for_timeout(100);prev=box();drag(hit(2),-200,0);check(near(box(),[prev[0]-200,prev[1],prev[2],prev[3]]),'scaled smaller viewport')
  drag(hit(2),3000,3000);x,y,w,h=box();check(x+w==1600 and y+h==900,'clamp move')
  page.locator('#position').select_option('right');check(box()==[820,220,680,360],'preset unchanged');# Capture the final non-overlapping geometry after the AI roundtrip below.
  # Cancel active gesture; project remains unchanged.
  prev=box();a=hit(2).bounding_box();page.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2);page.mouse.down();page.mouse.move(a['x']+a['width']/2-30,a['y']+a['height']/2+10);page.locator('#visualOverlay').dispatch_event('pointercancel',{'pointerId':1});page.mouse.up();check(box()==prev,'cancel restores')
  with page.expect_download() as d:page.locator('#save').click()
  f=Path(td)/'project.json';d.value.save_as(f);raw=json.loads(f.read_text());orig=json.loads((R/'demo.json').read_text());check(raw['shots'][1]['elements'][2]['box']==prev,'saved box');orig['shots'][1]['elements'][2]['box']=prev;check(raw==orig,'no other canonical field changes')
  # AI-authored project: independent program uses exact same operation, then Studio round trips.
  ai=Path(td)/'ai.json';subprocess.run(['node','-e',"const fs=require('fs'),G=require('./geometry.js');let d=JSON.parse(fs.readFileSync(process.argv[1]));G.setBox(d,'example','mean',[850,500,600,120]);fs.writeFileSync(process.argv[2],JSON.stringify(d));",str(f),str(ai)],cwd=R,check=True)
  page.locator('#import').set_input_files(str(ai));page.wait_for_function("document.querySelector('#shots button').getAttribute('aria-current')==='true'");page.locator('#shots button').nth(1).click();page.locator('#cues button').last.click();page.locator('#elements button').nth(2).click();check(box()==[850,500,600,120],'AI JSON editable');page.screenshot(path=str(R/'visual-editor.png'),full_page=True);
  with page.expect_download() as d:page.locator('#save').click()
  ai2=Path(td)/'ai2.json';d.value.save_as(ai2);check(json.loads(ai.read_text())==json.loads(ai2.read_text()),'AI JSON lossless roundtrip')
  engine=Path(os.environ['ICWP_ENGINE']);result=subprocess.run(['python',str(engine/'build.py'),str(ai2),'--check'],capture_output=True,text=True);check(result.returncode==0 and json.loads(result.stdout)['status']=='PASS','canonical compiler')
  with page.expect_download() as d:page.locator('#export').click()
  html=Path(td)/'export.html';d.value.save_as(html);check('visualOverlay' not in html.read_text() and 'ICWPGeometry' not in html.read_text(),'editor absent from export');viewer=context.new_page();viewer.on('pageerror',lambda e:errors.append(str(e)));viewer.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:')) else None);viewer.set_content(html.read_text());viewer.wait_for_selector('.element.visible');check(viewer.locator('.element.visible').count()==1,'export content works');viewer.keyboard.press('Space');check(viewer.locator('.element.visible').inner_text()=='مثال عددي','manual navigation');check(errors==[],str(errors));check(requests==[],str(requests));browser.close()
 print(f'PASS: {n} new explicit browser assertions; offline HTML content (file:// blocked by administrator); 0 JS errors; 0 external requests (Studio and exported viewer).')
if __name__=='__main__':run()
