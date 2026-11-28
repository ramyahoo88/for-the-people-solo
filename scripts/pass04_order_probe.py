#!/usr/bin/env python3
"""Finite ordinary-SW ordering comparison, not a phase or game engine.
Caller must establish same-step interchangeability and fixed legal later effects.
"""
from pathlib import Path
import sys,itertools,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase_math import StrategicWill,apply_transactions

def final(start,order,tail):
    s=apply_transactions(start,(*order,*tail))[-1]
    return (s.value,s.direction=='+')

def grouped(deltas):
    gains=tuple(x for x in deltas if x>0);losses=tuple(x for x in deltas if x<0)
    return gains+losses,losses+gains

def main():
    cases=0; orders=0
    for length in range(1,7):
      for deltas in itertools.combinations_with_replacement((-3,-1,1,3),length):
       permutations=set(itertools.permutations(deltas))
       for direction in '+-':
        for tail in [(),(-5,),(3,-5)]:
         start=StrategicWill(104,direction)
         observed=max(final(start,x,tail) for x in grouped(deltas))
         expected=max(final(start,x,tail) for x in permutations)
         assert observed==expected,(direction,deltas,tail,observed,expected)
         cases+=1;orders+=len(permutations)
    a=StrategicWill(104,'+')
    assert final(a,(-5,5),())==(103,True)
    assert final(a,(5,-5),(-5,))==(96,False)
    receipt={'scope':'Finite mathematical comparison of grouped same-step ordinary SW orders against all permutations, with fixed later effects; not phase eligibility or victory engine','multisets_with_start_direction_and_tail':cases,'permutation_evaluations':orders,'amount_alphabet':[-3,-1,1,3],'lengths':[1,6],'start_value':104,'tail_cases':[[],[-5],[3,-5]],'all_match':True,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['src/phase_math.py','scripts/pass04_order_probe.py']}}
    (ROOT/'evidence/pass04/sw_grouping_probe.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':main()
