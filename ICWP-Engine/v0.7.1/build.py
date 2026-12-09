#!/usr/bin/env python3
import argparse,html,json,sys
from pathlib import Path
from contract import load,parse,migrate,validate,ContractError
from operations import compile_deck
ROOT=Path(__file__).resolve().parent

def build(path,out):
    d=compile_deck(parse(path),path)[0];data=json.dumps(d,ensure_ascii=False).replace('<','\\u003c');style=(ROOT/'engine/style.css').read_text();js=(ROOT/'engine/runtime.js').read_text();title=html.escape(d['title']);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style id="engine-style">{style}</style></head><body><main class="stage" aria-label="شاشة الجمهور"><div class="canvas"></div></main><footer class="toolbar"><button data-action="prev">السابق</button><span class="status"></span><button data-action="next">التالي</button><button data-action="routes" hidden aria-expanded="false" aria-controls="local-routes">المسار</button><button data-action="presenter">المحاضر</button><button data-action="full">ملء الشاشة</button><button data-action="black">سوداء</button></footer><section id="local-routes" class="local-routes" aria-label="اختيار مسار الشرح" hidden></section><script type="application/json" id="deck-data">{data}</script><script>{js}</script></body></html>''',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description='ICWP compiler / contracts v1–3')
    p.add_argument('deck',type=Path);p.add_argument('output',type=Path,nargs='?');p.add_argument('--check',action='store_true');p.add_argument('--migrate',action='store_true');a=p.parse_args()
    try:
        if a.check:
            d,w=compile_deck(parse(a.deck),a.deck);print(json.dumps({'status':'PASS','warnings':w},ensure_ascii=False,indent=2))
        elif a.migrate:
            if not a.output:p.error('output required')
            raw=migrate(parse(a.deck));validate(raw,a.deck);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(raw,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        else:
            if not a.output:p.error('output required')
            build(a.deck,a.output)
    except ContractError as e:
        print(json.dumps({'status':'FAIL','code':e.code,'path':e.path,'message':e.message},ensure_ascii=False),file=sys.stderr);sys.exit(2)
