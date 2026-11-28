#!/usr/bin/env python3
"""End-phase caller-priority certificates on two declared positions, not a phase engine."""
from pathlib import Path
from dataclasses import asdict,replace
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose,load_dispatches,load_cards
from src.phase_math import StrategicWill,apply_gain,apply_loss

def terminal_record(side,card,variant,event):
    fall=variant!='summer_no_terminal_loss'
    if side=='USA':
        union=StrategicWill(58 if variant=='above_threshold' else 57,'+')
        csa=StrategicWill(80,'+')
        if event:union=apply_gain(union,1)
    else:
        union=StrategicWill(80,'+')
        csa=StrategicWill(6 if variant=='above_threshold' else 5,'-')
        if event:csa=apply_gain(csa,3)
    states=[{'checkpoint':'after_actual_card','USA':asdict(union),'CSA':asdict(csa)}]
    for name in ['Political Step1','Political Step2']:
        states.append({'checkpoint':name,'USA':asdict(union),'CSA':asdict(csa)})
    if fall:
        union=apply_loss(union,5)
        csa=apply_loss(csa,5) # Emancipation already in force in both supplied positions
    states.append({'checkpoint':'Political Step3','USA':asdict(union),'CSA':asdict(csa)})
    # Narrow stated conditions only; not a victory oracle for arbitrary boards.
    result='USA' if csa.value<=0 else 'CSA' if (fall and union.value<50) or csa.value>2*union.value else None
    return {'states':states,'winner_under_declared_conditions':result,'end_turn_reached':csa.value>0}

def main():
    cards=load_cards();rows=[]
    for side,card in [('USA',120),('CSA',32)]:
      for dispatch in [d for d in load_dispatches() if d['side']==side]:
       for variant in ['known_terminal_loss','not_certified_by_caller','summer_no_terminal_loss','above_threshold']:
        ctx=PublicContext(side,(card,),cards_left=1,opponent_cards_left=0)
        actions=[Candidate('neutral-MO-OC','POLITICS',card,'OC','Missouri','WEST',legal=True,minimum_ops=cards[card]['ops'],tier=6),Candidate('own-SW-EC','EVENT',card,'EC',side+' SW','EAST',legal=True,event_legal=True,event_usefulness=2,known_sw_benefit=1 if side=='USA' else 3,tier=3)]
        before,bt=choose(ctx,dispatch,actions,cards)
        certified=variant=='known_terminal_loss'
        amended=[replace(a,urgency=2 if a.use=='EC' else a.urgency,leaves_immediate_defeat=a.use=='OC') for a in actions] if certified else actions
        after,at=choose(ctx,dispatch,amended,cards)
        if certified:assert after and after.id=='own-SW-EC'
        else:assert before.id==after.id
        oc=terminal_record(side,card,variant,False);ec=terminal_record(side,card,variant,True)
        if certified:
            assert oc['winner_under_declared_conditions']==('CSA' if side=='USA' else 'USA')
            assert ec['winner_under_declared_conditions'] is None
        if variant in ['summer_no_terminal_loss','above_threshold']:
            assert oc['winner_under_declared_conditions'] is None
        rows.append({'side':side,'dispatch':dispatch['id'],'variant':variant,'caller_certificate':certified,'before':before.id,'after':after.id,'OC_effect':oc,'EC_effect':ec,'before_trace':bt,'after_trace':at})
    terminal=[r for r in rows if r['caller_certificate']]
    receipt={'scope':'Two externally source-stipulated last-card end-phase positions; paired input classification across48Dispatches and4conditions, not games or automatic phase/candidate generation','paired_decisions':len(rows),'certified_terminal_cases':len(terminal),'before_terminal_rescues':sum(r['before']=='own-SW-EC' for r in terminal),'after_terminal_rescues':sum(r['after']=='own-SW-EC' for r in terminal),'all_contracts_pass':True,'rows':rows,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/policy.py','src/phase_math.py','data/module_cards.json','data/dispatch_decks.json','scripts/pass08_endgame_probe.py','evidence/pass08/endgame_positions.json']}}
    (ROOT/'evidence/pass08/endgame_results.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('rows','source_hashes')},indent=2))
if __name__=='__main__':main()
