#!/usr/bin/env python3
"""Recorded operator-driven paper-bot play; never an automatic win-rate run.

Policies read only their own public files. The orchestrator privately preserves
the exact real game state. Every accepted action is a real executable transition;
an unsupported rule writes a halt and leaves the previous state untouched.
"""
import argparse
from dataclasses import asdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.simulation.state import WorldState,new_1861_state,RulesBlocked
from src.simulation.turns import TurnDriver,CAMPAIGNS
from src.simulation.controller import initialize_dispatches,prepare_normal_dispatch,policy_view
from src.simulation.runner import attach_known_map_properties,input_hashes
from src.simulation.graph import MapGraph
from src.simulation.services import RulesServices,public_hash
from src.simulation.planner import ActionProposal


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n')


def operator_metrics(state,history):
    """Derive reporting only; a replay never creates another game sample.

    A valid completed recorded1861 scenario counts once, including a draw.
    Starts, completed turns and partial traces do not count as complete games.
    Normal logs retain their real turn when phase advancement leaves the prior
    turn's normal_round counters in the next reinforcement position.
    """
    state.validate_terminal()
    result=state.result or {}
    complete=(state.game_over and state.scenario=='1861' and state.turn==3
              and state.phase=='game_over' and result.get('rule')=='13.2'
              and result.get('checkpoint')=='turn_end')
    records=history.get('records',[])
    if complete and (not records or records[-1].get('after_state')!=state.canonical_hash()):
        raise ValueError('Completed operator scenario needs its exact final accepted state')
    normal_total=sum(row.get('command','play')=='play' and row.get('choice',{}).get('kind')!='initiative'
                     for row in records)
    normal_current=sum(row.get('kind')=='normal' and row.get('turn')==state.turn for row in state.logs)
    return {'complete_games':int(complete),'completed_operator_scenarios':int(complete),
            'automated_games':0,'full_campaigns':0,'new_games_from_replay':0,
            'normal_plays_current_turn':normal_current,'normal_plays_total':normal_total}


def apply_choice(state,graph,choice,command,*,campaign_selector=None):
    """Apply the recorded choice, without consulting a different action menu."""
    side=choice['side'];view=policy_view(state,side)
    if choice.get('public_view_hash')!=public_hash(view):
        raise ValueError('Operator choice is stale or belongs to another public view')
    services=RulesServices(state,graph,local_connectivity_complete=True,campaign_selector=campaign_selector)
    services.enable_responses()
    if command=='phase':
        phase_choices=choice.get('phase_choices',{});driver=TurnDriver(state)
        if state.phase=='deal':
            dealt=driver.deal()
            return {'action_id':'strategy-deal','rule_sections':['3.2'],
                    'details':{'turn':state.turn,'hand_size':{s:len(cards) for s,cards in dealt.items()},
                               'private_identities':'Kept in private state; each actor receives only its own hand'}}
        from src.simulation.reinforcements import StrategicTransfer
        #JSON operator records carry fields, not Python dataclass instances.
        #Decode the exact declared move at this boundary; the real phase
        #executor still checks quantity, route, source support and capacity.
        transfers=tuple(StrategicTransfer(**row) if isinstance(row,dict) else row
                        for row in phase_choices.get('strategic',()))
        services.register_phases(driver,
            arrival_choices=lambda v,s:phase_choices.get('arrivals'),
            strategic_choices=lambda v,s:transfers,
            general_choices=lambda v,s:phase_choices.get('generals',{}),
            capital_choices=lambda *v:phase_choices.get('capitals'),
            attrition_choices=lambda v:phase_choices.get('attrition',{}))
        result=driver.advance_phase()
    elif choice.get('kind')=='initiative':
        TurnDriver(state).choose_first(choice['first_side'],campaign_card=choice.get('campaign_card'))
        return {'initiative':choice['first_side'],'campaign_card':choice.get('campaign_card')}
    else:
        objective=choice.get('objective')
        if objective is not None:
            old=state.objectives[side]
            if old.get('target')!=objective or old.get('plays_remaining',0)==0:
                state.objectives[side]={'target':objective,'plays_remaining':2}
        args_for_action=deepcopy({k:v for k,v in choice.items() if k in ActionProposal.__dataclass_fields__})
        payload=args_for_action.get('payload',{})
        placements=payload.get('choices',{}).get('placements')
        if isinstance(placements,list) and placements and isinstance(placements[0],dict):
            names=[]
            for row in placements:
                if set(row)!={'space','infantry'} or type(row['infantry']) is not int or row['infantry']<1:
                    raise ValueError('Operator allocation needs actual space and positive integer infantry')
                names.extend([row['space']]*row['infantry'])
            payload['choices']['placements']=names
        result=services.execute(ActionProposal(**args_for_action))
        if choice.get('objective_achieved') is True:
            state.objectives[side]={'target':None,'plays_remaining':0}
    #Saved receipts are JSON, so tuple/list representation is normalized once.
    return json.loads(json.dumps(asdict(result)))


def replay(directory,graph):
    """Re-execute exact saved choices; this does not validate their strategy."""
    history=json.loads((directory/'journal.json').read_text())
    initial=directory/'private_initial.json'
    if not initial.exists():initial=directory/'private_initial_recovered.json'
    state=WorldState.from_dict(json.loads(initial.read_text()))
    checks=[]
    for row in history['records']:
        if state.phase=='strategy' and not state.deck.resolving:prepare_normal_dispatch(state)
        if state.canonical_hash()!=row['before_state']:
            raise ValueError(f"Replay before-state mismatch at record {row['index']}")
        selector=None
        if row.get('campaign_decisions'):
            from scripts.operator_campaign_choices import RecordedCampaignChoices
            selector=RecordedCampaignChoices(row['campaign_decisions'])
        receipt=apply_choice(state,graph,row['choice'],row.get('command','play'),campaign_selector=selector)
        if selector is not None:selector.assert_exhausted()
        if receipt!=row['receipt'] or state.canonical_hash()!=row['after_state']:
            raise ValueError(f"Replay consequence mismatch at record {row['index']}")
        saved=WorldState.from_dict(json.loads((directory/f"private_after_{row['index']:03}.json").read_text()))
        if saved.canonical_hash()!=state.canonical_hash():
            raise ValueError(f"Saved private snapshot mismatch at record {row['index']}")
        checks.append({'index':row['index'],'before_and_after_match':True,'receipt_matches':True})
    if state.phase=='strategy' and not state.deck.resolving:prepare_normal_dispatch(state)
    current=WorldState.from_dict(json.loads((directory/'private_state.json').read_text()))
    if current.canonical_hash()!=state.canonical_hash():raise ValueError('Current continuation differs from replay')
    result={'passed':True,'scope':'Current-engine exact replay of recorded operator choices; not a new sample or independent rules engine',
            'accepted_records_replayed':len(checks),'checks':checks,'source_hashes':input_hashes(),
            **operator_metrics(state,history),
            'final_state_hash':state.canonical_hash()}
    write(directory/'replay_current.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in {'checks','source_hashes'}}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('start','show','play','phase','replay'))
    p.add_argument('--directory',type=Path,default=ROOT/'evidence/pass13/operator_pilot')
    p.add_argument('--seed',type=int,default=1)
    p.add_argument('--choice',type=Path)
    p.add_argument('--interactive-campaign',action='store_true',help='Pause for public per-activation choices over stdin; never an automatic planner')
    args=p.parse_args();directory=args.directory;private=directory/'private_state.json';journal=directory/'journal.json'
    graph=MapGraph.load()
    if args.command=='replay':replay(directory,graph);return
    if args.command=='start':
        if private.exists():raise ValueError('Restore continuing pilot; never overwrite its real current position')
        state=new_1861_state(args.seed);attach_known_map_properties(state,graph);initialize_dispatches(state)
        driver=TurnDriver(state);driver.deal()
        if not CAMPAIGNS.intersection(state.hands['CSA']):driver.choose_first('USA')
        history={'schema':1,'seed':args.seed,'kind':'operator-driven paper-bot pilot',
                 'complete_games':0,'automated_games':0,'source_hashes_at_start':input_hashes(),
                 'limits':['Operator decisions require independent paper-policy and source review',
                           'Executable rules support is partial; unsupported choices stop without fallback',
                           'Manual public decisions are not a full autonomous planner or a win-rate study'],
                 'records':[]}
    else:
        state=WorldState.from_dict(json.loads(private.read_text()));history=json.loads(journal.read_text())
    if state.phase=='strategy' and not state.deck.resolving:prepare_normal_dispatch(state)
    if args.command=='start':write(directory/'private_initial.json',state.to_dict())
    if args.command in {'play','phase'}:
        if not args.choice:raise ValueError('An explicit public operator choice file is required')
        choice=json.loads(args.choice.read_text());side=choice['side']
        view=policy_view(state,side)
        if choice.get('public_view_hash')!=public_hash(view):raise ValueError('Operator choice is stale or belongs to another public view')
        before=state.canonical_hash();pre=state.to_dict()
        selector=None
        if args.interactive_campaign:
            is_campaign=choice.get('kind')=='campaign' or (choice.get('kind')=='event' and choice.get('card_number') in CAMPAIGNS)
            if args.command!='play' or not is_campaign:
                raise ValueError('Interactive activation choices require the actual selected Campaign play')
            from scripts.operator_campaign_choices import LiveCampaignChoices
            selector=LiveCampaignChoices(directory/f'campaign_{len(history["records"])+1:03}')
        try:
            receipt=apply_choice(state,graph,choice,args.command,campaign_selector=selector)
            if selector is not None:selector.assert_exhausted()
            index=len(history['records'])+1
            history['records'].append({'index':index,'command':args.command,'choice_file':args.choice.name,'choice':choice,
                'before_state':before,'after_state':state.canonical_hash(),'receipt':receipt,
                'source_hashes':input_hashes(),**({'campaign_decisions':selector.records} if selector is not None else {})})
            write(directory/f'private_after_{index:03}.json',state.to_dict())
            print(json.dumps({'accepted':True,'index':index,'turn':state.turn,'phase':state.phase,'receipt':receipt},indent=2))
        except Exception as exc:
            if state.canonical_hash()!=before:state=WorldState.from_dict(pre)
            error=exc.to_dict() if isinstance(exc,RulesBlocked) else {'message':str(exc),'class':type(exc).__name__}
            halt_base=f'halt_{len(history["records"])+1:03}'
            halt_path=directory/f'{halt_base}.json';attempt=2
            while halt_path.exists():
                halt_path=directory/f'{halt_base}_attempt{attempt:02}.json';attempt+=1
            write(halt_path,{
                'before_state':before,'choice':choice,'error':error,'source_hashes':input_hashes(),
                'completed':False,'winner':None,
                **({'campaign_decisions':selector.records[:selector.cursor]} if selector is not None else {})})
            print(json.dumps({'accepted':False,'halt':error},indent=2))
    if state.phase=='strategy' and not state.deck.resolving:prepare_normal_dispatch(state)
    for side in ('USA','CSA'):
        view=policy_view(state,side)
        write(directory/f'public_{side}_current.json',{'public_view_hash':public_hash(view),'view':view})
    metrics=operator_metrics(state,history)
    history.update(metrics)
    write(private,state.to_dict());write(journal,history)
    print(json.dumps({'turn':state.turn,'phase':state.phase,'current_side':state.current_side,
        'normal_plays':metrics['normal_plays_current_turn'],'accepted_operator_choices':len(history['records']),
        **metrics,'game_over_flag':state.game_over}))


if __name__=='__main__':main()
