"""E2-A: deterministic expansion of authored cognitive operations into ordinary cues."""
import copy
from network import expand_network, collect_emphasis
from attention import validate_attention
from contract import obj, arr, ident, string, num, need, validate as validate_v2


def expand_operation(s,p):
    op=s.pop('operation');need(type(op) is dict,'TYPE',p,'expected operation object')
    if op.get('kind') in ('compare','classify','generalize'):
        expand_advanced(s,op,p);return
    obj(op,p,('kind','whole','parts'),('start','spacing'))
    kind=op['kind'];need(type(kind) is str and kind in ('decompose','compose'),'OP_KIND',p,'unknown operation')
    start=op.get('start','sequential');need(type(start) is str and start in ('sequential','all') and (kind=='compose' or start=='sequential'),'OP_START',p,'invalid starting mode')
    spacing=op.get('spacing',36);num(spacing,12,80,p+'/spacing')
    def label(x,q):
        obj(x,q,('id','text'),('color','size'));ident(x['id'],q+'/id');string(x['text'],q+'/text');num(x.get('size',64),20,160,q+'/size');return copy.deepcopy(x)
    whole=label(op['whole'],p+'/whole');arr(op['parts'],p+'/parts');n=len(op['parts']);need(2<=n<=4,'OP_PARTS',p,'2–4 parts supported')
    parts=[label(x,p+'/parts/'+str(i)) for i,x in enumerate(op['parts'])];ids=[x['id'] for x in parts];w=whole['id'];need(len(set([w]+ids))==n+1,'DUPLICATE_ID',p,'whole and parts must be distinct')
    center=[180,320,1240,200];top=[180,95,1240,145];width=(1400-(n-1)*spacing)/n
    slots=[[round(100+(n-1-i)*(width+spacing),3),410,round(width,3),160] for i in range(n)]
    grouped=[[round(240+(n-1-i)*(1120/n),3),220,round(1120/n-12,3),140] for i in range(n)]
    def el(x,b,default):return {**x,'type':'text','box':b,'size':x.get('size',default)}
    s['elements']=[el(whole,center,100)]+[el(x,b,64) for x,b in zip(parts,slots)]
    cues=[]
    def cue(show,note,move=None,reason=None):
        c={'id':f'cue-{len(cues)+1:03d}','show':show.copy(),'note':note}
        if move:c.update(move=move,motion_reason=reason)
        cues.append(c)
    if kind=='decompose':
        cue([w],'قدّم المفهوم الكلي قبل تفكيكه.')
        move={w:{'box':top,'size':max(20,whole.get('size',100)*.72)}}
        cue([w],'مهّد للانتقال إلى مكونات المفهوم.',move,'إعادة تموضع الكل لإتاحة فضاء التحليل')
        for i,x in enumerate(parts):cue([w]+ids[:i+1],f"ناقش المكوّن: {x['text']}؛ لا تفترض أن القائمة شاملة.",move,'المحافظة على مرجع التحليل')
    else:
        if start=='all':cue(ids,'استحضر المكونات المعروضة سابقًا.')
        else:
            for i,x in enumerate(parts):cue(ids[:i+1],f"قدّم المكوّن: {x['text']}.")
        move={x:{'box':b} for x,b in zip(ids,grouped)}
        cue(ids,'وضّح كيفية اجتماع المكونات؛ لا تستنتج الكل قبل تبرير العلاقة.',move,'تنظيم المكونات في فضاء مشترك')
        move={**move,w:{'box':[180,520,1240,200]}}
        cue(ids+[w],'اكشف المفهوم المركب وناقش العلاقة بين المكونات.',move,'إظهار ناتج التركيب')
        cue([w],'أبقِ المفهوم المركب وحده بعد انتهاء وظيفة المكونات.',{w:{'box':center}},'التركيز على ناتج التركيب')
    s['cues']=cues


def expand_advanced(s,op,p):
    """E2-B: bounded, deterministic layouts; authored assertions, not inferred facts."""
    kind=op['kind'];elements=[];cues=[];ids=set()
    def label(x,q,b,default=60):
        obj(x,q,('id','text'),('size','color'));ident(x['id'],q+'/id');string(x['text'],q+'/text');num(x.get('size',default),20,160,q+'/size')
        need(x['id'] not in ids,'DUPLICATE_ID',q,x['id']);ids.add(x['id']);elements.append({**x,'type':'text','box':b,'size':x.get('size',default)});return x['id']
    def cue(show,note,move=None,reason=None):
        c={'id':f'cue-{len(cues)+1:03d}','show':list(show),'note':note}
        if move:c.update(move=copy.deepcopy(move),motion_reason=reason)
        cues.append(c)
    if kind=='compare':
        obj(op,p,('kind','basis','alternatives','dimensions'))
        b=label(op['basis'],p+'/basis',[100,55,1400,130],76)
        arr(op['alternatives'],p+'/alternatives');need(len(op['alternatives'])==2,'OP_COUNT',p,'exactly two alternatives')
        a=[label(x,p+'/alternatives',[850 if i==0 else 100,200,650,120],66) for i,x in enumerate(op['alternatives'])]
        arr(op['dimensions'],p+'/dimensions');need(1<=len(op['dimensions'])<=2,'OP_COUNT',p,'one or two dimensions')
        shown=[b];cue(shown,'ثبّت أساس المقارنة المشترك قبل البدائل.')
        for x in a:shown=shown+[x];cue(shown,'قدّم البديل دون إصدار حكم مسبق.')
        for i,row in enumerate(op['dimensions']):
            q=f'{p}/dimensions/{i}';obj(row,q,('label','values'));arr(row['values'],q+'/values');need(len(row['values'])==2,'OP_COUNT',q,'two values required')
            y=350+i*230;k=label(row['label'],q+'/label',[200,y,1200,85],44);shown=shown+[k];cue(shown,'أعلن وجه المقارنة.')
            for j,v in enumerate(row['values']):
                x=label(v,q+'/values',[850 if j==0 else 100,y+90,650,115],48);shown=shown+[x];cue(shown,'ناقش القيمة في ضوء أساس المقارنة.')
    elif kind=='classify':
        obj(op,p,('kind','criterion','groups','items'))
        c=label(op['criterion'],p+'/criterion',[100,55,1400,130],76)
        arr(op['groups'],p+'/groups');need(len(op['groups'])==2,'OP_COUNT',p,'exactly two groups')
        g=[label(x,p+'/groups',[850 if i==0 else 100,245,650,100],58) for i,x in enumerate(op['groups'])]
        arr(op['items'],p+'/items');n=len(op['items']);need(2<=n<=4,'OP_COUNT',p,'two to four items')
        items=[];counts={k:0 for k in g};dest={}
        for i,item in enumerate(op['items']):
            q=f'{p}/items/{i}';obj(item,q,('id','text','group'),('color','size'));target=item['group'];need(type(target) is str and target in counts,'OP_GROUP',q,'unknown group');counts[target]+=1;need(counts[target]<=2,'OP_COUNT',q,'at most two items per group')
            x=label({k:v for k,v in item.items() if k!='group'},q,[round(100+(n-1-i)*1400/n,3),735,round(1400/n-14,3),100],48);items.append(x);dest[x]={'box':[850 if target==g[0] else 100,365+(counts[target]-1)*155,650,125]}
        need(all(counts.values()),'OP_GROUP',p,'both groups need items')
        cue([c],'اطرح معيار التصنيف قبل عرض العناصر.');shown=[c]
        for x in items:shown=shown+[x];cue(shown,'قدّم عنصرًا للنقاش.')
        for x in g:shown=shown+[x];cue(shown,'أعلن المجموعة.')
        moves={}
        for x in items:moves[x]=dest[x];cue(shown,'صنّف العنصر وفق المعيار؛ التعيين من المؤلف.',moves,'انتقال العنصر إلى مجموعته')
    else:
        obj(op,p,('kind','question','examples','shared','conclusion','basis_note'))
        string(op['basis_note'],p+'/basis_note');q=label(op['question'],p+'/question',[100,50,1400,135],76)
        arr(op['examples'],p+'/examples');n=len(op['examples']);need(2<=n<=4,'OP_COUNT',p,'two to four examples')
        ex=[label(x,p+'/examples',[round(100+(n-1-i)*1400/n,3),235,round(1400/n-14,3),150],54) for i,x in enumerate(op['examples'])]
        arr(op['shared'],p+'/shared');m=len(op['shared']);need(1<=m<=3,'OP_COUNT',p,'one to three shared features')
        sh=[label(x,p+'/shared',[round(100+(m-1-i)*1400/m,3),490,round(1400/m-14,3),130],60) for i,x in enumerate(op['shared'])]
        f=label(op['conclusion'],p+'/conclusion',[100,680,1400,130],56)
        shown=[q];cue(shown,'اطرح سؤال المشترك.')
        for x in ex:shown=shown+[x];cue(shown,'قدّم مثالًا؛ لا تدّعِ تمثيل جميع الحالات.')
        for x in sh:shown=shown+[x];cue(shown,'استخرج الخاصية المشتركة المصرح بها. '+op['basis_note'])
        moves={x:{'box':[round(100+(m-1-i)*1400/m,3),325,round(1400/m-14,3),160]} for i,x in enumerate(sh)}
        cue([q]+sh,'استبعد التفاصيل الخاصة بعد مناقشة المشترك.',moves,'عزل المشترك من الأمثلة')
        cue(sh+[f],'قدّم خلاصة مقيدة بالأمثلة. '+op['basis_note'],moves,'تركيز على المشترك والخلاصة')
    s['elements']=elements;s['cues']=cues

def compile_deck(raw,path):
    if type(raw) is not dict or raw.get('schema')!=3 or type(raw.get('schema')) is not int:
        return validate_v2(raw,path)
    from composition import expand_composition,insert_attention,verify_route_checks
    composed='composition' in raw
    d=expand_composition(raw) if composed else copy.deepcopy(raw);navigation=d.pop('navigation',None);has_navigation='navigation' in raw;d['schema']=2;arr(d.get('shots'),'/shots'); links={};routes={};emphases={}
    for i,s in enumerate(d['shots']):
        p=f'/shots/{i}';need(type(s) is dict,'TYPE',p,'expected shot object')
        if 'continuity' in s:links[i]=s.pop('continuity')
        has_attention_steps='attention_steps' in s;attention_steps=s.pop('attention_steps',None)
        if 'operation' in s:
            need('elements' not in s and 'cues' not in s,'OP_CONFLICT',p,'operation generates elements and cues; do not mix')
            if isinstance(s['operation'],dict) and s['operation'].get('kind')=='network':
                routes[i]=expand_network(s,s.pop('operation'),p+'/operation')
            else:expand_operation(s,p+'/operation')
        if has_attention_steps:insert_attention(s,attention_steps,p+'/attention_steps')
        emphases[i]=collect_emphasis(s,p)
    compiled,warnings=validate_v2(d,path)
    for i,rs in routes.items():
        for e in compiled['shots'][i]['elements']:
            if e['id'] in rs:e['route']=rs[e['id']]
    for i,es in emphases.items():
        for j,em in es.items():compiled['shots'][i]['cues'][j]['emphasis']=em
    for i,shot in enumerate(compiled['shots']):
        for j,cue in enumerate(shot['cues']):
            if cue.get('emphasis'):validate_attention(shot,cue,shot['cues'][j-1],f'/shots/{i}/cues/{j}/emphasis')
    for i,pairs in links.items():
        p=f'/shots/{i}/continuity';need(i>0,'CONTINUITY',p,'first shot has no predecessor');arr(pairs,p)
        a,b=compiled['shots'][i-1:i+1];old={e['id']:e for e in a['elements']};new={e['id']:e for e in b['elements']};seen_a=set();seen_b=set()
        for j,pair in enumerate(pairs):
            q=f'{p}/{j}';obj(pair,q,('from','to'));x,y=pair['from'],pair['to'];ident(x,q);ident(y,q)
            need(x in old and y in new and x not in seen_a and y not in seen_b,'CONTINUITY',q,'unique endpoints in adjacent shots required');seen_a.add(x);seen_b.add(y)
            need(x in a['cues'][-1]['show'] and y in b['cues'][0]['show'],'CONTINUITY',q,'both boundary elements must be visible')
            # Limit to identical text identity or identical image asset. Arrow morphing is not supported.
            def signature(e):return (e['type'],e.get('text'),e.get('data'),e.get('alt'),e.get('color','ink'),e.get('weight',700))
            need(old[x]['type'] in ('text','image') and signature(old[x])==signature(new[y]),'CONTINUITY',q,'same text/image identity, color and weight required')
        b['continuity']=pairs
    compiled['schema']=3
    if has_navigation:
        from navigation import compile_navigation
        compiled['navigation']=compile_navigation(navigation,compiled)
    if composed and has_navigation:verify_route_checks(compiled)
    return compiled,warnings
