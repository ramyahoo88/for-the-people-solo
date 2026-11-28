"""Bounded ordinary, unopposed land-Division execution (GMT2024 5/6).

No candidate generation, intermediate drops/pickups, combat, capture consequences
or response executor is supplied. A scoped implemented passage provider is
mandatory; absent/unknown information atomically blocks rather than assumes peace.
"""
from copy import deepcopy
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from .graph import MapGraph, GraphNotReady
from .state import RulesBlocked, WorldState, SIDES
from .turns import TurnDriver, CardAuthorization, EffectReceipt, CARDS

UNION_STATES=frozenset({'DC','Delaware','Illinois','Indiana','Maryland','New Jersey','Ohio','Pennsylvania'})


@dataclass(frozen=True)
class DivisionPlan:
    side:str
    card_number:int
    infantry:int
    route:tuple[str,...]
    edge_ids:tuple[str,...]
    modes:tuple[str,...]
    movement_allowance:int
    rail_bonus:bool
    pre_state_hash:str
    reserved_state_hash:str
    graph_hash:str


@dataclass(frozen=True)
class UnopposedPassage:
    """Implemented provider's exact route/state audit, not a generic safe=True.

    checked_enemy_spaces must cover every current enemy force with generals or
    an Army. The provider must genuinely assess their legal interception against
    this route. Its certificate does not make omitted graph/rule work complete.
    """
    state_hash:str
    route:tuple[str,...]
    edge_ids:tuple[str,...]
    checked_enemy_spaces:tuple[str,...]
    eligible_interceptors:tuple[str,...]
    source_sections:tuple[str,...]
    evidence:str
    implemented:bool=True


def _graph_hash(graph):
    return sha256(json.dumps({'nodes':graph.nodes,'edges':graph.edges},sort_keys=True,separators=(',',':')).encode()).hexdigest()


def _ordered(value,label):
    if isinstance(value,(str,bytes)) or not isinstance(value,Sequence):
        raise ValueError(label+' must be an ordered sequence')
    return tuple(value)


def _enemy_sp(state,side,name):
    enemy='CSA' if side=='USA' else 'USA';s=state.spaces[name]
    return s.infantry[enemy]+sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side']==enemy)


def _fort(state,side,name):
    s=state.spaces[name];enemy='CSA' if side=='USA' else 'USA'
    return s.fort==enemy or (s.coastal_fort and s.control==enemy)


def _state_controller(state,space):
    if space.state in UNION_STATES:return 'USA'
    if space.state not in state.state_control:
        raise RulesBlocked('State control is unknown',subsystem='division_state_control',details={'state':space.state})
    return state.state_control[space.state]


def _source_floor(state,side,origin,amount):
    s=state.spaces[origin];remaining=s.infantry[side]-amount
    total=remaining+sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side']==side)
    generals=[g for g in s.generals if state.generals[g]['side']==side]
    if s.army is not None:
        if state.armies[s.army]['side']!=side:
            raise ValueError('Division source has an enemy Army')
        if total==0:
            raise RulesBlocked('Legal last-SP detachment needs real Army elimination/SW effects',subsystem='army_elimination')
        invalid=len(generals)>total+3
    else:
        invalid=len(generals)>total+1 or (generals and total==0 and not(s.fort==side or s.coastal_fort))
    if invalid:
        raise RulesBlocked('Division requires unsupported general-support repair by move end',subsystem='organizational_repair')


def prepare_division_move(state:WorldState,graph:MapGraph,side:str,card_number:int,
                          infantry:int,route,edge_ids,*,modes=None)->DivisionPlan:
    state.validate()
    if side not in SIDES:raise ValueError('Actual faction required')
    if state.game_over or state.phase!='strategy' or state.current_side!=side or state.deck.resolving:
        raise ValueError('Division needs its actual normal Strategy round')
    if card_number not in CARDS or card_number not in state.hands[side]:raise ValueError('Real held OC required')
    if type(infantry) is not int or not 1<=infantry<=3:raise ValueError('Ordinary Division moves1-3 infantry')
    if CARDS[card_number]['ops']<infantry:raise ValueError('OC cannot pay for this many Division infantry')
    if side=='USA' and card_number==14:
        raise RulesBlocked('Union Red River needs its printed consequence',subsystem='red_river')
    route=_ordered(route,'Route');edge_ids=_ordered(edge_ids,'Edge IDs')
    if len(route)<2 or len(edge_ids)!=len(route)-1 or any(n not in state.spaces for n in route):
        raise ValueError('Route needs actual adjacent named endpoints and one exact edge ID per step')
    if len(set(route))!=len(route):
        raise RulesBlocked('Loops/return-to-source organizational repairs are outside this bounded executor',subsystem='division_loop')
    origin=route[0]
    if state.spaces[origin].infantry[side]<infantry:raise ValueError('Source lacks the actual moving infantry')
    _source_floor(state,side,origin,infantry)
    records={e['source_record_id']:e for e in graph.edges}
    chosen=[]
    requested=None if modes is None else _ordered(modes,'Modes')
    if requested is not None and len(requested)!=len(edge_ids):raise ValueError('One mode per route step required')
    for i,(a,b,eid) in enumerate(zip(route,route[1:],edge_ids)):
        e=records.get(eid)
        if e is None or {a,b}!={e['a'],e['b']}:raise ValueError('Exact edge record does not connect the ordered step')
        if e.get('reviewed') is not True:raise RulesBlocked('Unreviewed map connection',subsystem='division_graph')
        if e.get('ordinary_strategy_movement') is False:raise ValueError('This connection forbids ordinary Strategy movement')
        if e.get('restrictions'):
            raise RulesBlocked('Restricted special connection has no ordinary Division permission',subsystem='division_special_connection')
        available=[]
        for m in ('rail','road'):
            if m in e['modes']:
                try:
                    if graph.available(e,m,state.turn):available.append(m)
                except GraphNotReady as exc:raise RulesBlocked(str(exc),subsystem='division_graph') from exc
        mode=requested[i] if requested is not None else next(iter(available),None)
        if mode not in available:raise ValueError('Route mode is not an available ordinary land connection at this date')
        chosen.append(mode)
        bars=e.get('blue_bar_at_endpoints',{})
        if any(type(bars.get(n)) is not bool for n in (a,b)):
            raise RulesBlocked('Directional river-crossing metadata is unknown',subsystem='division_crossing')
        target=state.spaces[b];enemy='CSA' if side=='USA' else 'USA'
        if bars[b] and _fort(state,side,b):raise ValueError('Cannot cross a river to enter an enemy fort; exit is different')
        if _enemy_sp(state,side,b):raise RulesBlocked('Battle/overrun and all responses are unimplemented',subsystem='division_battle')
        if _fort(state,side,b):raise RulesBlocked('Enemy fort capture/removal consequences are unimplemented',subsystem='division_fort_capture')
        if any(state.generals[g]['side']==enemy for g in target.generals):
            raise RulesBlocked('Enemy general retreat/removal needs its actual procedure',subsystem='division_general_capture')
        if state.capitals.get(enemy)==b:raise RulesBlocked('Capital flight effects are unimplemented here',subsystem='capital_capture')
        if target.control not in {None,side} and _state_controller(state,target)!=side:
            raise ValueError('5.42 forbids enemy-controlled entry in enemy/neutral state')
    if state.spaces[route[-1]].naval_weapons:
        raise RulesBlocked('Endpoint naval-weapon consequences are unimplemented here',subsystem='naval_weapon_capture')
    bonus=all(m=='rail' for m in chosen) and all(state.spaces[n].control==side for n in route)
    allowance=7 if bonus else 5
    if len(edge_ids)>allowance:raise ValueError('Division exceeds5 spaces, or7 only for entire friendly rail')
    reserved=state.clone();reserved.deck.reserve(side,card_number,'OC',kind='normal')
    return DivisionPlan(side,card_number,infantry,route,edge_ids,tuple(chosen),allowance,bonus,
                        state.canonical_hash(),reserved.canonical_hash(),_graph_hash(graph))


def _query(provider,state,*args,subsystem):
    before=state.canonical_hash();result=provider(state,*args)
    if state.canonical_hash()!=before:raise RulesBlocked('Rules provider mutated the uncommitted state',subsystem=subsystem)
    return result


def _potential_interceptors(state,enemy):
    return tuple(sorted(n for n,s in state.spaces.items() if
        (s.infantry[enemy] or any(state.cavalry[c]['side']==enemy for c in s.cavalry)) and
        (s.army is not None or any(state.generals[g]['side']==enemy for g in s.generals))))


def play_prepared_division(driver:TurnDriver,graph:MapGraph,plan:DivisionPlan,
                           passage_provider=None,*,naval_control=None)->EffectReceipt:
    state=driver.state
    if not isinstance(plan,DivisionPlan):raise TypeError('Use a prepared DivisionPlan')
    if state.canonical_hash()!=plan.pre_state_hash or _graph_hash(graph)!=plan.graph_hash:
        raise RulesBlocked('Prepared Division action is stale',subsystem='stale_division_action')
    rebuilt=prepare_division_move(state,graph,plan.side,plan.card_number,plan.infantry,
                                  plan.route,plan.edge_ids,modes=plan.modes)
    if rebuilt!=plan:raise RulesBlocked('Division plan/source bindings changed',subsystem='stale_division_action')
    if state.scenario=='campaign' and state.sw['CSA']['value']<=0:
        raise RulesBlocked('Existing instant Campaign ending must be adjudicated',subsystem='victory_checkpoint')

    def effect(work):
        if work.canonical_hash()!=plan.reserved_state_hash:raise RulesBlocked('Reserved action changed',subsystem='stale_division_action')
        side=plan.side;enemy='CSA' if side=='USA' else 'USA'
        if work.hands[enemy]:
            raise RulesBlocked('Unmodeled hidden land interrupts require an actual response executor',subsystem='division_responses')
        if passage_provider is None:
            raise RulesBlocked('No implemented route-specific interception/passage provider',subsystem='division_responses')
        cert=_query(passage_provider,work,plan,subsystem='division_response_query')
        if (not isinstance(cert,UnopposedPassage) or cert.implemented is not True or
            cert.state_hash!=work.canonical_hash() or cert.route!=plan.route or cert.edge_ids!=plan.edge_ids or
            tuple(sorted(cert.checked_enemy_spaces))!=_potential_interceptors(work,enemy) or
            not cert.source_sections or not cert.evidence):
            raise RulesBlocked('Passage certificate does not bind all actual route/interceptor facts',subsystem='division_responses')
        if cert.eligible_interceptors:
            raise RulesBlocked('A possible actual interception needs its response/roll/battle handler',subsystem='division_interception')
        records={e['source_record_id']:e for e in graph.edges};crossings=[]
        for a,b,eid in zip(plan.route,plan.route[1:],plan.edge_ids):
            e=records[eid];bars=e['blue_bar_at_endpoints']
            if side=='CSA':
                for n in (a,b):
                    if not bars[n]:continue
                    if naval_control is None:raise RulesBlocked('Crossed port needs actual Union naval control',subsystem='division_naval_control')
                    context={**deepcopy(e),'movement_from':a,'movement_to':b,'crossed_endpoint':n,
                             'crossing_direction':'exit' if n==a else 'entry'}
                    answer=_query(naval_control,work,n,context,subsystem='division_naval_query')
                    if answer is None:raise RulesBlocked('Crossed port Union naval control unknown',subsystem='division_naval_control')
                    if type(answer) is not bool:raise TypeError('Naval control is True/False/None')
                    if answer:raise ValueError('Confederate cannot cross a Union-controlled river on entry OR exit')
                    crossings.append({'port':n,'union_naval_control_at_crossed_bar':False,'edge_id':eid,
                                      'from':a,'to':b,'direction':context['crossing_direction']})
        # Moving payload is constant: no intermediate pickup/drop or PC change.
        work.spaces[plan.route[0]].infantry[side]-=plan.infantry
        work.spaces[plan.route[-1]].infantry[side]+=plan.infantry
        work.validate()
        return EffectReceipt(f'division-{plan.route[0]}-{plan.route[-1]}',
            ('5.11-5.15','5.41-5.44','5.91-5.93','6.24-6.26'),details={
                'plan':asdict(plan),'passage':asdict(cert),'crossing_checks':crossings,
                'payload':plan.infantry,'steps':len(plan.edge_ids),'movement_allowance':plan.movement_allowance,
                'endpoint_army':work.spaces[plan.route[-1]].army,'pc_changed':False,'sp_picked_up':0,
                'scope':'Bounded explicit unopposed land Division; no candidate policy, drops, combat or full-game claim'})
    return driver.play_normal(plan.side,plan.card_number,'OC',effect,
                             authorization=CardAuthorization(minimum_ops=plan.infantry,source_sections=('5.41',)))
