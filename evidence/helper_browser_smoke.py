"""Real Chromium checks for the offline Dispatch helper; no game simulations."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
HTML=ROOT/'output/For_the_People_Dispatch_Helper.html'
RESULTS=[]

def checked(name,condition,detail=''):
    RESULTS.append({'check':name,'passed':bool(condition),'detail':detail})
    if not condition:raise AssertionError(name+' '+detail)

def snapshot(page):return page.evaluate('DispatchHelper.getState()')

def reference_first_cycle(side,seed):
    """Independent Python execution of the version1 shuffle specification."""
    ids=[c['id'] for c in json.loads((ROOT/'data/dispatch_decks.json').read_text())['cards'] if c['side']==side]
    x=seed or 1
    for i in range(23,0,-1):
        x^=(x<<13)&0xffffffff;x^=x>>17;x^=(x<<5)&0xffffffff;x&=0xffffffff
        j=int((x/4294967296)*(i+1));ids[i],ids[j]=ids[j],ids[i]
    return list(reversed(ids))

def main():
    with sync_playwright() as p, tempfile.TemporaryDirectory() as temp:
        executable=os.environ.get('FTP_BROWSER_EXECUTABLE')
        if executable is None and not Path(p.chromium.executable_path).is_file():
            executable=shutil.which('google-chrome') or shutil.which('chromium')
        browser=p.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
        browser_version=browser.version
        context=browser.new_context(viewport={'width':1280,'height':980},accept_downloads=True)
        page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(HTML.as_uri());checked('loads offline without console exception',not errors)
        checked('physical game and hand required','real Strategy hand' in page.locator('main').inner_text())
        page.locator('summary').filter(has_text='Reproduce a deck').click()
        page.locator('#seed').fill('0');page.locator('#use-seed').click();start=snapshot(page)
        checked('explicit zero seed supported',start['seed']==0 and start['current'] is None)
        first=[]
        for _ in range(24):page.locator('#draw').click();first.append(snapshot(page)['current'])
        checked('seeded first cycle matches independent Python shuffle',first==reference_first_cycle('USA',0))
        exhausted=snapshot(page);checked('first cycle has all24 cards exactly once',len(set(first))==24 and not exhausted['draw'] and len(exhausted['discard'])==23)
        page.reload();checked('reload at empty draw pile preserves exact state',snapshot(page)==exhausted)
        page.locator('#draw').click();next_cycle=snapshot(page)
        checked('exhaustion reshuffles all24 and reveals once',next_cycle['reshuffles']==1 and len(next_cycle['draw'])==23 and len(next_cycle['discard'])==0 and next_cycle['draws']==25)
        page.locator('#undo').click();checked('Undo restores exhausted pile and random state',snapshot(page)==exhausted)
        page.locator('#draw').click();checked('redo after Undo repeats same card and state',snapshot(page)==next_cycle)
        with page.expect_download() as download_info:page.locator('#export').click()
        file=Path(temp)/'save.json';download_info.value.save_as(file);saved=json.loads(file.read_text())
        checked('export includes state and omits undo tree',saved['schema']==1 and saved['state']==next_cycle and 'history' not in saved)
        page.locator('#side').select_option('CSA');csa=snapshot(page)
        checked('switching faction starts matching24-card deck',csa['side']=='CSA' and all(x.startswith('CSA-') for x in csa['draw']))
        page.locator('#import-file').set_input_files(str(file));page.wait_for_function("document.getElementById('notice').textContent.startsWith('Saved deck loaded')")
        checked('actual file Import restores RNG and whole deck',snapshot(page)==next_cycle)
        page.locator('#undo').click();checked('Import Undo returns to prior faction',snapshot(page)==csa)
        for _ in range(50):
            page.locator('#import-file').set_input_files(str(file))
            page.wait_for_function("document.getElementById('import-file').value === ''")
        local=page.evaluate("localStorage.getItem('ftp-house-divided-dispatch-v1')")
        checked('repeated Import history stays flat and bounded',len(json.loads(local)['history'])==40 and len(local)<60000,str(len(local))+'characters after50imports')
        before=snapshot(page);invalid=json.loads(file.read_text());invalid['state']['draw'][0]=invalid['state']['draw'][1]
        bad=Path(temp)/'bad.json';bad.write_text(json.dumps(invalid));page.locator('#import-file').set_input_files(str(bad));page.wait_for_function("document.getElementById('notice').textContent.startsWith('Could not load')")
        checked('damaged duplicate-card save rejected without mutation',snapshot(page)==before)
        invalid['schema']=999;bad.write_text(json.dumps(invalid));page.locator('#import-file').set_input_files(str(bad));page.wait_for_function("document.getElementById('notice').textContent.includes('not supported')")
        checked('unsupported save schema rejected without mutation',snapshot(page)==before)
        for n in [14,81,82,114]:
            page.locator('#card-number').fill(str(n));page.locator('#lookup-form button').click()
            checked('card lookup '+str(n),page.locator('#lookup-result').inner_text().startswith('#'+str(n)+' ·'))
        checked('all130 guidance rows render',page.evaluate("() => {for(let n=1;n<=130;n++){DispatchHelper.showEvent(n);if(!document.getElementById('lookup-result').textContent.includes('#'+n+' ·'))return false;}return true;}") )
        checked('all130 lookups use printed routine numbers without internal names',page.evaluate("""() => {
            const names=Object.keys(DATA.selectors);
            const pattern=new RegExp('\\\\b('+names.join('|')+')\\\\b');
            for(let n=1;n<=130;n++){
                DispatchHelper.showEvent(n);
                const text=document.getElementById('lookup-result').textContent;
                const card=DATA.events.find(c=>c.number===n);
                if(pattern.test(text)||!text.includes('Choose a target · routine '+DATA.selector_numbers[card.target_selector]))return false;
            }
            return true;
        }"""))
        page.evaluate('DispatchHelper.showEvent(14)')
        red_river=page.locator('#lookup-result').inner_text()
        checked('Red River includes adjacency and optional objective conversions',
            'on or adjacent to Grand Ecore' in red_river and 'optional PC conversion' in red_river)
        page.evaluate('DispatchHelper.showEvent(42)')
        checked('Kentucky guidance considers up to three enemy removals',
            'up to three' in page.locator('#lookup-result').inner_text())
        checked('current Dispatch displays its own defense threshold',page.evaluate("""() => {
            const state=DispatchHelper.getState();const card=DATA.dispatches.find(c=>c.id===state.current);
            return document.getElementById('dispatch').textContent.includes('at most '+(36-card.normal_attack_wins_required)+'/36');
        }"""))
        page.locator('#objective').fill('Nashville <script> & supplies');page.locator('#save-objective').click();note=snapshot(page)
        page.reload();checked('objective note survives reload as plain text',snapshot(page)==note and page.locator('#objective').input_value()=='Nashville <script> & supplies')
        storage_key='ftp-house-divided-dispatch-v1'
        raw=page.evaluate('(key)=>localStorage.getItem(key)',storage_key)
        damaged=json.loads(raw);damaged['history'].append({'side':'bad'})
        valid_undo_count=len(damaged['history'])-1
        page.evaluate('([key,text])=>localStorage.setItem(key,text)',[storage_key,json.dumps(damaged)])
        page.reload()
        checked('damaged Undo entry cannot discard a valid current deck',snapshot(page)==note
            and 'damaged Undo entry' in page.locator('#notice').inner_text())
        checked('valid Undo entries survive history repair',
            page.evaluate('DispatchHelper.getHistory().length')==min(valid_undo_count,39))
        malformed='{unreadable original save'
        page.evaluate('([key,text])=>localStorage.setItem(key,text)',[storage_key,malformed]);page.reload()
        checked('unreadable local save is not overwritten during startup',
            page.evaluate('(key)=>localStorage.getItem(key)',storage_key)==malformed)
        checked('recovery download is available after startup failure',page.locator('#recovery-save').is_visible())
        with page.expect_download() as download_info:page.locator('#recovery-save').click()
        recovery=Path(temp)/'recovery.json';download_info.value.save_as(recovery)
        checked('recovery file preserves original bytes',recovery.read_text()==malformed)
        page.locator('#draw').click()
        checked('intentional new play backs up unreadable save before writing',
            page.evaluate('(key)=>localStorage.getItem(key+"-recovery")',storage_key)==malformed
            and json.loads(page.evaluate('(key)=>localStorage.getItem(key)',storage_key))['state']==snapshot(page))
        page.evaluate("""() => {window.savedStorageWriter=Storage.prototype.setItem;
            Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError');};}""")
        page.locator('#draw').click()
        checked('storage failure remains visible alongside action notice',
            'could not save locally' in page.locator('#save-warning').inner_text()
            and 'Dispatch revealed' in page.locator('#notice').inner_text())
        page.evaluate('() => {Storage.prototype.setItem=window.savedStorageWriter;}')
        page.evaluate("""payload => {
            window.pendingText=new Promise(resolve=>window.finishPendingText=resolve);
            window.pendingLoad=DispatchHelper.importFile({size:100,text:()=>window.pendingText});
            window.pendingPayload=payload;
        }""",json.dumps(saved))
        page.locator('#draw').click();during_load=snapshot(page)
        page.evaluate('async () => {window.finishPendingText(window.pendingPayload);await window.pendingLoad;}')
        checked('slow Import cannot overwrite a play made while it loads',snapshot(page)==during_load
            and 'deck changed while' in page.locator('#notice').inner_text())
        page.evaluate("""payload => {
            window.pendingText=new Promise(resolve=>window.finishPendingText=resolve);
            window.pendingLoad=DispatchHelper.importFile({size:100,text:()=>window.pendingText});
            window.pendingPayload=payload;
        }""",json.dumps(saved))
        newer=dict(saved);newer['state']=dict(saved['state']);newer['state']['objective']='Latest selected file';newer['state']['objectivePlays']=None
        newer_file=Path(temp)/'newer.json';newer_file.write_text(json.dumps(newer))
        page.locator('#import-file').set_input_files(str(newer_file))
        page.wait_for_function("document.getElementById('notice').textContent.startsWith('Saved deck loaded')")
        newest=snapshot(page)
        page.evaluate('async () => {window.finishPendingText(window.pendingPayload);await window.pendingLoad;}')
        checked('older pending Import cannot replace a newer selected file',snapshot(page)==newest
            and newest['objective']=='Latest selected file')
        wrong=dict(saved);wrong['app']='Another game';bad.write_text(json.dumps(wrong))
        page.locator('#import-file').set_input_files(str(bad))
        page.wait_for_function("document.getElementById('notice').textContent.includes('different app')")
        checked('save from another app is rejected without mutation',snapshot(page)==newest)
        page.screenshot(path=str(ROOT/'tmp/helper_desktop.png'),full_page=True)
        page.set_viewport_size({'width':375,'height':812});page.screenshot(path=str(ROOT/'tmp/helper_mobile.png'),full_page=True)
        checked('375px mobile has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        checked('PDFlinks are local package files',all('/' not in href for href in page.locator('.download-list a').evaluate_all('(els)=>els.map(x=>x.getAttribute("href"))')))
        checked('no page exceptions across complete checks',not errors,str(errors))
        browser.close()
    report={'scope':'Offline Dispatch bookkeeping and guidance UI only; not complete game simulation',
            'browser':'Chromium '+browser_version+' via Playwright','artifact_sha256':hashlib.sha256(HTML.read_bytes()).hexdigest(),
            'checks':RESULTS,'passed':sum(x['passed'] for x in RESULTS),'total':len(RESULTS)}
    (ROOT/'evidence/helper_browser_results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'total':report['total'],'artifact_sha256':report['artifact_sha256']},indent=2))

if __name__=='__main__':
    (ROOT/'tmp').mkdir(exist_ok=True)
    main()
