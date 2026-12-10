/* Execute the actual helper script in a minimal Node DOM.
   Objective bookkeeping only; no real-browser or board-rule claims.
   Optional argv[2] is an independently built helper path. */
'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),crypto=require('crypto');
const root=path.resolve(__dirname,'..');
const htmlPath=process.argv[2]||path.join(root,'output/For_the_People_Dispatch_Helper.html');
const html=fs.readFileSync(htmlPath,'utf8'),script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const checks=[];
function check(name,ok){checks.push({name,passed:!!ok});if(!ok)throw Error(name);}
function same(a,b){return JSON.stringify(a)===JSON.stringify(b);}
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.listeners={};this.disabled=false;this.files=[];this.classList={toggle(){}};this._text='';this.attributes={};}
 set textContent(t){this._text=String(t);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent||'').join('');}
 append(...x){this.children.push(...x);}replaceChildren(...x){this._text='';this.children=[...x];}
 addEventListener(n,f){this.listeners[n]=f;}click(){return this.listeners.click?.({preventDefault(){}});}
 setAttribute(n,v){this.attributes[n]=String(v);}getAttribute(n){return n in this.attributes?this.attributes[n]:null;}
}
function app(saved=null){
 const elements=new Map([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new Element('div')]));
 const storage=new Map(saved?[['ftp-house-divided-dispatch-v1',saved]]:[]);let blob;
 const context={document:{getElementById:id=>elements.get(id),createElement:tag=>new Element(tag)},localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},crypto:crypto.webcrypto,Uint32Array,Blob,URL:{createObjectURL:b=>{blob=b;return 'blob:test';},revokeObjectURL(){}},setTimeout(){},window:{}};
 vm.createContext(context);vm.runInContext(script,context,{filename:htmlPath});
 return {api:context.window.DispatchHelper,elements,storage,blob:()=>blob};
}
function click(a,id){a.elements.get(id).click();}
function note(a,t){a.elements.get('objective').value=t;}
async function importState(a,state){const text=JSON.stringify({schema:1,state});await a.api.importFile({size:Buffer.byteLength(text),text:async()=>text});}
async function main(){
 let a=app();const fresh=a.api.getState();
 check('fresh objective clock is unknown',fresh.objectivePlays===null&&fresh.objective==='');
 check('complete button disabled without active clock',a.elements.get('complete-objective-play').disabled);
 const history0=a.api.getHistory().length;click(a,'start-objective');
 check('empty objective cannot start or add history',same(fresh,a.api.getState())&&a.api.getHistory().length===history0);
 note(a,'Nashville');click(a,'save-objective');
 check('legacy Save note remains untracked',a.api.getState().objective==='Nashville'&&a.api.getState().objectivePlays===null);
 const noteState=a.api.getState();click(a,'start-objective');const start=a.api.getState();
 check('explicit start sets two plays without revealing',start.objectivePlays===2&&start.draws===noteState.draws&&same(start.draw,noteState.draw));
 check('complete button enabled and visible two-play status',!a.elements.get('complete-objective-play').disabled&&a.elements.get('objective-status').textContent.startsWith('2 normal'));
 const startHistory=a.api.getHistory().length;click(a,'start-objective');
 check('same active start is idempotent',same(start,a.api.getState())&&a.api.getHistory().length===startHistory);
 click(a,'complete-objective-play');const one=a.api.getState();
 check('selection play completion leaves one',one.objectivePlays===1&&one.objective==='Nashville'&&one.draws===start.draws);
 const h=a.api.getHistory().length;click(a,'start-objective');check('active one-play objective cannot be rearmed',same(one,a.api.getState())&&a.api.getHistory().length===h);
 const oneHistory=a.api.getHistory().length;click(a,'save-objective');
 check('same note save cannot reset clock or add history',same(one,a.api.getState())&&a.api.getHistory().length===oneHistory);
 click(a,'draw');check('Dispatch reveal does not count normal plays',a.api.getState().objectivePlays===1);
 click(a,'undo');check('Undo reveal restores objective and deck',same(one,a.api.getState()));
 click(a,'complete-objective-play');const expired=a.api.getState();
 check('second completion expires at zero',expired.objectivePlays===0&&expired.objective==='Nashville');
 check('expired clock is disabled with reselect instruction',a.elements.get('complete-objective-play').disabled&&a.elements.get('objective-status').textContent.includes('expired')&&a.elements.get('objective-status').textContent.includes('reselect'));
 const expiredHistory=a.api.getHistory().length;for(let i=0;i<5;i++)click(a,'complete-objective-play');
 check('expired completion saturates without adding history',same(expired,a.api.getState())&&a.api.getHistory().length===expiredHistory);
 click(a,'undo');check('Undo completion restores one',same(one,a.api.getState()));
 click(a,'export');const exported=JSON.parse(await a.blob().text());
 check('export includes remaining clock without history',same(exported.state,one)&&!('history' in exported));
 const reloaded=app(a.storage.get('ftp-house-divided-dispatch-v1'));
 check('local reload preserves clock and history',same(reloaded.api.getState(),one)&&reloaded.api.getHistory().length===a.api.getHistory().length);
 note(a,'Richmond');click(a,'save-objective');
 check('rewording a live note keeps its counter (no fresh two plays)',a.api.getState().objective==='Richmond'&&a.api.getState().objectivePlays===1);
 const live=a.api.getHistory().length;click(a,'start-objective');
 check('a live counter cannot be restarted under a new name',a.api.getState().objectivePlays===1&&a.api.getHistory().length===live);
 await importState(a,one);check('file import restores remaining clock',same(a.api.getState(),one));
 click(a,'undo');check('Undo import restores prior objective',a.api.getState().objective==='Richmond'&&a.api.getState().objectivePlays===1);
 await importState(a,expired);note(a,'Nashville');click(a,'start-objective');
 check('explicit restart of expired objective begins two',a.api.getState().objectivePlays===2);
 note(a,'');click(a,'save-objective');
 check('clearing note clears active clock',a.api.getState().objective===''&&a.api.getState().objectivePlays===null);
 note(a,'Atlanta');click(a,'start-objective');a.elements.get('seed').value='123';click(a,'use-seed');
 check('new deck clears objective and counter',a.api.getState().objective===''&&a.api.getState().objectivePlays===null);
 click(a,'undo');check('Undo new deck restores active objective',a.api.getState().objective==='Atlanta'&&a.api.getState().objectivePlays===2);
 const old=structuredClone(one);delete old.objectivePlays;
 await importState(a,old);check('old schema1 file migrates clock as unknown',a.api.getState().objective==='Nashville'&&a.api.getState().objectivePlays===null);
 const oldHistory=structuredClone(start);delete oldHistory.objectivePlays;
 const oldLocal=app(JSON.stringify({schema:1,state:old,history:[oldHistory]}));
 check('old schema1 local state and history migrate',oldLocal.api.getState().objectivePlays===null&&oldLocal.api.getHistory()[0].objectivePlays===null);
 click(oldLocal,'undo');check('Undo migrated historical state remains unknown',oldLocal.api.getState().objectivePlays===null&&oldLocal.api.getState().objective==='Nashville');
 for(const value of [-1,3,1.5,'1',false,{}]){
  const bad=structuredClone(one);bad.objectivePlays=value;let rejected=false;try{a.api.validate(bad);}catch{rejected=true;}check('reject invalid clock '+JSON.stringify(value),rejected);
 }
 for(const count of [0,1,2]){
  const bad=structuredClone(one);bad.objective='   ';bad.objectivePlays=count;let rejected=false;try{a.api.validate(bad);}catch{rejected=true;}check('reject empty objective with clock '+count,rejected);
 }
 const beforeBad=a.api.getState(),bad=structuredClone(one);bad.objectivePlays=9;await importState(a,bad);
 check('invalid clock import is atomic',same(beforeBad,a.api.getState())&&a.elements.get('notice').textContent.startsWith('Could not load'));
 console.log(JSON.stringify({scope:'Actual helper objective-clock handlers in minimal Node DOM; not browser rendering or physical play',artifact_sha256:crypto.createHash('sha256').update(html).digest('hex'),passed:checks.length,total:checks.length,checks},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
