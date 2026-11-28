#!/usr/bin/env python3
"""Verify the current playtest's code, player files and offline helper.

The original development snapshot verifier is retained as
verify_snapshot_0_1_0.py. Its frozen layout/source receipts belong to that
snapshot; they are not current validation stamps after a player-file change.
This verifier records fresh evidence without rewriting historical pass ledgers.
"""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/audit_followup_20261128'
sys.path.insert(0,str(ROOT/'scripts'))
from build_helper import build as build_helper
from build_packet import PARTS


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command,name):
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    output=result.stdout+result.stderr
    (EVIDENCE/name).write_text(output)
    if result.returncode:raise RuntimeError(f'{command} failed; see {EVIDENCE/name}')
    return output


def packet_parity():
    rows=[];index=1;toc=[[1,'Start here',1]]
    with fitz.open(ROOT/'output/For_the_People_Print_and_Play.pdf') as packet:
        for title,name in PARTS:
            toc.append([1,title,index+1])
            with fitz.open(ROOT/'output'/name) as part:
                for i,page in enumerate(part):
                    copy=packet[index]
                    assert page.rect==copy.rect and page.get_text()==copy.get_text(),(name,i)
                    a=page.get_pixmap(alpha=False);b=copy.get_pixmap(alpha=False)
                    assert a.samples==b.samples,(name,i,'pixels')
                    rows.append({'component':name,'component_page':i+1,'packet_page':index+1})
                    index+=1
        assert len(packet)==index and packet.get_toc()==toc
        return {'pages':len(packet),'copied_pages':len(rows),
            'text_geometry_and_pixels_match':True,'bookmarks_match':True,'rows':rows}


def printable_checks():
    rows=[]
    with tempfile.TemporaryDirectory(prefix='ftp-release-build-') as temp:
        dirs=[Path(temp)/name for name in ('a','b')]
        for i,directory in enumerate(dirs):
            run([sys.executable,'scripts/build_printables.py','--output',str(directory)],f'pdf_build_{i+1}.json')
        for path in sorted((ROOT/'output').glob('*.pdf')):
            assert path.read_bytes()==(dirs[0]/path.name).read_bytes()==(dirs[1]/path.name).read_bytes(),path.name
            with fitz.open(path) as doc:
                text='\n'.join(page.get_text() for page in doc)
                for page in doc:
                    for block in page.get_text('blocks'):
                        assert 0<=block[0]<block[2]<=page.rect.width+.1,(path.name,block[:4])
                        assert 0<=block[1]<block[3]<=page.rect.height+.1,(path.name,block[:4])
                if 'Quick_Reference' in path.name:assert len(doc)==1
                if 'Dispatches' in path.name:
                    side='USA' if 'Union' in path.name else 'CSA'
                    ids=re.findall(r'\b'+side+r'-\d\d\b',text)
                    assert len(ids)==24 and len(set(ids))==24
                if 'Event_Guide' in path.name:
                    ids=re.findall(r'(?m)^(\d{3}) \|',text)
                    assert len(ids)==130 and {int(n) for n in ids}==set(range(1,131))
                rows.append({'file':path.name,'sha256':sha(path),'pages':len(doc),
                    'two_fresh_builds_byte_identical':True,'text_within_page_bounds':True})
    return rows


def source_and_player_contracts():
    events=json.loads((ROOT/'data/event_policy.json').read_text())
    cards=json.loads((ROOT/'data/module_cards.json').read_text())
    byid={c['number']:c for c in cards}
    assert len(events['cards'])==len(byid)==130
    assert {c['number'] for c in events['cards']}==set(range(1,131))
    for card in events['cards']:
        original=byid[card['number']]
        assert (card['ops'],card['event_side'])==(original['ops'],original['event_side'])
        assert card['target_selector'] in events['selector_definitions']
    helper=(ROOT/'output/For_the_People_Dispatch_Helper.html').read_text()
    payload=json.loads(re.search(r'const DATA=(.*?);\n',helper).group(1))
    assert payload['version']=='0.1.1' and len(payload['dispatches'])==48
    expected={name:i+1 for i,name in enumerate(events['selector_definitions'])}
    assert payload['selector_numbers']==expected
    with fitz.open(ROOT/'output/For_the_People_Event_Guide.pdf') as doc:
        text=' '.join(' '.join(page.get_text() for page in doc).split())
    for name,number in expected.items():
        assert f'{number}. '+name.replace('_',' ').title() in text
    # These are player-artifact checks, not evidence of all 130 event effects.
    with fitz.open(ROOT/'output/For_the_People_Bot_Rules.pdf') as doc:
        rules=' '.join(' '.join(page.get_text() for page in doc).split())
    assert 'no Summer War Weariness' in rules
    assert '9 of 36' in rules and '12 of 36' in rules and '18 of 36' in rules
    assert 'largest available OPS value for which that many placements exist' in rules
    assert 'six distinct battle forecasts per purpose' in rules
    return {'card_metadata_rows':130,'dispatch_cards':48,'matching_numbered_target_routines':len(expected)}


def politics_trace():
    """Execute the paper's three-placement example on a legal starting board.

    The target order is supplied from the printed priorities; this is not an
    autonomous policy or a full turn. Neutral Border placements need no LOC.
    """
    sys.path.insert(0,str(ROOT))
    from src.simulation.state import new_1861_state
    from src.simulation.turns import TurnDriver
    from src.simulation.political_action import play_political_oc
    state=new_1861_state(28761)
    state.deck.draw_pile=[n for n in state.deck.draw_pile if n not in {15,12,9}]
    state.deck.hands={'USA':[15,12],'CSA':[9]};state.deck.draws=3
    state.phase='initiative';driver=TurnDriver(state);driver.choose_first('USA')
    before=state.to_dict();infantry=state.total_infantry('USA')
    targets=['Charleston, WV','Franklin, WV','Grafton']
    result=play_political_oc(driver,'USA',12,targets,None)
    assert all(state.control_of(n)=='USA' for n in targets)
    assert state.hands['USA']==[15] and state.deck.discard==[12]
    assert state.normal_round['USA']==1 and state.total_infantry('USA')==infantry
    trace={'seed':28761,'dispatch':'USA-01','scope':'One operator-ranked normal political play, not a full turn or game',
        'eligible_held_values':[1,3],'available_useful_placements':3,'chosen_card':12,
        'placements':targets,'normal_plays_spent':1,'receipt':result.details,
        'before':before,'after':state.to_dict()}
    (EVIDENCE/'politics_trace.json').write_text(json.dumps(trace,indent=2)+'\n')
    return {key:trace[key] for key in ('seed','dispatch','chosen_card','placements','normal_plays_spent','scope')}


def main():
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    report={'version':'0.1.1','status':'playtest','base_commit':'c2a90a5c24fbf04d5af1e8961d4e77e62ccb7636',
        'scope':'Audit-excerpt follow-up, complete unit suite, offline browser and player artifact checks',
        'new_games':0,'new_campaigns':0,'human_tabletop_playtests':0,'checks':[]}
    unit=run([sys.executable,'-m','unittest','discover','-s','tests','-v'],'unit_tests.txt')
    count=int(re.search(r'Ran (\d+) tests?',unit).group(1))
    report['checks'].append({'name':'unit_suite','passed':count})
    for source,name in [('research/design_policy_assertions.py','independent_policy.txt'),
                        ('research/rules_combat_probe.py','independent_combat.txt'),
                        ('research/retention_assertions.py','independent_retention.txt'),
                        ('research/pass04_phases_assertions.py','sw_examples.json')]:
        run([sys.executable,source],name)
        report['checks'].append({'name':source,'passed':True})
    node=os.environ.get('CODEX_PRIMARY_RUNTIME_NODE','node')
    for source,name in [('evidence/helper_dom_harness.cjs','helper_dom.txt'),
                        ('evidence/helper_clock_harness.cjs','helper_clock.json')]:
        result=json.loads(run([node,source],name));assert result['passed']==result['total']
        report['checks'].append({'name':source,'passed':result['passed']})
    run([sys.executable,'evidence/helper_browser_smoke.py'],'browser.txt')
    browser=json.loads((ROOT/'evidence/helper_browser_results.json').read_text())
    assert browser['passed']==browser['total'] and browser['artifact_sha256']==sha(ROOT/'output/For_the_People_Dispatch_Helper.html')
    report['checks'].append({'name':'real_chromium','passed':browser['passed']})
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'helper.html';build_helper(path)
        assert path.read_bytes()==(ROOT/'output/For_the_People_Dispatch_Helper.html').read_bytes()
    report['checks'].append({'name':'html_rebuild','byte_identical':True})
    report['checks'].append({'name':'pdf_rebuilds','outputs':printable_checks()})
    report['checks'].append({'name':'packet_parity',**packet_parity()})
    report['checks'].append({'name':'player_contracts',**source_and_player_contracts()})
    report['checks'].append({'name':'politics_trace',**politics_trace()})
    report['source_hashes']={p.relative_to(ROOT).as_posix():sha(p)
        for directory in ('docs','data','src','scripts','tests')
        for p in sorted((ROOT/directory).rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts}
    report['known_limits']=['Claude full report and audit bundle unavailable; only the supplied findings and independently reproduced gaps are covered',
        'No physical board trial, new complete game, full Campaign or strength estimate',
        'Actual 2024 physical card faces and complete edition equivalence remain unverified',
        'Paper search and POLITICS policies changed; earlier research game results do not validate the new paper choices',
        'Rendered layout review is recorded separately and is not implied by text bounds']
    report['passed']=True
    (EVIDENCE/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'version':report['version'],'passed':True,'unit_tests':count,
        'browser_checks':browser['passed'],'receipt':str(EVIDENCE/'verification.json')},indent=2))


if __name__=='__main__':main()
