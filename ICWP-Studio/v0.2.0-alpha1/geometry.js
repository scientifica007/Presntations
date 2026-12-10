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
 const api=Object.freeze({W,H,valid,transform,setBox});
 if(typeof module==='object'&&module.exports)module.exports=api;else root.ICWPGeometry=api;
})(globalThis);
