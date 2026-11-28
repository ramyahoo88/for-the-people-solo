#!/usr/bin/env python3
"""Narrow supplied retreat-choice comparison, not a retreat/map/game engine."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase_math import StrategicWill,apply_transactions
from src.policy import _name_key

def select(options,descending,*,win_first=False,bot_owns_choice=True):
    if not bot_owns_choice:return None
    priority=min(x['priority'] for x in options)
    legal=[x for x in options if x['priority']==priority]
    if priority not in (5,6):return None # owner is retreating side, not victor
    return min(legal,key=lambda x:((not x['certified_immediate_win']) if win_first else False,-x['supply_harm'],x['objective_distance'],_name_key(x['space'],descending)))['space']

def main():
    dispatch=next(x for x in json.loads((ROOT/'data/dispatch_decks.json').read_text())['cards'] if x['id']=='USA-09')
    assert dispatch['tie_direction']=='descending'
    generals={x['name']:x for x in json.loads((ROOT/'data/module_generals.json').read_text())}
    assert generals['J. Johnston']['political']==generals['Bragg']['political']==8
    merge=apply_transactions(StrategicWill(13,'-'),[-5,-8])
    assert [(x.value,x.direction) for x in merge]==[(13,'-'),(8,'-'),(0,'-')]
    options=[{'space':'Clarksville TN','priority':5,'supply_harm':0,'objective_distance':1,'certified_immediate_win':True},
             {'space':'Franklin TN','priority':5,'supply_harm':0,'objective_distance':1,'certified_immediate_win':False}]
    old=select(options,True);new=select(options,True,win_first=True)
    assert old=='Franklin TN' and new=='Clarksville TN'
    lower=[dict(x,priority=6) if x['space']=='Clarksville TN' else x for x in options]
    assert select(lower,True,win_first=True)=='Franklin TN'
    assert select(options,True,win_first=True,bot_owns_choice=False) is None
    ordinary=[dict(x,certified_immediate_win=False) for x in options]
    assert select(ordinary,True,win_first=True)==old
    result={'scope':'One source-stipulated postbattle retreat priority5 decision plus three categorical controls; not map/retreat engine or games',
        'source_position':'Nashville CSA Army1; Union attacked from BowlingGreen; Murfreesboro Unionoccupied. Clarksville and Franklin UnionPC/CSA2SP supplied; Clarksville has a second CSA Army. Dover CSAfort denies Unionnavcontrol. Both exits trace to a declared valid CSA ultimate-network via Dover-McKenzie-Humboldt-Memphis; Memphis also has a legally open friendly connection to another unspent resource, Atlanta, satisfying8.2. Human ownership and all outer facts externally checked.',
        'date':'Summer1863 Strategy-phase postbattle retreat','Union_SW':{'value':100,'direction':'+'},'CSA_initial_SW':{'value':13,'direction':'-'},'both_CSA_commanders_political':8,'actual_merge_SW_states':[{'value':x.value,'direction':x.direction} for x in merge],
        'options':options,'old_supply_objective_name_choice':old,'proposed_actual_win_first_choice':new,
        'controls':['Lowerprioritywinningdestination cannot override highestlegalpriority','Humanvictor ownership preserved','No-win ordinary case retainsoldtie'],
        'limits':['Baseline supplied equal supply/objective assessments, not proof every operator will read them identically','Army merger includes normal5SW plus removedcommander8 under5.24; choice of Armyremoved doesnotchangecharge','Victory atCSA0 stops game atactual17.21 timing; no postvictorySPsequence execution claimed','No complete battlebranch/history/fullmap generated'],
        'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['scripts/pass08_retreat_probe.py','data/dispatch_decks.json','data/module_generals.json','src/phase_math.py']}}
    (ROOT/'evidence/pass08/retreat_probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
