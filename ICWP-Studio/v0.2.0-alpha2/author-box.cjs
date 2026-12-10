#!/usr/bin/env node
/* Local AI-compatible command. Input remains untouched, output must be new. */
const fs=require('node:fs'),G=require('./geometry.js');
try{
 const [input,output,shot,element,...coords]=process.argv.slice(2);
 if(!input||!output||!shot||!element||coords.length!==4||coords.some(x=>!/^\d+$/.test(x)))throw Error('Usage: node author-box.cjs INPUT.json OUTPUT.json SHOT_ID ELEMENT_ID X Y W H');
 const deck=JSON.parse(fs.readFileSync(input,'utf8'));
 if(deck.schema!==2||!Array.isArray(deck.shots))throw Error('This alpha supports Schema 2 linear text projects only; validate with Studio and the frozen compiler.');
 G.setBox(deck,shot,element,coords.map(Number));
 fs.writeFileSync(output,JSON.stringify(deck,null,2)+'\n',{encoding:'utf8',flag:'wx'});
 console.log('Wrote new JSON; full contract validation remains required.');
}catch(e){console.error(e.message);process.exitCode=2;}
