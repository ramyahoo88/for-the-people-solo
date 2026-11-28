#!/usr/bin/env python3
"""Special-card timing contract probes; no board/deck/event-effect engine."""
from pathlib import Path
import sys,json,hashlib
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose,load_cards,load_dispatches
from src.phase_math import StrategicWill,apply_loss

def action(id,number,use='OC',purpose='FORT',**kw):
    return Candidate(id,purpose,number,use,'Supplied legal friendly fort site',legal=True,event_legal=use=='EC',**kw)

def main():
    cards=load_cards();decks={x['id']:x for x in load_dispatches()};records=[]
    cases=[
      ('EP_first_opportunity',(81,82,14),(81,82),[action('EP',81,'EC','EVENT',urgency=0),action('FI',82,'EC','EVENT'),action('ordinary',14)],'EP'),
      ('untriggered_specials_reserved_early',(81,82,14),(),[action('EP_early_OC',81),action('FI_early_OC',82),action('ordinary',14)],'ordinary'),
      ('untriggered_FI_penultimate_with_EP',(81,82),(),[action('EP_early_OC',81),action('FI_penultimate_OC',82)],'FI_penultimate_OC'),
      ('eligible_FI_penultimate_with_EP',(81,82),(82,),[action('EP_early_OC',81),action('FI_forbidden_OC',82),action('FI_required',82,'EC','EVENT')],'FI_required'),
      ('EP_last_untriggered_OC',(81,),(),[action('EP_last_OC',81)],'EP_last_OC'),
      ('FI_last_eligible_event',(82,),(82,),[action('FI_forbidden_OC',82),action('FI_required',82,'EC','EVENT')],'FI_required'),
      ('FI_last_ineligible_OC',(82,),(),[action('FI_last_OC',82),action('FI_unqualified_EC',82,'EC','EVENT')],'FI_last_OC'),
      ('no_voluntary_special_discard',(81,),(),[action('EP_forbidden_discard',81,'DISCARD'),action('EP_last_OC',81)],'EP_last_OC'),
    ]
    for side,ids in [('USA',['USA-01','USA-05']),('CSA',['CSA-02','CSA-06'])]:
      for dispatchid in ids:
       for label,hand,eligible,actions,expected in cases:
        context=PublicContext(side,hand,special_event_eligible=eligible,cards_left=len(hand),opponent_cards_left=3)
        selected,trace=choose(context,decks[dispatchid],actions,cards)
        assert selected and selected.id==expected,(side,dispatchid,label,selected)
        records.append({'case':label,'dispatch':dispatchid,'context':asdict(context),'selected':selected.id,'expected':expected,'trace':trace})
    for side in ['USA','CSA']:
      context=PublicContext(side,(14,),cards_left=1)
      candidates=[action('Red_OC',14),action('Red_discard',14,'DISCARD'),action('Red_EC',14,'EC','EVENT')]
      selected,trace=choose(context,decks['USA-05' if side=='USA' else 'CSA-06'],candidates,cards)
      assert selected.id=='Red_OC'
      assert 'Red_EC' in trace['rejected']
      assert ('Red_discard' in trace['rejected'])==(side=='USA')
      records.append({'case':'RedRiver_faction_use','side':side,'selected':selected.id,'trace':trace,'limit':'OC effect/geography/SW not executed; actualcard disposition checked in manuscript review'})
    recomputed=[]
    for initial,expected_value,expected_use in [(110,97,'OC'),(130,117,'EC')]:
      after=apply_loss(StrategicWill(initial,'+'),10)
      assert after.value==expected_value
      for side in ['USA','CSA']:
       context=PublicContext(side,(82,),cards_left=1,special_event_eligible=(82,) if after.value>=110 else ())
       selected,trace=choose(context,decks['USA-05' if side=='USA' else 'CSA-06'],[action('FI_OC',82),action('FI_EC',82,'EC','EVENT')],cards)
       assert selected.use==expected_use
       recomputed.append({'side':side,'CSA_SW_before_EP':[initial,'+'],'CSA_SW_after_EP':[after.value,after.direction],'FI_last_use':selected.use,'limit':'No intervening SW effects stipulated; EP3SP removal and other effects not executed'})
    parity=[]
    # A concrete lawful public phase position: fort counter is available, Nashville
    # friendly/supplied, no urgent defense or objective; real14OC can buildCSAfort.
    context=PublicContext('CSA',(82,14,12),cards_left=3,opponent_cards_left=3,special_event_eligible=(82,))
    candidates=[Candidate('Nashville_fort14','FORT',14,'OC','Nashville TN','CENTER',legal=True,minimum_ops=3,tier=4),Candidate('FI82','EVENT',82,'EC','Foreign Intervention','EAST',legal=True,event_legal=True,tier=4,event_usefulness=2,known_sw_benefit=10)]
    for dispatchid,expected in [('CSA-02','Nashville_fort14'),('CSA-06','FI82')]:
      selected,trace=choose(context,decks[dispatchid],candidates,cards)
      assert selected.id==expected
      parity.append({'dispatch':dispatchid,'selected':selected.id,'expected':expected,'source_meaning':'Lawful choice; demonstrates row82 timing wording must be scoped to global/Dispatch procedure, not synthetic early mandatory authority'})
    result={'scope':'32 bounded timing contracts,2RedRiverfactioncontracts,4conditionalEP→FIeligibilitychecks and2lawfulDispatch-scopecomparisons; not turns/games or complete card-effect execution','timing_contracts':len(records),'recomputed_eligibility_cases':len(recomputed),'dispatch_scope_comparisons':len(parity),'records':records,'recomputed_eligibility':recomputed,'FI_dispatch_scope':parity,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/policy.py','src/phase_math.py','data/module_cards.json','data/dispatch_decks.json','scripts/pass08_specials_probe.py']},'limits':['Legalboard/fortcounter/LOC supplied externally','Negative proposals deliberately exercise contract guards','Special qualification/current SW supplied/recomputed externally','No initiative generator, forced-discard/deckshuffle effect engine or resource effect engine','No full campaign, physicaltest or strength claim']}
    (ROOT/'evidence/pass08/specials_probe.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','recomputed_eligibility','FI_dispatch_scope')},indent=2))
if __name__=='__main__':main()
