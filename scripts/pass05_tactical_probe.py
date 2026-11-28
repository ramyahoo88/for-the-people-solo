#!/usr/bin/env python3
"""Bounded named-position priority checks, not a legal-action/game engine."""
from pathlib import Path
import json,hashlib,sys
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose,load_dispatches,load_cards

def run():
    cards=load_cards();rows=[]
    for dispatch in [d for d in load_dispatches() if d['side']=='USA']:
      for label,hand,enemy_count,wanted in [('approaching_check',(29,68),1,'West Virginia'),('enemy_has_time',(29,68),2,'Nashville TN'),('own_play_early',(12,29,68),1,'Nashville TN'),('immediate_resource_win',(29,68),1,'Nashville TN')]:
        context=PublicContext('USA',hand,cards_left=len(hand),opponent_cards_left=enemy_count,objective='Nashville TN',objective_plays_remaining=1)
        actions=[Candidate('WV-29-EC','POLITICS',29,'EC','West Virginia','EAST',legal=True,tier=3,urgency=4,known_sw_benefit=5,event_legal=True,event_usefulness=1)]
        for card in (29,68):
          actions.append(Candidate(f'WV-{card}-OC','POLITICS',card,'OC','West Virginia','EAST',legal=True,minimum_ops=2,tier=3,urgency=4,known_sw_benefit=5))
          actions.append(Candidate(f'Nashville-{card}-OC','MANEUVER',card,'OC','Nashville TN','CENTER',legal=True,minimum_ops=1,tier=4,known_sw_benefit=5,infantry_exposed=1,urgency=1 if label=='immediate_resource_win' else 5,future_victory_certain=label=='immediate_resource_win'))
        selected,trace=choose(context,dispatch,actions,cards)
        assert selected is not None and selected.target==wanted,(label,dispatch['id'],selected)
        rows.append({'dispatch':dispatch['id'],'condition':label,'public_context':asdict(context),'selected':asdict(selected),'expected_target':wanted,'trace':trace})
    receipt={'scope':'96 bounded policy-priority decisions from one externally source-grounded constructed public position; not96turns/games or exhaustive legal search','position_file':'evidence/pass05/tactical_position.json','decisions':len(rows),'all_contracts_pass':True,'results':rows,'source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['src/policy.py','data/dispatch_decks.json','data/module_cards.json','scripts/pass05_tactical_probe.py','evidence/pass05/tactical_position.json']}}
    (ROOT/'evidence/pass05/tactical_results.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='results'},indent=2))
if __name__=='__main__':run()
