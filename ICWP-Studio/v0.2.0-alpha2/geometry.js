/* E3-B1: physical coordinates, independent of UI direction or AI provider. */
'use strict';
(function(root){
 const W=1600,H=900, clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
 function valid(box){return Array.isArray(box)&&box.length===4&&box.every(Number.isInteger)&&box[0]>=0&&box[1]>=0&&box[2]>0&&box[3]>0&&box[0]+box[2]<=W&&box[1]+box[3]<=H;}
 function transform(box,mode,dx,dy){
  if(!valid(box)||!Number.isFinite(dx)||!Number.isFinite(dy)||!['move','nw','ne','sw','se'].includes(mode))throw Error('Invalid geometry');
  let [x,y,w,h]=box;dx=Math.round(dx);dy=Math.round(dy);
  if(mode==='move')return [clamp(x+dx,0,W-w),clamp(y+dy,0,H-h),w,h];
  let r=x+w,b=y+h;
  if(mode.includes('w'))x=clamp(x+dx,0,r-1);else r=clamp(r+dx,x+1,W);
  if(mode.includes('n'))y=clamp(y+dy,0,b-1);else b=clamp(b+dy,y+1,H);
  return [x,y,r-x,b-y];
 }
 function setBox(deck,shotId,elementId,box){
  if(!valid(box))throw Error('Invalid geometry');
  const s=deck.shots.find(s=>s.id===shotId), e=s?.elements.find(e=>e.id===elementId);
  if(!e||e.type!=='text')throw Error('Unsupported or missing element');
  e.box=box.slice();return deck;
 }
 // Anchors refer to the geometric box, not the glyph baseline.
 function anchors(box,axis){const i=axis==='x'?0:1;return [box[i],box[i]+box[i+2]/2,box[i]+box[i+2]];}
 function align(box,reference,axis,anchor){
  if(!valid(box)||!valid(reference)||!['x','y'].includes(axis)||![0,1,2].includes(anchor))throw Error('Invalid alignment');
  const i=axis==='x'?0:1, result=box.slice();result[i]=Math.round(box[i]+anchors(reference,axis)[anchor]-anchors(box,axis)[anchor]);
  if(!valid(result))throw Error('Alignment exceeds stage bounds');return result;
 }
 function matches(box,references,axis,tolerance){
  if(!valid(box)||!['x','y'].includes(axis)||!Number.isFinite(tolerance)||tolerance<0)throw Error('Invalid guides');
  const i=axis==='x'?0:1,max=(i===0?W:H)-box[i+2], candidates=[];
  for(const ref of references){if(!valid(ref.box))throw Error('Invalid reference');for(const [a,v] of anchors(box,axis).entries())for(const [b,target] of anchors(ref.box,axis).entries()){
   const delta=target-v, pos=Math.round(box[i]+delta);if(Math.abs(delta)<=tolerance&&pos>=0&&pos<=max)candidates.push({axis,value:target,delta,pos,source:ref.id,a,b});
  }}return candidates.sort((a,b)=>Math.abs(a.delta)-Math.abs(b.delta));
 }
 function snap(box,references,tolX,tolY){const result=box.slice();for(const [i,axis,tol] of [[0,'x',tolX],[1,'y',tolY]]){const m=matches(result,references,axis,tol)[0];if(m)result[i]=m.pos;}return result;}
 const api=Object.freeze({W,H,valid,transform,setBox,anchors,align,matches,snap});
 if(typeof module==='object'&&module.exports)module.exports=api;else root.ICWPGeometry=api;
})(globalThis);
