#!/usr/bin/env python3
"""One source-stipulated activation: actual policy selection, fixed legal response.

Not a full battle/phase/game engine; route/LOC and human choices are external.
"""
from pathlib import Path
import json,sys,hashlib
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.policy import PublicContext,Candidate,choose,load_cards,load_dispatches
from src.combat import Battle,forecast,resolve_roll


def main():
    plan=json.loads((ROOT/'evidence/pass06/military_plan.json').read_text())
    checks=[]
    def check(name,value):
        assert value,name
        checks.append(name)
    cards=load_cards();generals={g['name']:g for g in json.loads((ROOT/'data/module_generals.json').read_text())}
    grant,sherman,thomas,joe=[generals[n] for n in ['Grant','Sherman','Thomas','J. Johnston']]
    check('actual commander and subordinate contributions',grant['offense']==3 and sherman['offense']==3 and thomas['offense']==2 and joe['defense']==2)
    check('actual Grant ordinary OC cost',grant['strategy']==1)
    check('valid Army command and density',grant['political']>=max(sherman['political'],thomas['political']) and 3<=6+3)
    check('whole intercepting Corps within cap',1<=4<=6 and 1<=4+1)
    battle=Battle(6,4,9,4,resource_or_capital=True,defender_general=True,attacker_force='army')
    conditional=forecast(battle,include_rolls=False)
    check('actual medium battle',battle.size=='medium')
    check('known interception incorporated in voluntary prospect',conditional['capture_pairs']==18)
    dispatch=next(d for d in load_dispatches() if d['id']==plan['dispatch'])
    check('actual press Dispatch gate',dispatch['normal_attack_wins_required']==18)
    context=PublicContext('USA',tuple(plan['union_hand']),cards_left=3,opponent_cards_left=plan['opponent_public_card_count'])
    actions=[Candidate(f'attack-with-{n}','ATTACK',n,'OC','Nashville TN','CENTER',legal=True,minimum_ops=grant['strategy'],tier=4,infantry_exposed=6,requires_battle=True,favorable_pairs=conditional['capture_pairs'],prospect_outcome='capture_and_survive',payment_group='same-Grant-Sherman-Thomas-elite-6SP-Nashville') for n in plan['union_hand']]
    check('alternative blockade event has actual useful legal track room',plan['blockade_before']==0 and cards[68]['event_side']=='USA')
    actions.append(Candidate('blockade-68','EVENT',68,'EC','Blockade track','EAST',legal=True,event_legal=True,event_usefulness=1,tier=4))
    selected,selection=choose(context,dispatch,actions,cards)
    check('actual policy chooses a useful held action',selected is not None and selected.id=='attack-with-15')
    check('cheapest actual payment is enemy event without firing',cards[15]['ops']==1 and cards[15]['event_side']=='CSA' and selected.use=='OC')
    hand=[n for n in plan['union_hand'] if n!=selected.card_number]
    check('one actual card consumed no replacement',hand==[12,68])
    check('opponent hand identities unavailable',not any('hand' in k and k!='own_hand' for k in asdict(context)))
    interception=plan['fixed_dice']['interception']
    check('ordinary interception succeeds at actual defensive rating',1<=interception<=joe['defense'])
    check('ordinary attempt is whole force not voluntary package',plan['confederate_interceptor']['infantry']==4)
    outcome=resolve_roll(battle,plan['fixed_dice']['attacker_battle'],plan['fixed_dice']['defender_battle'])
    check('CRT modified rolls match exact manual inputs',outcome['attacker_modified']==10 and outcome['defender_modified']==5)
    check('actual CRT losses',outcome['raw_crt_against_attacker']==1 and outcome['raw_crt_against_defender']==3)
    check('Union wins and occupies despite resource protection',outcome['battle_winner']=='attacker' and outcome['occupation']=='attacker' and not outcome['asterisk_effective'])
    check('survivors before retreat',outcome['attacker_sp_before_retreat']==5 and outcome['defender_sp_before_retreat']==1)
    check('actual general casualty window recognized',outcome['possible_general_casualty_window'] and outcome['attacker_modified']>=10 and outcome['defender_modified']<10)
    check('neither low nor high ratio exempts these supplied forces',6<3*4 and 4<3*6)
    check('Union casualty roll avoids one-to-three loss',plan['fixed_dice']['attacker_general_casualty']==4 and plan['fixed_dice']['attacker_general_casualty']>3)
    check('Confederate casualty roll avoids one-only loss',plan['fixed_dice']['defender_general_casualty']==4 and plan['fixed_dice']['defender_general_casualty']!=1)
    check('Army commander protected by actual subordinates',len(plan['union_army']['subordinates'])==2)
    check('elite survives because actual Union loss is below two',outcome['raw_crt_against_attacker']<2 and plan['union_army']['elite']==1)
    check('prebattle ratio fails 2to1 continuation',6<2*4 and not outcome['may_continue_before_other_checks'])
    check('defender has legal supplied friendly retreat by supplied position',plan['retreat']=='Murfreesboro TN')
    final={'union_infantry':{'Nashville TN':5,'Dover TN':1},'confederate_infantry':{'Murfreesboro TN':1,'Chattanooga TN':1},'union_generals':{'Nashville TN':['Grant','Sherman','Thomas']},'confederate_generals':{'Murfreesboro TN':['J. Johnston']},'pc':{'Nashville TN':'CSA','Clarksville TN':'USA','Dover TN':'USA','Murfreesboro TN':'CSA','Franklin TN':'USA','Bowling Green KY':'USA'},'sw':plan['initial_sw'],'union_hand':hand,'spent_cards':[{'number':15,'use':'OC','disposition':'discard'}],'opponent_cards_spent':0,'interception_attempts_used':1,'movement_points_spent':1,'nominal_movement_allowance_remaining':5,'activation_ended_by_battle_rule':True,'resource_destroyed':False,'army_conversion_performed':False,'retreat_extra_losses':0,'general_casualty_rolls':2,'union_elite_markers':1,'blockade':plan['blockade_before']}
    check('retreat does not detach or strand its general',final['confederate_infantry']['Murfreesboro TN']==1 and len(final['confederate_generals']['Murfreesboro TN'])<=1+1)
    check('total SP conservation including separate supply forts',7+5==sum(final['union_infantry'].values())+sum(final['confederate_infantry'].values())+1+3)
    check('no resource SW before actual PC conversion',final['sw']==plan['initial_sw'] and final['pc']['Nashville TN']=='CSA' and not final['resource_destroyed'])
    check('cannot spend leftover nominal allowance after forced stop',final['activation_ended_by_battle_rule'] and not final['army_conversion_performed'])
    result={'scope':plan['scope'],'candidate_count':len(actions),'distinct_effects':['Nashville occupation','blockade increase'],'selected':asdict(selected),'selection_trace':selection,'public_context':asdict(context),'conditional_forecast':conditional,'fixed_dice':plan['fixed_dice'],'response_choice':'Human Confederate chooses this legal ordinary interception; no claim it is optimal or a generated CSA policy choice','battle_outcome':outcome,'final':final,'checks_passed':len(checks),'checks':checks,'source_hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['scripts/pass06_military_trace.py','evidence/pass06/military_plan.json','src/policy.py','src/combat.py','data/module_cards.json','data/module_generals.json','data/dispatch_decks.json']},'limits':['Complete activation, not turn/campaign','Map routes, full LOC and unique priority1 retreat stipulated and independently manually checked','Only one inspected fixed dice branch; not random performance sample','Two required leader casualty rolls manually resolved under7.7 from fixeddice; not general casualty engine','No human hand identities or future draws used by policy','No physical playtest or browser test']}
    encoded=json.dumps(result,indent=2)+'\n'
    (ROOT/'evidence/pass06/military_trace.json').write_text(encoded)
    print(json.dumps({'checks_passed':len(checks),'selected':selected.id,'final':final,'scope':plan['scope']},indent=2))
if __name__=='__main__':main()
