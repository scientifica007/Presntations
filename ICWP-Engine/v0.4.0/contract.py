"""ICWP v2 authoring contract; standard-library-only validation and migration."""
import copy,json,math,mimetypes,base64,re
from pathlib import Path

class ContractError(ValueError):
    def __init__(self,code,path,message):
        self.code,self.path,self.message=code,path,message
        super().__init__(f'{code} {path}: {message}')

def need(ok,code,path,msg):
    if not ok: raise ContractError(code,path,msg)
def obj(x,p,required=(),optional=()):
    need(type(x) is dict,'TYPE',p,'expected object')
    need(set(required)<=x.keys(),'REQUIRED',p,'missing '+', '.join(sorted(set(required)-x.keys())))
    need(x.keys()<=set(required)|set(optional),'UNKNOWN_FIELD',p,'unknown '+', '.join(sorted(x.keys()-set(required)-set(optional))))
def arr(x,p,nonempty=True):
    need(type(x) is list and (x or not nonempty),'TYPE',p,'expected '+('nonempty ' if nonempty else '')+'array')
def string(x,p):need(type(x) is str and bool(x.strip()),'TYPE',p,'expected nonempty string')
def ident(x,p):
    need(type(x) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',x) is not None,'ID',p,'invalid identifier')
def num(x,lo,hi,p):need(type(x) in (int,float) and lo<=x<=hi and math.isfinite(x),'RANGE',p,f'expected finite number in [{lo}, {hi}]')
def box(x,p):
    arr(x,p);need(len(x)==4,'BOX',p,'expected four coordinates')
    for j,v in enumerate(x):num(v,0,1600 if j%2==0 else 900,f'{p}/{j}')
    a,b,w,h=x;need(w>0 and h>0 and a+w<=1600 and b+h<=900,'BOX',p,'outside 1600×900')
def pairs(xs,p):
    arr(xs,p,False)
    for i,x in enumerate(xs):
        arr(x,f'{p}/{i}');need(len(x)==2,'TYPE',f'{p}/{i}','expected pair');ident(x[0],p);ident(x[1],p)
def parse(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'DUPLICATE_KEY','/',k);d[k]=v
        return d
    try:return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,parse_constant=lambda s: (_ for _ in ()).throw(ContractError('NONFINITE','/',s)))
    except (json.JSONDecodeError,UnicodeError,OSError) as e:raise ContractError('INPUT','/',str(e)) from e

def migrate(raw):
    need(type(raw) is dict,'TYPE','/','expected deck object')
    need(type(raw.get('schema')) is int and raw['schema'] in (1,2),'VERSION','/schema','supported versions: 1, 2')
    d=copy.deepcopy(raw)
    if d['schema']==2:return d
    d['schema']=2
    arr(d.get('shots'),'/shots')
    for i,s in enumerate(d['shots']):
        need(type(s) is dict,'TYPE',f'/shots/{i}','expected object')
        arr(s.get('cues'),f'/shots/{i}/cues')
        for j,c in enumerate(s['cues']):
            need(type(c) is dict,'TYPE',f'/shots/{i}/cues/{j}','expected object')
            need('id' not in c,'UNKNOWN_FIELD',f'/shots/{i}/cues/{j}/id','v1 has no cue id')
            c['id']=f'cue-{j+1:03d}'
    return d

def validate(raw,path):
    d=migrate(raw); warnings=[]; first={}; shot_index={}; offsets=0
    obj(d,'/',('schema','title','shots'),('checks',));string(d['title'],'/title');arr(d['shots'],'/shots')
    for i,s in enumerate(d['shots']):
        p=f'/shots/{i}';obj(s,p,('id','title','purpose','source','elements','cues'),('before','context','kind','provenance'))
        sid=s['id'];ident(sid,p+'/id');need(sid not in shot_index,'DUPLICATE_ID',p+'/id',sid);shot_index[sid]=i
        for k in ('title','purpose','source'):string(s[k],p+'/'+k)
        if 'context' in s:ident(s['context'],p+'/context')
        if 'kind' in s:need(type(s['kind']) is str and s['kind'] in ('focus','cumulative','relational','bridge','document','practice','solution'),'ENUM',p+'/kind','invalid kind')
        if 'provenance' in s:
            q=s['provenance'];obj(q,p+'/provenance',('kind','reference'),('locator',));need(type(q['kind']) is str and q['kind'] in ('official','interpretation','proposal','synthetic','mixed'),'ENUM',p+'/provenance/kind','invalid provenance');string(q['reference'],p+'/provenance/reference')
            if 'locator' in q:string(q['locator'],p+'/provenance/locator')
            if q['kind']=='official':need('locator' in q,'VD-10',p+'/provenance','official source needs locator')
        else:warnings.append({'code':'VD-11','path':p,'message':'provenance not explicitly classified'})
        arr(s['elements'],p+'/elements');els={}
        for j,e in enumerate(s['elements']):
            q=f'{p}/elements/{j}';need(type(e) is dict,'TYPE',q,'expected element object');t=e.get('type');need(type(t) is str and t in ('text','arrow','image'),'ENUM',q+'/type','invalid element type')
            required={'text':('text',),'arrow':(),'image':('asset','alt')}[t];optional={'text':('size','weight'),'arrow':('direction','relation'),'image':()}[t]
            obj(e,q,('id','type','box')+required,('color',)+optional);eid=e['id'];ident(eid,q+'/id');need(eid not in els,'DUPLICATE_ID',q+'/id',eid);els[eid]=e;box(e['box'],q+'/box')
            need(type(e.get('color','ink')) is str and e.get('color','ink') in ('ink','accent','warm','muted'),'ENUM',q+'/color','invalid palette role')
            if t=='text':
                string(e['text'],q+'/text');num(e.get('size',64),20,160,q+'/size');need(type(e.get('weight',700)) is int and e.get('weight',700) in (400,700),'ENUM',q+'/weight','400 or 700')
            if t=='arrow':
                need(type(e.get('direction','left')) is str and e.get('direction','left') in ('left','right','up','down'),'ENUM',q+'/direction','invalid direction')
                if 'relation' in e:
                    r=e['relation'];obj(r,q+'/relation',('from','to'),('feedback',));ident(r['from'],q);ident(r['to'],q);need(type(r.get('feedback',False)) is bool,'TYPE',q+'/relation/feedback','boolean required');need(len({eid,r['from'],r['to']})==3,'VD-05',q+'/relation','distinct source, arrow, target required')
                else:warnings.append({'code':'VD-05','path':q,'message':'arrow without declared relation'})
            if t=='image':
                string(e['asset'],q+'/asset');string(e['alt'],q+'/alt');f=(path.parent/e['asset']).resolve();need(f.is_relative_to(path.parent.resolve()) and f.is_file(),'ASSET',q+'/asset','missing or outside deck directory');mime=mimetypes.guess_type(f)[0];need(mime in ('image/png','image/jpeg','image/webp'),'ASSET',q+'/asset','unsupported image extension');data=f.read_bytes();need((mime=='image/png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/jpeg' and data.startswith(b'\xff\xd8\xff')) or (mime=='image/webp' and data[:4]==b'RIFF' and data[8:12]==b'WEBP'),'ASSET',q+'/asset','image signature mismatch');e['data']='data:'+mime+';base64,'+base64.b64encode(data).decode();del e['asset']
        arr(s['cues'],p+'/cues');local={};ids=set()
        for j,c in enumerate(s['cues']):
            q=f'{p}/cues/{j}';obj(c,q,('id','show','note'),('move','motion_reason'));ident(c['id'],q+'/id');need(c['id'] not in ids,'DUPLICATE_ID',q+'/id',c['id']);ids.add(c['id']);string(c['note'],q+'/note');arr(c['show'],q+'/show',False)
            for e in c['show']:ident(e,q+'/show');need(e in els,'UNKNOWN_ID',q+'/show',e)
            need(len(set(c['show']))==len(c['show']),'DUPLICATE_ID',q+'/show','duplicate visible element')
            for e in c['show']:local.setdefault(e,j);first.setdefault(sid+'/'+e,offsets+j)
            if 'motion_reason' in c:string(c['motion_reason'],q+'/motion_reason')
            moves=c.get('move',{});need(type(moves) is dict,'TYPE',q+'/move','expected object')
            if moves and 'motion_reason' not in c:warnings.append({'code':'VD-09','path':q,'message':'motion function not explicitly named'})
            for e,m in moves.items():
                r=q+'/move/'+e;need(e in els,'UNKNOWN_ID',r,e);obj(m,r,(),('box','size','zoom','focus'));need(bool(m),'REQUIRED',r,'empty transform')
                if 'box' in m:box(m['box'],r+'/box')
                if 'size' in m:need(els[e]['type']=='text','TYPE',r+'/size','text only');num(m['size'],20,160,r+'/size')
                if 'zoom' in m:need(els[e]['type']=='image','TYPE',r+'/zoom','image only');num(m['zoom'],1,4,r+'/zoom')
                if 'focus' in m:
                    need(els[e]['type']=='image','TYPE',r+'/focus','image only');arr(m['focus'],r+'/focus');need(len(m['focus'])==2,'TYPE',r+'/focus','expected pair');[num(n,0,100,r+'/focus') for n in m['focus']]
        for e in els.values():
            eid=e['id'];q=p+'/elements/'+eid
            if eid not in local:warnings.append({'code':'UNUSED','path':q,'message':'element never shown'})
            if 'relation' in e:
                r=e['relation'];a,b=r['from'],r['to'];code='VD-17' if r.get('feedback') else 'VD-05';need({a,b,eid}<=local.keys(),code,q,'relation endpoint or arrow never shown');ar=local[eid];need(local[a]<ar and (local[b]<ar if r.get('feedback') else ar<local[b]),code,q,'invalid first reveal order');shown=s['cues'][ar]['show'];need(a in shown and (not r.get('feedback') or b in shown),code,q,'source (and feedback target) must remain visible at reveal');
                if not r.get('feedback'):need(eid in s['cues'][local[b]]['show'] and a in s['cues'][local[b]]['show'],code,q,'source and arrow must remain visible at target reveal')
        pairs(s.get('before',[]),p+'/before')
        for a,b in s.get('before',[]):need(a in local and b in local and local[a]<local[b],'ORDER',p+'/before',f'{a} must precede {b}')
        offsets+=len(s['cues'])
    checks=d.get('checks',[]);arr(checks,'/checks',False)
    for i,c in enumerate(checks):
        p=f'/checks/{i}';need(type(c) is dict,'TYPE',p,'expected object');rule=c.get('rule');need(type(rule) is str and rule in ('VD-04','VD-06','VD-16','VD-18','VD-19','VD-21'),'ENUM',p+'/rule','unsupported declared rule')
        obj(c,p,('rule','before','after'))
        a,b=c['before'],c['after'];string(a,p+'/before');string(b,p+'/after')
        if rule in ('VD-06','VD-19'):
            need(a in shot_index and b in shot_index and shot_index[a]+1==shot_index[b],rule,p,'bridge must immediately precede target shot');s,t=d['shots'][shot_index[a]],d['shots'][shot_index[b]];need(s.get('kind')=='bridge' and s.get('context') and s.get('context')==t.get('context'),rule,p,'bridge and target must declare same context')
        else:
            need(a in first and b in first and first[a]<first[b],rule,p,'first element must precede second')
            if rule=='VD-21':
                sa,sb=a.split('/')[0],b.split('/')[0];need(sa!=sb and d['shots'][shot_index[sa]].get('kind')=='practice' and d['shots'][shot_index[sb]].get('kind')=='solution',rule,p,'separate practice and solution shots required')
    # Context changes are machine-visible only when authors declare context.
    for i,s in enumerate(d['shots']):
        if i and s.get('context') and s.get('context')!=d['shots'][i-1].get('context') and s.get('kind')!='bridge':
            warnings.append({'code':'VD-19','path':f'/shots/{i}','message':'declared context change without bridge; human review required'})
    return d,warnings

def load(path):return validate(parse(path),path)[0]
