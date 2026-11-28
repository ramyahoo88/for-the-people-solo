#!/usr/bin/env python3
"""Two legal quantity alternatives in an original late-game phase position.

No full map/phase engine: route authority is the published DC-to-Fort-Monroe
port transfer example and the stipulated continuing friendly naval control.
No claim that either transfer is the strategic best decision.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase_math import compute_attrition

def main():
    before={'Washington DC':2,'Fort Monroe VA':10,'Cincinnati OH':0,'Cairo IL':0}
    arrivals={'Washington DC':8,'Cincinnati OH':6,'Cairo IL':4}
    after={name:count+arrivals.get(name,0) for name,count in before.items()}
    assert sum(before.values())==12 and sum(arrivals.values())==18 and sum(after.values())==30
    records=[]
    for moved in (1,5):
        board=after.copy();board['Washington DC']-=moved;board['Fort Monroe VA']+=moved
        assert 0<moved<=15
        assert board['Fort Monroe VA']<=15
        assert board['Washington DC']>=2
        assert sum(board.values())==sum(after.values())
        assert board['Cincinnati OH']==6 and board['Cairo IL']==4
        losses={space:compute_attrition(count,True).normal_loss for space,count in board.items()}
        records.append({'moved_infantry':moved,'strategic_capacity_used':moved,'strategic_capacity_left':15-moved,'board_after':board,'ordinary_future_attrition_if_unchanged':losses,'total_future_attrition_if_unchanged':sum(losses.values()),'supports_same_active_objective':True,'external_permissions':['Union Campaign turn10 complete ReinforcementPhase, normal18SP, no Union state-capital reduction','DC and FortMonroe friendly controlled in-supply Union ports with unobstructed Union sea access','Existing supplied Butler Army at FortMonroe; no general/cavalry strategic movement','Both transfers are infantry only and satisfy Army15SP cap; no newcard action']})
    assert records[0]['total_future_attrition_if_unchanged']==6
    assert records[1]['total_future_attrition_if_unchanged']==5
    receipt={'scope':'Two quantity alternatives in one externally source-grounded original Spring1864 Campaign phase position; not a complete phase/action generator or strategic-strength test','before':before,'normal_arrivals':arrivals,'after_arrivals':after,'active_objective':'Prepare FortMonroe Army for a future legal Richmond operation','alternatives':records,'observed_policy_gap':'DESIGN_SPECIFICATION8 ranks destination priorities but does not specify amount/source/stop; both alternatives support the same active objective. No deterministic quantity selection exists in the current text.','source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['docs/DESIGN_SPECIFICATION.md','scripts/pass05_reinforcements_probe.py','src/phase_math.py']},'full_campaigns':0}
    path=ROOT/'evidence/pass05/reinforcements_quantity_alternatives.json';path.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
