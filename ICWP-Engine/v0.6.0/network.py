"""E2-C: bounded authored network, reveal order, and deliberate emphasis."""
import math,copy
from contract import obj,arr,ident,string,num,box,need


def expand_network(s,op,p):
    obj(op,p,('kind','nodes','edges'),('emphasis',))
    arr(op['nodes'],p+'/nodes');arr(op['edges'],p+'/edges')
    need(2<=len(op['nodes'])<=6 and 1<=len(op['edges'])<=8,'NETWORK_COUNT',p,'2–6 nodes, 1–8 edges')
    nodes={};edges={};elements=[];routes={};cues=[];shown=[]
    for i,n in enumerate(op['nodes']):
        q=f'{p}/nodes/{i}';obj(n,q,('id','text','box'),('size','color'));ident(n['id'],q);string(n['text'],q);box(n['box'],q);need(n['id'] not in nodes,'DUPLICATE_ID',q,n['id']);nodes[n['id']]=n;elements.append({**n,'type':'text'})
    def endpoint(b,other):
        x,y,w,h=b;cx,cy=x+w/2,y+h/2;dx,dy=other[0]-cx,other[1]-cy
        need(dx or dy,'NETWORK_GEOMETRY',p,'coincident endpoint');t=min(w/2/abs(dx) if dx else math.inf,h/2/abs(dy) if dy else math.inf)
        return [cx+dx*t,cy+dy*t]
    def center(b):return [b[0]+b[2]/2,b[1]+b[3]/2]
    for i,e in enumerate(op['edges']):
        q=f'{p}/edges/{i}';obj(e,q,('id','from','to'),('feedback','via','color'));ident(e['id'],q);ident(e['from'],q);ident(e['to'],q);a,b=e['from'],e['to'];need(a in nodes and b in nodes and a!=b,'NETWORK_ENDPOINT',q,'distinct known nodes required');need(e['id'] not in nodes and e['id'] not in edges,'DUPLICATE_ID',q,e['id']);need(type(e.get('feedback',False)) is bool,'TYPE',q,'feedback boolean');via=e.get('via',[]);arr(via,q+'/via',False);need(len(via)<=4,'NETWORK_ROUTE',q,'maximum four waypoints')
        for xy in via:
            arr(xy,q);need(len(xy)==2,'NETWORK_ROUTE',q,'point pair');num(xy[0],20,1580,q);num(xy[1],20,880,q)
        pts=[endpoint(nodes[a]['box'],via[0] if via else center(nodes[b]['box'])),*via,endpoint(nodes[b]['box'],via[-1] if via else center(nodes[a]['box']))]
        need(all(math.dist(x,y)>=20 for x,y in zip(pts,pts[1:])),'NETWORK_ROUTE',q,'segments must be at least 20px')
        # Route stays outside node interiors, including unrelated nodes. Segment/rectangle clipping.
        def crosses(x,y,r):
            lo,hi=0.,1.;rx,ry,rw,rh=r
            for start,delta,mn,mx in [(x[0],y[0]-x[0],rx+2,rx+rw-2),(x[1],y[1]-x[1],ry+2,ry+rh-2)]:
                if not delta:
                    if not mn<start<mx:return False
                else:
                    aa,bb=sorted(((mn-start)/delta,(mx-start)/delta));lo=max(lo,aa);hi=min(hi,bb)
            return lo<hi
        need(not any(crosses(x,y,n['box']) for x,y in zip(pts,pts[1:]) for n in nodes.values()),'NETWORK_ROUTE',q,'route crosses a node interior')
        l=max(0,min(x[0] for x in pts)-18);t=max(0,min(x[1] for x in pts)-18);r=min(1600,max(x[0] for x in pts)+18);bot=min(900,max(x[1] for x in pts)+18)
        routes[e['id']]=[[round(x-l,3),round(y-t,3)] for x,y in pts];edges[e['id']]=e;elements.append({'id':e['id'],'type':'arrow','box':[l,t,r-l,bot-t],'color':e.get('color','accent'),'relation':{'from':a,'to':b,'feedback':e.get('feedback',False)}})
    def cue(note,em=None):
        c={'id':f'cue-{len(cues)+1:03d}','show':shown.copy(),'note':note}
        if em:c['emphasis']=copy.deepcopy(em)
        cues.append(c)
    pending=list(nodes);forward={k:e for k,e in edges.items() if not e.get('feedback')}
    while pending:
        ready=next((k for k in pending if all(e['from'] in shown for e in forward.values() if e['to']==k)),None)
        need(ready is not None,'NETWORK_CYCLE',p,'forward relations must be acyclic; mark return links feedback')
        for k,e in forward.items():
            if e['to']==ready:shown.append(k);cue('اشرح العلاقة قبل ظهور وجهتها؛ العلاقة محددة من المؤلف.')
        shown.append(ready);cue('ناقش الفكرة: '+nodes[ready]['text']);pending.remove(ready)
    for k,e in edges.items():
        if e.get('feedback'):shown.append(k);cue('أظهر العلاقة الراجعة بعد ظهور طرفيها؛ لا تفترض تحقق النتيجة.')
    arr(op.get('emphasis',[]),p+'/emphasis',False)
    for em in op.get('emphasis',[]):
        need(type(em) is dict and bool(em),'TYPE',p+'/emphasis','expected nonempty emphasis object');cue('وجّه الانتباه إلى العناصر المحددة دون كشف فكرة جديدة.',em)
    if op.get('emphasis') and op['emphasis'][-1].get('mode')!='reset':cue('أعد المشهد إلى توازنه البصري.')
    s['elements']=elements;s['cues']=cues
    return routes


def collect_emphasis(s,p):
    out={};prev=None
    arr(s.get('cues'),p+'/cues')
    for i,c in enumerate(s['cues']):
        q=f'{p}/cues/{i}/emphasis'
        need(type(c) is dict,'TYPE',q,'expected cue')
        if 'emphasis' in c:
            em=c.pop('emphasis');obj(em,q,('mode','targets','reason'),('factor',));need(em['mode'] in ('focus','confirm','spotlight','path','zoom','reset') if type(em['mode']) is str else False,'EMPHASIS_MODE',q,'unknown emphasis mode');arr(em['targets'],q+'/targets',em['mode']!='reset');string(em['reason'],q+'/reason')
            need(('factor' in em)==(em['mode']=='zoom'),'ATTENTION_ZOOM',q,'factor required only for zoom')
            if em['mode']=='zoom':num(em['factor'],1.05,1.5,q+'/factor');need(len(em['targets'])==1,'ATTENTION_ZOOM',q,'one target required')
            if em['mode']=='reset':need(not em['targets'],'ATTENTION_RESET',q,'reset has no targets')
            for k in em['targets']:ident(k,q)
            need(len(set(em['targets']))==len(em['targets']),'EMPHASIS_TARGET',q,'duplicate targets');need(type(c.get('show')) is list and prev is not None and c['show']==prev and all(k in c['show'] for k in em['targets']),'EMPHASIS_TARGET',q,'emphasis requires unchanged visibility and already shown targets');out[i]=em
        prev=c.get('show')
    return out
