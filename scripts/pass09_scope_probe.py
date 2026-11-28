#!/usr/bin/env python3
"""Independent current-deck/source/output scope receipt; no game engine."""
from pathlib import Path
from dataclasses import asdict
import hashlib,json,re,sys
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose

def digest(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def flat(text):return ' '.join(text.split())
def main():
    decks=json.loads((ROOT/'data/dispatch_decks.json').read_text())['cards']
    events=json.loads((ROOT/'data/event_policy.json').read_text())
    actual={c['number']:c for c in json.loads((ROOT/'data/module_cards.json').read_text())}
    html=(ROOT/'output/For_the_People_Dispatch_Helper.html').read_text()
    data=json.loads(re.search(r'const DATA=(.*?);\nconst STORE_KEY=',html,re.S).group(1).replace('<\\/','</'))
    assert data['dispatches']==decks
    assert data['events']==events['cards']
    assert data['selectors']==events['selector_definitions']
    assert set(actual)==set(range(1,131))
    assert {c['number'] for c in events['cards']}==set(actual)
    for c in events['cards']:
        assert (c['title'],c['ops'],c['event_side'])==(actual[c['number']]['title'],actual[c['number']]['ops'],actual[c['number']]['event_side'])
        assert c['target_selector'] in events['selector_definitions']
    defined=set(re.findall(r'^\*\*([A-Z]+)(?: \([^)]*\))?:\*\*',(ROOT/'docs/DESIGN_SPECIFICATION.md').read_text(),re.M))
    card_receipts=[]
    for side in ('USA','CSA'):
        pdf=ROOT/'output'/('For_the_People_Union_Dispatches.pdf' if side=='USA' else 'For_the_People_Confederate_Dispatches.pdf')
        doc=fitz.open(pdf)
        text=flat(' '.join(p.get_text() for p in doc))
        for c in [x for x in decks if x['side']==side]:
            assert len(c['purposes'])==len(set(c['purposes']))==5
            assert set(c['purposes'])<=defined
            assert set(c['theatres'])=={'EAST','CENTER','WEST'}
            assert c['normal_attack_wins_required']=={'press':18,'steady':24,'cautious':27}[c['risk']]
            # Extract the single physical card rectangle; avoid text from neighbors.
            number=int(c['id'].split('-')[1])-1
            page=doc[number//9];index=number%9;row,col=divmod(index,3)
            width,height=178.5,239.5;left=(612-3*width)/2
            rect=fitz.Rect(left+col*width,35+row*height,left+(col+1)*width,35+(row+1)*height)
            own=flat(page.get_text(clip=rect))
            assert c['id'] in own and flat(c['title']) in own
            assert flat(' > '.join(c['purposes'])) in own
            assert 'Attack: '+str(c['normal_attack_wins_required'])+'/36.' in own
            assert ('A to Z' if c['tie_direction']=='ascending' else 'Z to A') in own
            card_receipts.append({'id':c['id'],'pdf_page':number//9+1,'purposes':c['purposes'],'defined_procedures':True,'paper_helper_source_identical':True})
    # A named, deliberately extreme legal snapshot demonstrating the fallback
    # wording issue, not a generated/reachable campaign or map-graph result.
    # No field components, displaced capital, and all six forts deployed leave
    # no OC function. Resources/ports remain; zero field SP alone is not 17.2.
    witnesses=[]
    for c in [x for x in decks if x['side']=='CSA']:
        context=PublicContext('CSA',(12,),cards_left=1,opponent_cards_left=1)
        event=Candidate('Cabinet-Intrigue-EC','EVENT',12,'EC','Union Strategic Will',legal=True,event_legal=True,tier=6,event_usefulness=1)
        selected,trace=choose(context,c,[event],actual)
        assert selected and selected.id==event.id
        witnesses.append({'dispatch':c['id'],'has_EVENT': 'EVENT' in c['purposes'],'selected':asdict(selected),'scope':'Externally certified event legality; no board/effect execution'})
    paths=['scripts/build_printables.py','scripts/build_helper.py','data/rules_profile.json','docs/DESIGN_SPECIFICATION.md','docs/FORCE_PROCEDURE.md','docs/QUICK_REFERENCE.md','src/policy.py','src/helper.template.html','data/dispatch_decks.json','data/event_policy.json','data/module_cards.json','output/For_the_People_Dispatch_Helper.html']
    paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'output').glob('*.pdf'))]
    receipt={'scope':'All 48 Dispatch rows checked for current source/helper/physical-card PDF parity; 130 identity/selector static coverage. No complete graph, campaign, balance, browser, or physical-play claim.',
             'dispatch_cards':48,'event_identities':130,'defined_purposes':sorted(defined),'card_receipts':card_receipts,
             'event_omitted_dispatches':[c['id'] for c in decks if 'EVENT' not in c['purposes']],
             'fallback_witness_results':witnesses,'fallback_interpretation':'Root clarified useful eligible event fallback before permitted discard; no policy engine or Strategy-card effect change. Frozen baseline preserves the original wording ambiguity.',
             'source_hashes':{p:digest(p) for p in paths}}
    (ROOT/'evidence/pass09/scope_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in {'card_receipts','fallback_witness_results','source_hashes'}},indent=2))
if __name__=='__main__':main()
