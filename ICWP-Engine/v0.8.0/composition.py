"""E2-D2-B: bounded reusable sequences and explicit attention at operation boundaries."""
import copy
from contract import obj,arr,ident,string,need


def expand_composition(raw):
    d=copy.deepcopy(raw); p='/composition'
    need('shots' not in d,'COMPOSITION_CONFLICT',p,'use shots or composition, not both')
    c=d.pop('composition');obj(c,p,('library','sequence'))
    lib=c['library'];need(type(lib) is dict and 1<=len(lib)<=32,'COMPOSITION_COUNT',p,'1–32 templates required')
    arr(c['sequence'],p+'/sequence');need(len(c['sequence'])<=64,'COMPOSITION_COUNT',p,'maximum 64 instances')
    templates={}
    for name,t in lib.items():
        q=p+'/library/'+name;ident(name,q);obj(t,q,('params','shots'),('checks',));arr(t['params'],q+'/params',False)
        for k in t['params']:ident(k,q+'/params')
        need(len(set(t['params']))==len(t['params']),'COMPOSITION_PARAM',q,'duplicate parameter')
        arr(t['shots'],q+'/shots');need(len(t['shots'])<=32,'COMPOSITION_COUNT',q,'maximum 32 shots per template')
        ids=[];used=set()
        for s in t['shots']:
            need(type(s) is dict,'TYPE',q,'expected shot');ident(s.get('id'),q+'/id');ids.append(s['id'])
        need(len(set(ids))==len(ids),'DUPLICATE_ID',q,'duplicate local shot id')
        need('continuity' not in t['shots'][0],'COMPOSITION_LINK',q,'first template shot cannot declare continuity; use entry on instance')
        arr(t.get('checks',[]),q+'/checks',False)
        def scan(x):
            if type(x) is dict:
                if '$param' in x:
                    obj(x,q,('$param',));ident(x['$param'],q);need(x['$param'] in t['params'],'COMPOSITION_PARAM',q,'undeclared parameter');used.add(x['$param'])
                else:
                    for v in x.values():scan(v)
            elif type(x) is list:
                for v in x:scan(v)
        scan(t['shots']);scan(t.get('checks',[]));need(used==set(t['params']),'COMPOSITION_PARAM',q,'unused parameter')
        templates[name]=(t,ids)
    d['shots']=[];checks=[];instances=set();used_templates=set()
    for i,s in enumerate(c['sequence']):
        q=f'{p}/sequence/{i}';obj(s,q,('id','use','args'),('entry',));ident(s['id'],q);ident(s['use'],q)
        need(s['id'] not in instances,'DUPLICATE_ID',q,'duplicate instance');instances.add(s['id']);need(s['use'] in templates,'COMPOSITION_TEMPLATE',q,'unknown template');used_templates.add(s['use']);t,ids=templates[s['use']]
        args=s['args'];obj(args,q+'/args',t['params']);
        for v in args.values():string(v,q+'/args')
        def bind(x):
            if type(x) is dict:
                if '$param' in x:return args[x['$param']]
                return {k:bind(v) for k,v in x.items()}
            if type(x) is list:return [bind(v) for v in x]
            return x
        names={k:s['id']+'--'+k for k in ids}
        for x in names.values():ident(x,q+'/expanded-id')
        block=bind(t['shots'])
        for sh in block:sh['id']=names[sh['id']]
        if 'entry' in s:
            need(i>0,'COMPOSITION_LINK',q,'first instance has no predecessor');arr(s['entry'],q+'/entry');block[0]['continuity']=copy.deepcopy(s['entry'])
        for ck in bind(t.get('checks',[])):
            obj(ck,q+'/checks',('rule','before','after'))
            for side in ('before','after'):
                string(ck[side],q+'/checks');head,sep,tail=ck[side].partition('/');need(head in names,'COMPOSITION_CHECK',q,'local check must reference a local shot');ck[side]=names[head]+sep+tail
            checks.append(ck)
        d['shots'].extend(block);need(len(d['shots'])<=256,'COMPOSITION_COUNT',q,'maximum 256 expanded shots')
    need(used_templates==set(lib),'COMPOSITION_TEMPLATE',p,'unused template')
    arr(d.get('checks',[]),'/checks',False);d['checks']=checks+d.get('checks',[])
    return d


def insert_attention(shot,steps,p):
    """Insert independent manual cues after original cue IDs, copying the entire authored state."""
    arr(steps,p);need(len(steps)<=64,'COMPOSITION_COUNT',p,'maximum 64 attention steps');arr(shot.get('cues'),p+'/cues')
    ids=set();by={}
    for c in shot['cues']:
        need(type(c) is dict,'TYPE',p,'expected cue');ident(c.get('id'),p);need(c['id'] not in ids,'DUPLICATE_ID',p,'duplicate cue');ids.add(c['id'])
    originals=ids.copy()
    for i,a in enumerate(steps):
        q=f'{p}/{i}';obj(a,q,('after','id','emphasis','note'));ident(a['after'],q);ident(a['id'],q);string(a['note'],q)
        need(a['after'] in originals,'COMPOSITION_ANCHOR',q,'anchor must be an original cue ID');need(a['id'] not in ids,'DUPLICATE_ID',q,'duplicate cue');ids.add(a['id']);by.setdefault(a['after'],[]).append(a)
    out=[]
    for c in shot['cues']:
        out.append(c)
        for a in by.get(c['id'],[]):
            n=copy.deepcopy(c);n.update(id=a['id'],note=a['note'],emphasis=copy.deepcopy(a['emphasis']));out.append(n)
    shot['cues']=out


def verify_route_checks(deck):
    """Declared cross-shot prerequisites must hold on every entry-to-target route."""
    shots=deck['shots'];routes=deck.get('navigation',{});pred={s['id']:[] for s in shots}
    for i,s in enumerate(shots[:-1]):
        for c in routes.get(s['id'],[{'to':shots[i+1]['id']}]):pred[c['to']].append(s['id'])
    dom={}
    for s in shots:
        k=s['id'];ps=pred[k];dom[k]={k}|(set.intersection(*(dom[x] for x in ps)) if ps else set())
    for i,c in enumerate(deck.get('checks',[])):
        a,b=(c[k].split('/')[0] for k in ('before','after'))
        need(a in dom[b],'COMPOSITION_ROUTE_CHECK',f'/checks/{i}','prerequisite can be bypassed by a route')
        if c['rule'] in ('VD-06','VD-19'):need(pred[b]==[a],'COMPOSITION_ROUTE_CHECK',f'/checks/{i}','bridge must be immediate on every route')
