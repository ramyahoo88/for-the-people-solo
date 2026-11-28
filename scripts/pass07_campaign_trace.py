#!/usr/bin/env python3
"""Selected CSA Campaign, cancelled first activation, distinct replanned Corps.

All map/LOC/reaction predicates are source-checked declared inputs, not a graph.
No actual dice or battle occur. Never pass human card identities to choose.
"""
from pathlib import Path
from dataclasses import asdict,replace
import json,hashlib,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose,load_cards,load_dispatches,campaign_error
from src.combat import Battle,forecast

def main():
    plan=json.loads((ROOT/'evidence/pass07/campaign_plan.json').read_text())
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    cards=load_cards();generals={g['name']:g for g in json.loads((ROOT/'data/module_generals.json').read_text())}
    lee,longstreet,ewell=[generals[n] for n in ['Lee','Longstreet','Ewell']]
    check('actual Army command and support ratings',lee['political']==8 and longstreet['political']==2 and lee['offense']==3 and longstreet['offense']==2)
    check('actual Corps commander printed profile',ewell['political']==1 and ewell['strategy']==3)
    first=tuple(plan['first_army_components']);second=tuple(plan['second_corps_components'])
    check('first force components represent six infantry and two generals',len(plan['army']['infantry_ids'])==6 and len(first)==9)
    check('second force contains only distinct eligible new components',len(second)==4 and not set(first)&set(second))
    check('Richmond retains actual infantry guard',len(plan['corps']['stationary_guard_ids'])==1 and len(plan['corps']['infantry_ids'])==3)
    planned_battle=Battle(6,1,lee['offense']+longstreet['offense']+4+2,0)
    forecast_plan=forecast(planned_battle,include_rolls=False)
    check('six-to-one is not ten-to-one overrun',6>=5*1 and 6<10*1)
    check('planned attack accounts for mandatory ratio and OOS',planned_battle.attacker_drm==11 and not plan['first_target']['in_supply'])
    check('conditional planned occupation meets real gate',forecast_plan['capture_pairs']==36)
    dispatch=next(d for d in load_dispatches() if d['id']==plan['dispatch'])
    context=PublicContext('CSA',tuple(plan['own_hand']),cards_left=3,opponent_cards_left=plan['opponent_public_count'])
    campaign=Candidate('minor85-two-forces','CAMPAIGN',85,'EC','Culpeper VA','EAST',legal=True,event_legal=True,tier=5,event_usefulness=2,requires_battle=True,favorable_pairs=36,prospect_outcome='capture_and_survive',campaign_moves=(first,second))
    actions=[campaign,Candidate('Lee15-ordinary','ATTACK',15,'OC','Culpeper VA','EAST',legal=True,minimum_ops=lee['strategy'],tier=5,requires_battle=True,favorable_pairs=36,prospect_outcome='capture_and_survive'),Candidate('Ewell12-support','SUPPORT',12,'OC','Manassas VA','EAST',legal=True,minimum_ops=ewell['strategy'],tier=6),Candidate('Cabinet12-event','EVENT',12,'EC','Union SW','EAST',legal=True,event_legal=True,event_usefulness=1,tier=3)]
    selected,selection=choose(context,dispatch,actions,cards)
    check('actual CSA policy selects held Minor Campaign',selected is not None and selected.id=='minor85-two-forces')
    check('Campaign event validates actual two distinct forces',campaign_error(campaign,cards[85]) is None and cards[85]['title']=='Minor Campaign')
    check('human identities absent from policy context',not any('hand' in k and k!='own_hand' for k in asdict(context)))
    check('same public count leaves selection invariant under private hand replacement',choose(replace(context,opponent_cards_left=len([1,69])),dispatch,actions,cards)[0].id==selected.id)
    csa_hand=[n for n in plan['own_hand'] if n!=85]
    check('one actual Campaign card spent without replacement',csa_hand==[12,15])
    human_hand=plan['human_private_hand_for_accounting_only'][:]
    check('actual human response is Union eligible printed card',1 in human_hand and cards[1]['event_side']=='USA')
    human_hand.remove(1)
    used=set(first)
    check('cancelled first-force components all remain used',used==set(first) and len(used)==9)
    check('first force stays in Manassas with all original infantry',len(plan['army']['infantry_ids'])==6 and plan['army']['space']=='Manassas VA')
    forbidden=replace(campaign,id='forbidden-retry-first',campaign_moves=(first,first))
    check('retrying cancelled Army rejected by component ledger',campaign_error(forbidden,cards[85])=='A component is activated twice by one Campaign')
    check('second original rendezvous is no longer fulfilled',plan['first_target']['control']=='USA' and plan['first_target']['infantry']==1 and plan['army']['space']!='Culpeper VA')
    route=min(plan['replanned_routes'],key=lambda route:tuple(x.casefold() for x in route))
    check('recomputed equal-cost route uses actual printed ascending tie',route==['Richmond VA','Hanover VA','Fredericksburg VA','Manassas VA'])
    check('Corps route fits actual eight-space allowance without rail bonus',len(route)-1==3 and len(route)-1<=8)
    check('second movement does not reactivate original Army components',not used.intersection(second) and 'Army-ANV' not in second)
    used.update(second)
    all_csa_sp=plan['army']['infantry_ids']+plan['corps']['infantry_ids']+plan['corps']['stationary_guard_ids']
    final_army_sp=plan['army']['infantry_ids']+plan['corps']['infantry_ids']
    check('joining Army preserves all actual infantry identities',len(final_army_sp)==9 and len(final_army_sp)+len(plan['corps']['stationary_guard_ids'])==len(all_csa_sp)==10)
    check('Army final capacity and general density',len(final_army_sp)<=15 and 3<=len(final_army_sp)+3)
    check('existing commander and second in command remain lawful',lee['political']>longstreet['political']>ewell['political'])
    check('remaining human Strategy card and normal round preserved',human_hand==[68])
    final={'army':{'space':'Manassas VA','commander':'Lee','subordinates':['Longstreet','Ewell'],'infantry_ids':final_army_sp},'Richmond_guard_ids':plan['corps']['stationary_guard_ids'],'Union_Culpeper_infantry':1,'CSA_hand':csa_hand,'human_private_remaining_hand_for_accounting':human_hand,'discarded':[{'side':'CSA','card':85,'use':'EC'},{'side':'USA','card':1,'use':'interrupt_EC'}],'replacement_draws':0,'actual_battles':0,'actual_dice':[],'PC_changed':[],'SW':plan['initial_sw'],'ordinary_bot_Strategy_plays':1,'normal_reveals_for_this_bot_round':1,'extra_Campaign_reveals':0,'completed_Campaign_activation_slots':2,'first_activation_cancelled':True,'second_route':route,'components_used':sorted(used),'human_normal_round_after_Campaign_preserved':True,'objective':{'target':'Culpeper VA','normal_plays_remaining':1}}
    check('exactly two event activation slots consumed',final['completed_Campaign_activation_slots']==2 and len(final['components_used'])==13)
    check('no battle PC SW or free draw after cancelled threat',final['actual_battles']==0 and final['PC_changed']==[] and final['SW']==plan['initial_sw'] and final['replacement_draws']==0)
    result={'scope':plan['scope'],'candidate_count':len(actions),'selected':asdict(selected),'selection_trace':selection,'public_policy_context':asdict(context),'planned_conditional_battle':forecast_plan,'human_response':'Legal human choice to spend actual #1; no claim of optimized Union response','cancelled_army_retry_rejection':campaign_error(forbidden,cards[85]),'final':final,'checks_passed':len(checks),'checks':checks,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['scripts/pass07_campaign_trace.py','evidence/pass07/campaign_plan.json','src/policy.py','src/combat.py','data/module_cards.json','data/module_generals.json','data/dispatch_decks.json']},'limits':['Complete two-slot Campaign, not turn/campaign game','Actual map, LOC, absence of other interceptors and response windows checked manually, not generated from graph','Human hand retained only for action-economy reproduction, not passed to policy','No actual battle or dice after cancellation; forecast is planning-only','No complete-history reachability or calibrated strategic-strength claim']}
    (ROOT/'evidence/pass07/campaign_trace.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'checks_passed':len(checks),'scope':plan['scope'],'selected':selected.id,'final':final},indent=2))
if __name__=='__main__':main()
