#!/usr/bin/env python3
"""Conditional concentration/attrition tradeoff in a named late-game component.
No phase/action generator, full map, future card draw or strategic-strength model.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase_math import compute_attrition, StrategicWill, apply_loss


def main():
    # Campaign Spring1864, normal phase. Nine original CSA states are already
    # Union-controlled; no returning cavalry infantry, MO/KY Union controlled,
    # all four blockade zones closed. Mississippi reduction cannot change zero.
    arrival_cases=[]
    for mississippi in (0,1):
        arrival=max(0,9-9-mississippi)
        assert arrival==0
        arrival_cases.append({'union_controlled_original_csa_states':9,'mississippi_reduction':mississippi,'state_infantry_arrivals':arrival})
    sw=apply_loss(StrategicWill(100,'-'),8)
    assert (sw.value,sw.direction)==(92,'-')
    total=8
    # These are the stated paper decisions, not a general allocator.
    cases=[('retain_distributed',2,6,0,0),
           ('ordinary_concentration',2,6,6,0),
           ('known_three_general_source_floor',2,6,4,3)]
    records=[]
    for name,army,donor,moved,generals in cases:
        assert 0<=moved<=7 and moved<=donor
        after_army=army+moved;after_donor=donor-moved
        assert after_army<=15 and after_army+after_donor==total
        if generals:
            # Known non-cavalry regular generals at an ordinary non-fort stack:
            # G<=S+1 plus no unsupported general-only stack. Three require2SP.
            assert after_donor>=max(1,generals-1)
            assert after_donor>=2
        losses={space:compute_attrition(sp,True).normal_loss for space,sp in [('Nashville TN Army',after_army),('Clarksville TN',after_donor)]}
        records.append({'case':name,'before':{'army':army,'donor':donor},'moved_infantry':moved,'general_identities':[] if not generals else ['Bragg','Hardee','Pemberton'],'after':{'army':after_army,'donor':after_donor},'strategic_capacity_used':moved,'strategic_capacity_left':7-moved,'normal_attrition_if_unchanged':losses,'total_conditional_attrition':sum(losses.values()),'total_sp_after_conditional_attrition':total-sum(losses.values())})
    assert [x['total_conditional_attrition'] for x in records]==[1,2,1]
    assert [x['total_sp_after_conditional_attrition'] for x in records]==[7,6,7]
    result={'scope':'One original late-game named component, two concentration alternatives and one legal-source-floor control; not complete phase/game or frequency/strength estimate','normal_arrival_boundary_cases':arrival_cases,'blockade_closed_zones':4,'blockade_sw_loss':8,'csa_sw_after_blockade':{'value':sw.value,'direction':sw.direction},'records':records,'conclusion':'No confirmed policy defect. Concentration can increase future supplied attrition if the compared stacks remain unchanged; additional field strength may compensate before that checkpoint. Existing stationary-general support prevents the full6SP donation in the control.','source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['scripts/pass06_concentration_probe.py','src/phase_math.py','docs/FORCE_PROCEDURE.md']},'full_campaigns':0,'physical_playtests':0}
    p=ROOT/'evidence/pass06/concentration_results.json';p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
