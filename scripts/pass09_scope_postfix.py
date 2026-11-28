#!/usr/bin/env python3
"""Independent review of the explicit useful-event-before-discard wording."""
from pathlib import Path
import json,hashlib,sys
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from pass09_scope_probe import main as parity

def flat(s):return ' '.join(s.split())
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def main():
    # Rerun original exact-card-rectangle/helper/current-event parity checks.
    parity()
    before=json.loads((ROOT/'evidence/pass09/scope_receipt_before.json').read_text())
    now=json.loads((ROOT/'evidence/pass09/scope_receipt.json').read_text())
    checks=[]
    def check(name,value):
        checks.append({'check':name,'passed':bool(value)})
        assert value,name
    for p in ['data/dispatch_decks.json','data/module_cards.json','src/policy.py']:
        check('unchanged '+p,before['source_hashes'][p]==sha(p))
    check('same24CSAeventchoices',[(x['dispatch'],x['selected']) for x in before['fallback_witness_results']]==[(x['dispatch'],x['selected']) for x in now['fallback_witness_results']])
    spec=(ROOT/'docs/DESIGN_SPECIFICATION.md').read_text();quick=(ROOT/'docs/QUICK_REFERENCE.md').read_text();helper=(ROOT/'src/helper.template.html').read_text()
    check('main explicit useful eligible event','or play a useful eligible event.' in spec)
    check('main useful plays before legal discard','Only if no useful legal play exists, legally discard' in spec)
    check('quick explicit eligible event','including an eligible event' in quick)
    check('helper explicit eligible event','include eligible events among the useful fallbacks before discarding' in helper)
    check('Special and Red River restrictions retained','Special cards and Union Red River require their official restrictions.' in spec)
    check('global and first-applicable priorities retained','Resolve the first applicable entry.' in spec and 'Take the first purpose with a useful legal play payable by a real held card.' in spec)
    events=json.loads((ROOT/'data/event_policy.json').read_text())['cards']
    check('all130fallbacks check other held eligible events',len(events)==130 and all('other useful eligible held events before a permitted discard' in c['fallback'] for c in events))
    for filename,needle in [
        ('For_the_People_Bot_Rules.pdf','or play a useful eligible event.'),
        ('For_the_People_Quick_Reference.pdf','including an eligible event'),
        ('For_the_People_Event_Guide.pdf','other eligible held events before a permitted discard'),
        ('For_the_People_Print_and_Play.pdf','or play a useful eligible event.')]:
        doc=fitz.open(ROOT/'output'/filename)
        text=flat(' '.join(p.get_text() for p in doc))
        check('printed '+filename,needle in text)
    frozen=json.loads((ROOT/'evidence/pass09/scope_baseline.json').read_text())
    for p,digest in frozen['files'].items():check('baseline frozen '+p,sha(p)==digest)
    out={'scope':'Postfix source/printed/helper wording parity, unchanged original candidate choice, static scope receipt. No board/event engine or campaign execution.',
         'checks':checks,'checks_count':len(checks),'confirmed_change':'Explicit useful eligible event fallback before permitted discard; original source wording ambiguity resolved. No new core legality rule or event effect.',
         'source_hashes':{p:sha(p) for p in ['docs/DESIGN_SPECIFICATION.md','docs/QUICK_REFERENCE.md','src/helper.template.html','scripts/build_printables.py','data/event_policy.json','scripts/pass09_scope_probe.py','scripts/pass09_scope_postfix.py']}}
    (ROOT/'evidence/pass09/scope_postfix.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({'postfix_checks':len(checks),'all_passed':True}))
if __name__=='__main__':main()
