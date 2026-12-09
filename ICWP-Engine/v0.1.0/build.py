#!/usr/bin/env python3
"""Compile validated declarative ICWP JSON into a self-contained offline HTML file."""
import argparse,base64,html,json,math,mimetypes,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def require(ok,msg):
    if not ok: raise ValueError(msg)

def box(v):
    require(isinstance(v,list) and len(v)==4 and all(type(n) in (int,float) and math.isfinite(n) for n in v),'invalid box')
    x,y,w,h=v;require(w>0 and h>0 and x>=0 and y>=0 and x+w<=1600 and y+h<=900,'box outside 1600×900')

def load(path):
    d=json.loads(path.read_text());require(d.get('schema')==1 and isinstance(d.get('title'),str) and d.get('shots'),'invalid deck');seen=set()
    for s in d['shots']:
        sid=s['id'];require(isinstance(sid,str) and sid not in seen and s.get('title') and s.get('purpose') and s.get('cues'),'invalid/duplicate shot');seen.add(sid);elements={}
        for e in s['elements']:
            eid=e['id'];require(isinstance(eid,str) and eid not in elements,'duplicate element');elements[eid]=e;box(e['box']);require(e['type'] in ('text','arrow','image'),'unsupported element');require(e.get('color','ink') in ('ink','accent','warm','muted'),'invalid color')
            if e['type']=='text':require(isinstance(e.get('text'),str) and e['text'] and 20<=e.get('size',64)<=160,'invalid text')
            if e['type']=='arrow':require(e.get('direction','left') in ('left','right','up','down'),'invalid arrow')
            if e['type']=='image':
                p=(path.parent/e['asset']).resolve();require(p.is_relative_to(path.parent.resolve()) and p.is_file(),'invalid asset path');mime=mimetypes.guess_type(p)[0];require(mime in ('image/png','image/jpeg','image/webp') and e.get('alt'),'image needs raster asset and alt');e['data']='data:'+mime+';base64,'+base64.b64encode(p.read_bytes()).decode();del e['asset']
        first={}
        for i,c in enumerate(s['cues']):
            show=c['show'];require(isinstance(show,list) and len(show)==len(set(show)) and set(show)<=elements.keys() and isinstance(c.get('note'),str) and c['note'],'invalid cue')
            for eid in show:first.setdefault(eid,i)
            for eid,p in c.get('move',{}).items():
                require(eid in elements and set(p)<= {'box','size','zoom','focus'},'invalid move');
                if 'box' in p:box(p['box'])
                if 'size' in p:require(elements[eid]['type']=='text' and 20<=p['size']<=160,'invalid move size')
                if 'zoom' in p:require(elements[eid]['type']=='image' and 1<=p['zoom']<=4,'invalid image zoom')
                if 'focus' in p:require(elements[eid]['type']=='image' and isinstance(p['focus'],list) and len(p['focus'])==2 and all(type(n) in (int,float) and 0<=n<=100 for n in p['focus']),'invalid image focus')
        for e in elements.values():
            if e['type']=='arrow' and 'relation' in e:
                r=e['relation'];a,b=r['from'],r['to'];require(a in first and b in first and e['id'] in first,'incomplete relation');ar=first[e['id']]
                require(first[a]<ar and (first[b]<ar if r.get('feedback') else ar<first[b]),'reveal order violation: '+sid+'/'+e['id'])
        for a,b in s.get('before',[]):require(a in first and b in first and first[a]<first[b],'reveal order violation: '+sid)
    return d

def build(path,out):
    d=load(path);data=json.dumps(d,ensure_ascii=False).replace('<','\\u003c');style=(ROOT/'engine/style.css').read_text();js=(ROOT/'engine/runtime.js').read_text();title=html.escape(d['title']);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(f'''<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style id="engine-style">{style}</style></head><body><main class="stage" aria-label="شاشة الجمهور"><div class="canvas"></div></main><footer class="toolbar"><button data-action="prev">السابق</button><span class="status"></span><button data-action="next">التالي</button><button data-action="presenter">المحاضر</button><button data-action="full">ملء الشاشة</button><button data-action="black">سوداء</button></footer><script type="application/json" id="deck-data">{data}</script><script>{js}</script></body></html>''',encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('deck',type=Path);p.add_argument('output',type=Path);a=p.parse_args();build(a.deck,a.output)
