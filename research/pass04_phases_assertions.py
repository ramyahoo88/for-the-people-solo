#!/usr/bin/env python3
"""Independent source-grounded numerical witnesses for 12.4 legal ordering.

Only ordinary SW arithmetic and supplied phase boundaries are tested here.
No map legality, choice of affected events, full turn or automatic-win engine.
"""
from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase_math import StrategicWill, apply_transactions


def states(start, transactions):
    return [(s.value,s.direction) for s in apply_transactions(StrategicWill(*start),transactions)]


def main():
    cases=[
        ('summer_gain_first',(104,'+'),[5,-5],[(104,'+'),(109,'+'),(101,'-')]),
        ('summer_loss_first',(104,'+'),[-5,5],[(104,'+'),(96,'-'),(103,'+')]),
        ('fall_gain_first',(104,'+'),[5,-5,-5],[(104,'+'),(109,'+'),(101,'-'),(96,'-')]),
        ('fall_loss_first',(104,'+'),[-5,5,-5],[(104,'+'),(96,'-'),(103,'+'),(95,'-')]),
        ('negative_start_gain_first',(104,'-'),[5,-5],[(104,'-'),(111,'+'),(103,'-')]),
        ('negative_start_loss_first',(104,'-'),[-5,5],[(104,'-'),(99,'-'),(106,'+')]),
        ('interleaving_loses_extra_point',(104,'+'),[-2,2,-3,3],[(104,'+'),(99,'-'),(103,'+'),(97,'-'),(102,'+')]),
        ('grouped_same_effects',(104,'+'),[-2,-3,2,3],[(104,'+'),(99,'-'),(96,'-'),(100,'+'),(103,'+')]),
    ]
    records=[]
    for name,start,deltas,expected in cases:
        observed=states(start,deltas)
        assert observed==expected,(name,observed,expected)
        records.append({'name':name,'initial':start,'ordinary_transactions':deltas,'expected_states':expected,'observed_states':observed})
    assert records[1]['observed_states'][-1][0]>records[0]['observed_states'][-1][0]
    assert records[2]['observed_states'][-1][0]>records[3]['observed_states'][-1][0]
    receipt={'scope':'Eight numeric witnesses; two legal order alternatives from one supplied PC position, with and without later mandatory weariness. No complete phase or victory engine.','asserted_cases':len(records),'cases':records,'semantic_checks':['Summer loss-before-gain beats gain-before-loss by2SW','Fall gain-before-loss beats loss-before-gain by1SW after mandatory Step3loss'],'limitations':['Events and legal step membership supplied externally','No reorder of gains/losses across 3.42 steps','No full map, campaign or strategic-strength conclusion']}
    print(json.dumps(receipt,indent=2))
    return receipt

if __name__=='__main__':main()
