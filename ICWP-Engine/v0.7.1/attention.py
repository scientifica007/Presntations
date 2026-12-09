"""Validate bounded, authored attention operations on compiled cue geometry."""
from contract import need

def validate_attention(shot, cue, prev, path):
    em=cue.get('emphasis')
    if not em or em['mode'] in ('focus','confirm'):return
    mode=em['mode'];targets=em['targets'];elements={e['id']:e for e in shot['elements']}
    need(cue.get('move',{})==prev.get('move',{}),'ATTENTION_GEOMETRY',path,'attention cue must preserve authored geometry')
    def bounds(k):return cue.get('move',{}).get(k,{}).get('box',elements[k]['box'])
    if mode=='reset':
        need(bool(prev.get('emphasis')) and prev['emphasis']['mode']!='reset','ATTENTION_RESET',path,'reset requires a preceding emphasis')
    elif mode=='path':
        need(len(targets)>=3 and len(targets)%2==1,'ATTENTION_PATH',path,'ordered node, arrow, node sequence required')
        for i in range(0,len(targets)-2,2):
            a,e,b=targets[i:i+3];r=elements[e].get('relation',{})
            need(elements[a]['type']!='arrow' and elements[b]['type']!='arrow' and elements[e]['type']=='arrow' and r.get('from')==a and r.get('to')==b,'ATTENTION_PATH',path,'path must follow declared directed relations')
    elif mode=='spotlight':
        rs=[bounds(k) for k in targets];l=max(0,min(r[0] for r in rs)-18);t=max(0,min(r[1] for r in rs)-18);r=min(1600,max(a+w for a,b,w,h in rs)+18);b=min(900,max(b+h for a,b,w,h in rs)+18)
        em['region']=[l,t,r-l,b-t]
    elif mode=='zoom':
        k=targets[0];need(elements[k]['type'] in ('text','image'),'ATTENTION_ZOOM',path,'only text or image can be enlarged');x,y,w,h=bounds(k);f=em['factor'];l=x-(f-1)*w/2;t=y-(f-1)*h/2;r=l+w*f;b=t+h*f
        need(l>=0 and t>=0 and r<=1600 and b<=900,'ATTENTION_ZOOM',path,'enlargement exceeds canvas')
        for other in cue['show']:
            if other==k:continue
            a,c,ow,oh=bounds(other)
            need(not(l<a+ow and r>a and t<c+oh and b>c),'ATTENTION_ZOOM',path,'enlargement intersects another visible bounding box')
