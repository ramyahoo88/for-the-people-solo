"""Actual7.62 Union naval retreat destinations and whole-force displacement.

This is the retreat procedure, not a normal3OC naval action. Whole forces
retreat under7.61; no card, extra movement or invented three-SP limit is added.
The failed-amphibious-assault return to its actual origin remains in battle.py.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json

from .state import WorldState, RulesBlocked
from .graph import MapGraph
from .naval import NavalResolver
from .responses import RetreatCandidate, RetreatChoices

ORIGINAL_UNION_GEOGRAPHY = frozenset({
    'DC','Delaware','Illinois','Indiana','Maryland','New Jersey','Ohio','Pennsylvania'})


def _sp(state, side, space):
    s=state.spaces[space]
    return s.infantry[side]+sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side']==side)


def _supply(loc, state, name):
    if loc is None:
        raise RulesBlocked('7.62 destination needs actual LOC evidence',subsystem='naval_retreat_supply')
    probe=state.clone(density=False)   # mid-battle: 7.6 has not yet repaired the general limits
    before=probe.canonical_hash()
    raw=loc(probe,'USA',name)
    if before!=probe.canonical_hash():
        raise RulesBlocked('Retreat LOC query mutated the board',subsystem='naval_retreat_supply')
    if hasattr(raw,'to_dict'):raw=raw.to_dict()
    if isinstance(raw,dict):
        value={'supplied':True,'out_of_supply':False,'unknown':None}.get(raw.get('status'))
    else:value=raw
    if value is not None and type(value) is not bool:
        raise ValueError('Actual supply must be true,false orunknown')
    return value


def _route_id(route):
    digest=sha256(json.dumps(asdict(route),sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return 'naval7.62:'+digest


def naval_retreat_choices(state:WorldState,graph:MapGraph,side:str,battle_space:str,
                          attacker_origin:str,loc)->RetreatChoices:
    """Enumerate all displayed water routes to supplied original-Union ports.

    The actual occupied origin need not already have a Union PC. A retreat can
    never enter the attacker's approach or a surviving enemy force/fort.
    Missing route/supply information raises rather than returns a fake complete
    empty menu. All legal naval alternatives are Priority1 and Union-chosen.
    """
    # Mid-battle: casualties are in, but the 5.29/5.34 general limits are
    # repaired only after the retreat (7.6), so they are not checked here.
    state.validate(density=False)
    if side not in {'USA','CSA'} or battle_space not in state.spaces or attacker_origin not in state.spaces:
        raise ValueError('Actual side and battle/approach spaces required')
    if side=='CSA':
        return RetreatChoices(side,battle_space,attacker_origin,state.canonical_hash(),(),True,('7.62',))
    props=graph.nodes.get(battle_space,{}).get('properties',{})
    if props.get('port') is not True:
        if props.get('port') is None:
            raise RulesBlocked('Retreat origin port identity unknown',subsystem='naval_retreat_origin')
        return RetreatChoices(side,battle_space,attacker_origin,state.canonical_hash(),(),True,('7.62',))
    resolver=NavalResolver(state,graph)
    if not resolver.complete_port_inventory:
        raise RulesBlocked('Naval retreat port/route inventory incomplete',subsystem='naval_retreat_graph')
    candidates=[];unknown=[]
    for name in sorted(resolver.port_stations):
        s=state.spaces[name]
        if name in {battle_space,attacker_origin} or s.state not in ORIGINAL_UNION_GEOGRAPHY:
            continue
        if s.control!='USA' or _sp(state,'CSA',name) or s.fort=='CSA':
            continue
        if s.coastal_fort and s.control!='USA':continue
        route=resolver.assess_route('USA',battle_space,name,purpose='retreat')
        if route.status=='unknown':
            unknown.append({'space':name,'rule':'route','reason':route.reason});continue
        if route.status!='allowed':continue
        #A retreat may not pass an ironclad/fort. The route layer permits entry
        #as a normal-assault destination, so exclude an enemy weapon here too.
        if resolver._weapons(name) is not False:
            unknown.append({'space':name,'rule':'destination_weapon'});continue
        supplied=_supply(loc,state,name)
        if supplied is None:
            unknown.append({'space':name,'rule':'LOC'});continue
        if not supplied:continue
        candidates.append(RetreatCandidate(name,_route_id(route),'naval',1,'USA',True,True))
    if unknown:
        raise RulesBlocked('Complete7.62 alternatives require unresolved facts',
                           subsystem='naval_retreat_options',details={'unknown':unknown})
    return RetreatChoices(side,battle_space,attacker_origin,state.canonical_hash(),
                          tuple(candidates),True,('7.61','7.62','6.11','6.2'))


def execute_naval_retreat(state:WorldState,graph:MapGraph,formation:dict,battle_space:str,
                          attacker_origin:str,selected:RetreatCandidate,loc,*,context=None)->dict:
    """Move the actual whole defeated/prebattle force along a fresh7.62 route.

    Called inside battle's uncommitted clone. A second clone keeps this helper
    atomic too. Two-Army consolidation remains an explicit shared-merge gate.
    """
    side=formation.get('side')
    if side!='USA' or not isinstance(selected,RetreatCandidate) or not selected.naval:
        raise ValueError('Actual selected Union naval retreat required')
    choices=naval_retreat_choices(state,graph,side,battle_space,attacker_origin,loc)
    if selected not in choices.candidates:
        raise ValueError('Selected naval retreat is stale or no longer legal')
    s=state.spaces[battle_space]
    actual_gens={g for g in s.generals if state.generals[g]['side']==side}
    actual_cav={c for c in s.cavalry if state.cavalry[c]['side']==side}
    army=s.army if s.army and state.armies[s.army]['side']==side else None
    if (formation.get('infantry')!=s.infantry[side] or set(formation.get('generals',()))!=actual_gens or
        set(formation.get('cavalry',()))!=actual_cav or formation.get('army')!=army):
        raise ValueError('7.61 naval retreat must carry the whole actual force')
    if _sp(state,side,battle_space)<1:raise ValueError('No surviving actual force to retreat')
    route=NavalResolver(state,graph).assess_route('USA',battle_space,selected.destination,purpose='retreat')
    if route.status!='allowed' or _route_id(route)!=selected.edge_id:
        raise RulesBlocked('Selected naval route changed',subsystem='stale_naval_retreat')
    work=state.clone(density=False);force=deepcopy(formation);force['space']=battle_space
    from .military import relocate_formation,_final_membership
    from .battle import _repair_density
    transactions=[]
    if force.get('army') and work.spaces[selected.destination].army is not None:
        raise RulesBlocked('Naval two-Army retreat needs actual5.24 consolidation before transfer',subsystem='army_merge')
    relocate_formation(work,force,battle_space,selected.destination)
    _final_membership(work,force,selected.destination,transactions,floor=False)
    _repair_density(work,selected.destination,'USA',context or {})
    work.validate(density=False)   # the battle checks every general limit once 7.6 is done
    state.replace_with(work)
    formation.update(force)
    return {'destination':selected.destination,'route':route.to_dict(),'whole_force':deepcopy(force),
            'additional_loss':0,'sw_transactions':transactions,'source_sections':['7.61','7.62'],
            'card_payments':0,'normal_plays_added':0}
