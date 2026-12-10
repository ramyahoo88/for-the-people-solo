/* Execute shipped app handlers in Node with a minimal DOM, not a browser.
   This checks bookkeeping only; it cannot establish layout or native UI behavior. */
'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),crypto=require('crypto');
const root=path.resolve(__dirname,'..'),htmlPath=path.join(root,'output/For_the_People_Dispatch_Helper.html');
const html=fs.readFileSync(htmlPath,'utf8'),script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const results=[];
function check(name,condition,detail=''){results.push({check:name,passed:!!condition,detail});if(!condition)throw Error(name+' '+detail);}
function same(a,b){return JSON.stringify(a)===JSON.stringify(b);}
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.value='';this.listeners={};this.disabled=false;this.files=[];this.classList={toggle(){}};this._text='';this.attributes={};}
 set textContent(text){this._text=String(text);this.children=[];}get textContent(){return this._text+this.children.map(x=>x.textContent||'').join('');}
 append(...items){this.children.push(...items);}replaceChildren(...items){this._text='';this.children=[...items];}
 addEventListener(name,callback){this.listeners[name]=callback;}click(){return this.listeners.click?.({preventDefault(){}});}
 setAttribute(name,value){this.attributes[name]=String(value);}getAttribute(name){return name in this.attributes?this.attributes[name]:null;}
}
function app(saved=null){
 const elements=new Map([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new Element('div')]));
 const storage=new Map(saved?[['ftp-house-divided-dispatch-v1',saved]]:[]);let lastBlob;
 const context={document:{getElementById:id=>elements.get(id),createElement:tag=>new Element(tag)},
  localStorage:{getItem:key=>storage.get(key)||null,setItem:(key,value)=>storage.set(key,value),removeItem:key=>storage.delete(key)},
  crypto:crypto.webcrypto,Uint32Array,Blob,URL:{createObjectURL:blob=>{lastBlob=blob;return 'blob:test';},revokeObjectURL(){}},
  setTimeout(){},window:{}};
 vm.createContext(context);vm.runInContext(script,context,{filename:htmlPath});
 return {api:context.window.DispatchHelper,elements,storage,blob:()=>lastBlob};
}
function refFirst(side,seed){
 const cards=JSON.parse(fs.readFileSync(path.join(root,'data/dispatch_decks.json'))).cards.filter(c=>c.side===side).map(c=>c.id);
 const mask=0xffffffffn;let x=(BigInt(seed)+0x9e3779b9n)&mask;x^=x>>16n;x=(x*0x7feb352dn)&mask;x^=x>>15n;x=(x*0x846ca68bn)&mask;x^=x>>16n;if(!x)x=0x6d2b79f5n;
 for(let i=23;i>0;i--){x^=(x<<13n)&mask;x^=x>>17n;x^=(x<<5n)&mask;x&=mask;const j=Math.floor(Number(x)/4294967296*(i+1));[cards[i],cards[j]]=[cards[j],cards[i]];}
 return cards.reverse();
}
async function main(){
 let a=app();check('app initializes with24 cards',a.api.getState().draw.length===24);
 a.elements.get('seed').value='0';a.elements.get('use-seed').click();check('zero seed supported',a.api.getState().seed===0);
 const first=[];for(let i=0;i<24;i++){a.elements.get('draw').click();first.push(a.api.getState().current);}
 check('seeded order matches independent BigInt shuffle',same(first,refFirst('USA',0)));
 const exhausted=a.api.getState();check('all24 cards drawn exactly once',new Set(first).size===24&&exhausted.draw.length===0&&exhausted.discard.length===23);
 const savedLocal=a.storage.get('ftp-house-divided-dispatch-v1');a=app(savedLocal);
 check('local reload preserves empty draw pile and random state',same(a.api.getState(),exhausted));
 a.elements.get('draw').click();const after=a.api.getState();check('25th reveal reshuffles full24',after.reshuffles===1&&after.draw.length===23&&after.discard.length===0&&after.draws===25);
 a.elements.get('undo').click();check('Undo restores full RNG/deck state',same(a.api.getState(),exhausted));
 a.elements.get('draw').click();check('repeat reveal after Undo is identical',same(a.api.getState(),after));
 a.elements.get('export').click();const exported=JSON.parse(await a.blob().text());check('export omits nested history',exported.schema===1&&same(exported.state,after)&&!('history' in exported));
 a.elements.get('side').value='CSA';a.elements.get('side').listeners.change();const csa=a.api.getState();check('side switch uses all24 matching cards',csa.side==='CSA'&&csa.draw.every(x=>x.startsWith('CSA-')));
 const importText=JSON.stringify(exported),file={size:Buffer.byteLength(importText),text:async()=>importText};await a.api.importFile(file);
 check('file Import restores exported state',same(a.api.getState(),after));a.elements.get('undo').click();check('Undo Import returns to previous faction',same(a.api.getState(),csa));
 for(let i=0;i<50;i++)await a.api.importFile(file);
 const stored=a.storage.get('ftp-house-divided-dispatch-v1');check('50 repeatedImports remain flat40-history',JSON.parse(stored).history.length===40&&stored.length<60000,stored.length+'characters');
 const before=a.api.getState(),broken=structuredClone(exported);broken.state.draw[0]=broken.state.draw[1];const badText=JSON.stringify(broken);await a.api.importFile({size:badText.length,text:async()=>badText});
 check('duplicate-card save rejected atomically',same(before,a.api.getState())&&a.elements.get('notice').textContent.startsWith('Could not load'));
 for(const mutate of [s=>s.side='CSA',s=>s.rng=0,s=>s.draws++,s=>s.objective='x'.repeat(181)]){
  const broken=structuredClone(after);mutate(broken);let rejected=false;try{a.api.validate(broken);}catch{rejected=true;}check('invalid state rejected '+String(mutate),rejected);
 }
 for(let n=1;n<=130;n++){a.api.showEvent(n);check('guidance renders#'+n,a.elements.get('lookup-result').textContent.startsWith('#'+n+' ·'));}
 a.api.showEvent(131);check('unknown event rejected',a.elements.get('lookup-result').textContent.includes('Enter a whole card number'));
 a.elements.get('objective').value='Nashville <script> & supplies';a.elements.get('save-objective').click();const note=a.api.getState();const reloaded=app(a.storage.get('ftp-house-divided-dispatch-v1'));
 check('objective note persists as text',same(note,reloaded.api.getState())&&reloaded.elements.get('objective').value==='Nashville <script> & supplies');
 const beforeBadSeed=reloaded.api.getState();reloaded.elements.get('seed').value='-1';reloaded.elements.get('use-seed').click();check('invalidseed does not reset active deck',same(beforeBadSeed,reloaded.api.getState()));
 const report={scope:'Actual shipped JavaScript handlers in minimal Node DOM; no native browser rendering, layout, file picker or download verification',runtime:process.version,artifact_sha256:crypto.createHash('sha256').update(html).digest('hex'),passed:results.filter(x=>x.passed).length,total:results.length,checks:results};
 const output=process.env.FTP_VERIFY_OUTPUT||path.join(root,'tmp/helper-checks');fs.mkdirSync(output,{recursive:true});
 fs.writeFileSync(path.join(output,'helper_dom_results.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify({passed:report.passed,total:report.total,artifact_sha256:report.artifact_sha256},null,2));
}
main().catch(error=>{console.error(error);process.exitCode=1;});
