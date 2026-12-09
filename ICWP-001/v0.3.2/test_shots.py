from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
html=root/'ICWP-001-shot-study-v0.3.2.html'
expected=[1,2,4,2,2,1,2,1,4,6,6]
states=[(s,c) for s,n in enumerate(expected,1) for c in range(1,n+1)]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for w,h in [(1920,1080),(1366,768),(360,760)]:
        ctx=b.new_context(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce')
        page=ctx.new_page(); errs=[]; req=[]
        page.on('pageerror',lambda e: errs.append(str(e)))
        page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None)
        try:
            page.goto(html.as_uri()); assert page.locator('.shot.active').count()==1
            method='file://'
        except Exception:
            page.close(); page=ctx.new_page(); page.on('pageerror',lambda e: errs.append(str(e))); page.on('request',lambda r:req.append(r.url) if r.url.startswith(('http:','https:')) else None); page.set_content(html.read_text()); method='set_content fallback'
        def state(): return tuple(map(int,page.locator('html').evaluate('(e)=>[e.dataset.shot,e.dataset.cue]')))
        def check(s,c):
            assert state()==(s,c), (state(),s,c)
            assert page.locator('.shot.active').count()==1
            assert page.locator('.shot.active').evaluate('(s,c)=>[...s.querySelectorAll("[data-cue]")].every(e=>e.classList.contains("shown")===((Number(e.dataset.cue)<c && (e.dataset.until===undefined || c-1<=Number(e.dataset.until)))))',c)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (w,h,s,c,'horizontal')
            assert page.locator('.shot.active').evaluate('(s)=>{let r=s.getBoundingClientRect();return r.top>=-1&&r.bottom<=innerHeight+1}'),(w,h,s,c,'vertical')
        # Enforce arrow-first semantics and the exact two-line thesis.
        assert page.locator('.shot').nth(1).locator('.thesis span').all_text_contents()==['ليس المهم ما قدمناه فقط','بل ما اكتسبه المتكون']
        assert page.locator('.shot').nth(1).locator('.thesis span').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[0,1]
        assert page.locator('.shot').nth(8).locator('.pair [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2]
        assert page.locator('.shot').nth(10).locator('.chain [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2,3,4]
        assert page.evaluate('document.fonts.check("20px Noto Naskh Arabic")')
        assert page.locator('.shot').nth(3).locator('.singleword').inner_text()=='مثال'
        assert page.locator('.doc-frame img').evaluate_all('(els)=>els.every(e=>e.complete && e.naturalWidth>0)')
        for i,(s,c) in enumerate(states):
            check(s,c)
            if s in (5,7):
                assert page.locator('.shot.active figure.shown').count()==1
                assert page.locator('.shot.active figure.shown img').evaluate('(e)=>{let r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth}')
            if w==1366 and (s,c) in [(2,2),(4,1),(4,2),(5,1),(5,2),(7,1),(7,2),(9,3),(10,1),(11,6)]:
                page.screenshot(path=str(root/f'preview-{s}-{c}.png'))
            if i<len(states)-1:page.keyboard.press('Space')
        for i,(s,c) in enumerate(reversed(states)):
            check(s,c)
            if i<len(states)-1: page.keyboard.press('ArrowRight')
        page.keyboard.press('End'); assert state()==states[-1]
        page.keyboard.press('Home'); assert state()==states[0]
        page.keyboard.press('n');assert page.locator('#notes').is_visible();page.keyboard.press('Escape');assert not page.locator('#notes').is_visible()
        page.keyboard.press('h');assert page.locator('body').evaluate('(e)=>e.classList.contains("quiet")');page.keyboard.press('h')
        page.keyboard.press('b');assert page.locator('body').evaluate('(e)=>e.classList.contains("blackout")');page.keyboard.press('b')
        page.keyboard.press('m');assert page.locator('body').evaluate('(e)=>e.classList.contains("no-motion")')
        assert not errs and not req,(errs,req)
        print(f'{w}x{h}: PASS | {method} | {len(states)} states forward/back | notes, quiet, blackout, reduced motion | no overflow | JS errors=0 | external requests=0')
        ctx.close()
    b.close()
