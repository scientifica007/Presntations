"""Optional forward-only shot routing. Runtime history is independent of declared order."""
from contract import obj,arr,ident,string,need

def compile_navigation(raw,deck):
    p='/navigation';obj(raw,p,('routes',));arr(raw['routes'],p+'/routes')
    shots=deck['shots'];ids={s['id']:i for i,s in enumerate(shots)};routes={}
    for i,r in enumerate(raw['routes']):
        q=f'{p}/routes/{i}';obj(r,q,('from','choices'));src=r['from'];ident(src,q+'/from')
        need(src in ids and ids[src]<len(shots)-1 and src not in routes,'NAV_SOURCE',q,'unique nonterminal source required')
        arr(r['choices'],q+'/choices');need(1<=len(r['choices'])<=4,'NAV_COUNT',q,'one to four choices')
        dests=set();labels=set()
        for j,c in enumerate(r['choices']):
            z=f'{q}/choices/{j}';obj(c,z,('label','to'));string(c['label'],z+'/label');ident(c['to'],z+'/to')
            need(c['to'] in ids and ids[c['to']]>ids[src],'NAV_TARGET',z,'target must be a later shot')
            need(c['to'] not in dests and c['label'].strip() not in labels,'NAV_DUPLICATE',z,'distinct destinations and labels required')
            need(len(c['label'])<=80,'NAV_LABEL',z,'label exceeds 80 characters')
            dests.add(c['to']);labels.add(c['label'].strip())
        routes[src]=r['choices']
    reachable={shots[0]['id']}
    for i,s in enumerate(shots[:-1]):
        if s['id'] in reachable:reachable.update(c['to'] for c in routes.get(s['id'],[{'to':shots[i+1]['id']}]))
    need(len(reachable)==len(shots),'NAV_UNREACHABLE',p,'all shots must be reachable from entry')
    need(any(len(c)>1 for c in routes.values()),'NAV_FORK',p,'at least one explicit fork required')
    return routes
