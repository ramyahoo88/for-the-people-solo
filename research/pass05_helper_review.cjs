/* Independent narrow transition checks against actual generated HTML.
   Minimal DOM only, not browser, native storage or file-interface coverage. */
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const file=process.argv[2];if(!file)throw Error('Pass actual helper HTML path');
const html=fs.readFileSync(file,'utf8'),source=html.match(/<script>([\s\S]*)<\/script>/)[1],checks=[];
class E {constructor(){this.value='';this.children=[];this.events={};this.disabled=false;this.classList={toggle(){}};}set textContent(x){this.text=String(x);this.children=[];}get textContent(){return (this.text||'')+this.children.map(x=>x.textContent||'').join('');}append(...x){this.children.push(...x);}replaceChildren(...x){this.children=x;this.text='';}addEventListener(n,f){this.events[n]=f;}click(){return this.events.click?.({preventDefault(){}});}}
function boot(saved){const elements=new Map([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],new E()])),storage=new Map(saved?[['ftp-house-divided-dispatch-v1',saved]]:[]);const ctx={window:{},document:{getElementById:n=>elements.get(n),createElement:()=>new E()},localStorage:{getItem:n=>storage.get(n),setItem:(n,v)=>storage.set(n,v)},crypto:crypto.webcrypto,Uint32Array,Blob,URL:{createObjectURL(){return 'test';},revokeObjectURL(){}},setTimeout(){}};vm.createContext(ctx);vm.runInContext(source,ctx);return {api:ctx.window.DispatchHelper,elements,storage};}
function ok(name,test){checks.push({name,passed:!!test});if(!test)throw Error(name);}function same(a,b){return JSON.stringify(a)===JSON.stringify(b);}function click(a,id){a.elements.get(id).click();}
async function main(){
 let a=boot();a.elements.get('objective').value='Nashville';click(a,'start-objective');click(a,'complete-objective-play');const one=a.api.getState();
 const beforeLookup=a.api.getState(),historyBeforeLookup=a.api.getHistory();a.api.showEvent(81);a.api.showEvent(127);
 ok('response and Campaign guidance lookup cannot advance objective',same(beforeLookup,a.api.getState())&&same(historyBeforeLookup,a.api.getHistory()));
 const unknown={...one};delete unknown.objectivePlays;const legacy=boot(JSON.stringify({schema:1,state:unknown,history:[unknown]}));
 ok('legacy note remains unknown without guessing',legacy.api.getState().objectivePlays===null&&legacy.api.getState().objective==='Nashville');
 click(legacy,'draw');ok('revealing with legacy note does not start counter',legacy.api.getState().objectivePlays===null);
 click(legacy,'undo');ok('Undo legacy reveal preserves migrated note',legacy.api.getState().objectivePlays===null&&legacy.api.getState().objective==='Nashville');
 const before=a.api.getState(),hist=a.api.getHistory(),saved=a.storage.get('ftp-house-divided-dispatch-v1');const invalid={...one,objectivePlays:4};const text=JSON.stringify({schema:1,state:invalid});await a.api.importFile({size:text.length,text:async()=>text});
 ok('invalid objective import preserves state',same(before,a.api.getState()));
 ok('invalid objective import preserves Undo history',same(hist,a.api.getHistory()));
 ok('invalid objective import preserves saved local bytes',saved===a.storage.get('ftp-house-divided-dispatch-v1'));
 click(a,'complete-objective-play');const zero=a.api.getState();const reload=boot(a.storage.get('ftp-house-divided-dispatch-v1'));
 ok('expired zero survives local reload visibly expired',reload.api.getState().objectivePlays===0&&reload.elements.get('objective-status').textContent.includes('expired'));
 click(reload,'start-objective');ok('explicit expired reselect starts two without drawing',reload.api.getState().objectivePlays===2&&reload.api.getState().draws===zero.draws);
 click(reload,'undo');ok('Undo reselect restores expired zero',reload.api.getState().objectivePlays===0);
 const report={scope:'Independent actual-helper transition checks in minimal Node DOM; no real-browser claim',artifact_sha256:crypto.createHash('sha256').update(html).digest('hex'),passed:checks.length,total:checks.length,checks};console.log(JSON.stringify(report,null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
