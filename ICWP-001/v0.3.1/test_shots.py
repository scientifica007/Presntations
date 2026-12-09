from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
html=root/'ICWP-001-shot-study-v0.3.1.html'
expected=[1,2,4,1,1,4,5,6]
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
            assert page.locator('.shot.active').evaluate('(s,c)=>[...s.querySelectorAll("[data-cue]")].every(e=>e.classList.contains("shown")===(Number(e.dataset.cue)<c))',c)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (w,h,s,c,'horizontal')
            assert page.locator('.shot.active').evaluate('(s)=>{let r=s.getBoundingClientRect();return r.top>=-1&&r.bottom<=innerHeight+1}'),(w,h,s,c,'vertical')
        # Enforce arrow-first semantics and the exact two-line thesis.
        assert page.locator('.shot').nth(1).locator('.thesis span').all_text_contents()==['ليس المهم ما قدمناه فقط','بل ما اكتسبه المتكون']
        assert page.locator('.shot').nth(1).locator('.thesis span').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[0,1]
        assert page.locator('.shot').nth(5).locator('.pair [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2]
        assert page.locator('.shot').nth(7).locator('.chain [data-cue]').evaluate_all('(els)=>els.map(e=>Number(e.dataset.cue))')==[1,2,3,4]
        for i,(s,c) in enumerate(states):
            check(s,c)
            if w==1366 and (s,c) in [(1,1),(2,1),(2,2),(6,2),(6,3),(8,2),(8,3),(8,4),(8,5),(8,6)]:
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
