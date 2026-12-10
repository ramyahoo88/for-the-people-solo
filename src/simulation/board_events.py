"""Paid, atomic board-event adapters for the developing simulator.

These handlers execute explicit legal choices; they do not choose the bot's
targets or make a full game ready. A printed fixed quantity must be satisfied
unless that event explicitly loses unavailable reinforcements. Queries use the
live uncommitted position, and missing naval/LOC/consequence facts stop play.
Sources: supplied card faces, publisher card manifest, GMT2024 4.24/4.27,
4.4, 6.7/6.8, 7.51, 11.3D and 12.4. Commercial art is not distributed here.
"""
from __future__ import annotations

from collections import Counter, deque
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
import json
import random
from typing import Callable

from .graph import MapGraph, GraphNotReady
from .phases import COASTAL_PORTS, VALLEY, _capture_coastal, _sw
from .political_action import _remove_weapons
from .state import WorldState, RulesBlocked, SIDES
from .supply import BR_PORTS, SupplyResult
from .turns import CARDS, CardAuthorization, EffectReceipt, TurnDriver


# Existing scalar events remain owned by events.py/event_adapter.py. The new
# registry states supported identities/branches, not complete-game coverage.
BOARD_EVENT_IDS = frozenset({
    2, 5, 9, 10, 11, 13, 17, 20, 21, 22, 23, 24, 25, 26, 27, 28,
    29, 30, 31, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44,
    46, 47, 51, 53, 54, 55, 56, 60, 61, 65, 79, 80, 81, 82,
    106, 109, 113, 114, 117, 118, 119, 123, 125, 126,
})
from .events_more import EXTRA_EVENT_IDS, apply_extra_event
BOARD_EVENT_IDS = BOARD_EVENT_IDS | EXTRA_EVENT_IDS
PORT_REINFORCEMENTS = {17: 3, 21: 3, 23: 2, 26: 2, 106: 3}
RANDOM_DISCARD = frozenset({25, 27, 119, 125})
IRONCLADS = frozenset({'ironclad', 'virginia', 'arkansas', 'tennessee'})
TORPEDOES = frozenset({'torpedo', 'torpedoes'})
HUNLEY = frozenset({'hunley', 'submarine'})
# Complete blue-bottom Pro-Union symbol inventory on the supplied2014 map.
# Legend and all original-CSA node bottoms inspected in pass13. Canonical
# module name 'Morgantown' denotes the map's printed Morganton, NC space.
PRO_UNION_SPACES = frozenset({'Clinton','Cleveland, TN','Knoxville','Rodgersville',
                             'Morgantown','Greenville, SC','Spartanburg','Alston'})
PRO_UNION_SOURCE_MAP_SHA256 = 'be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99'


@dataclass(frozen=True)
class BoardEventContext:
    """Actual rule services, never strategic information from the other hand.

    ``loc`` returns a witnessed SupplyResult. ``port_open`` must establish real
    blockade-runner eligibility on the current position, or return unknown.
    ``loss_selector`` receives ONLY the chooser's fresh public_view and the
    number/affected faction/count; it must return ordered infantry locations.
    ``infantry_loss`` may implement real Army/general consequences; its default
    supports only losses leaving a valid physical organization.
    """
    graph: MapGraph | None = None
    loc: Callable | None = None
    port_open: Callable | None = None
    loss_selector: Callable | None = None
    infantry_loss: Callable | None = None
    card114_text_profile: str = 'module_face_washington_dc'


@dataclass(frozen=True)
class BoardEventPlan:
    side: str
    card_number: int
    choices_json: str
    pre_state_hash: str
    reserved_state_hash: str
    card_face_sha256: str
    source_disposition: str

    @property
    def choices(self):
        return json.loads(self.choices_json)


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


def _norm(kind):
    return str(kind).lower().replace('css ', '').replace('_', ' ')


def _ordered(value, label):
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(label + ' must be an ordered sequence')
    result = tuple(value)
    if any(not isinstance(n, str) for n in result):
        raise ValueError(label + ' must contain space names')
    return result


def _targets(state, value, label='targets', *, distinct=False):
    result = _ordered(value, label)
    if any(n not in state.spaces for n in result):
        raise ValueError(label + ' references an absent physical space')
    if distinct and len(result) != len(set(result)):
        raise ValueError(label + ' needs distinct actual spaces')
    return result


def _choice_keys(choices, permitted):
    if not isinstance(choices, Mapping):
        raise ValueError('Event choices must be a mapping')
    unknown = set(choices) - set(permitted)
    if unknown:
        raise ValueError('Unsupported choices may not be silently ignored: ' + ','.join(sorted(unknown)))


def _pure(query, state, *args, subsystem):
    if query is None:
        raise RulesBlocked('Required live rule service is unavailable', subsystem=subsystem)
    before = state.canonical_hash()
    answer = query(state, *args)
    if before != state.canonical_hash():
        raise RulesBlocked('A rule query mutated the position', subsystem=subsystem)
    return answer


def _props(ctx, name):
    if ctx.graph is None:
        raise RulesBlocked('Event needs sourced physical-space properties', subsystem='event_map')
    node = ctx.graph.nodes.get(name)
    if not node or node.get('reviewed') is not True:
        raise RulesBlocked('Event target has no reviewed map properties', subsystem='event_map', details={'space': name})
    return node['properties']


def _property(ctx, name, key):
    value = _props(ctx, name).get(key)
    if value is None:
        raise RulesBlocked('Required map property remains unknown', subsystem='event_map', details={'space':name,'property':key})
    return value


def _unionist(ctx,name):
    # East/West partitions did not encode this property. The complete reviewed
    # symbol inventory supplies it; no generic missing-property=False rule.
    declared=_props(ctx,name).get('unionist_space')
    answer=name in PRO_UNION_SPACES
    if declared is not None and declared is not answer:
        raise RulesBlocked('Map unionist property contradicts the reviewed symbol inventory',subsystem='event_map',details={'space':name})
    return answer


def _total(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == side)


def _enemy_fort(state, side, name):
    s = state.spaces[name]
    return s.fort == _enemy(side) or (s.coastal_fort and s.control == _enemy(side))


def _no_enemy(state, side, name):
    if _total(state, _enemy(side), name) or _enemy_fort(state, side, name):
        raise ValueError('4.27 forbids reinforcement in an enemy-occupied SP/fort space')


def _loc(state, ctx, side, name, details):
    result = _pure(ctx.loc, state, side, name, subsystem='event_loc')
    if not isinstance(result, SupplyResult):
        raise RulesBlocked('Event LOC must have an explicit SupplyResult witness', subsystem='event_loc')
    details.setdefault('loc_checks', []).append({'side':side,'space':name,'result':result.to_dict()})
    if result.status == 'unknown':
        raise RulesBlocked('Event target LOC is unknown', subsystem='event_loc', details={'space':name})
    if result.status != 'supplied':
        raise ValueError('Event target has no required LOC')
    if not result.path or result.path[0] != name or result.source != result.path[-1] or any(n not in state.spaces for n in result.path):
        raise RulesBlocked('Event LOC proof has no matching path/source', subsystem='event_loc')


def _sw_delta(state, side, amount, cause, details):
    _sw(state, side, amount, cause, details.setdefault('sw_transactions', []))
    return _instant_campaign_end(state)


def _instant_campaign_end(state):
    if state.scenario == 'campaign' and state.sw['CSA']['value'] <= 0:
        state.game_over = True
        state.result = {'winner':'USA','rule':'17.21','checkpoint':'after_effect',
                        'reason':'Confederate SW reaches zero at the actual event effect'}
        return True
    if state.scenario == 'campaign' and not any(
            x.resource_value and not x.resource_destroyed for x in state.spaces.values()):
        # 17.22 is instant (an event such as Wilson's Raid can take the last
        # resource); 10.52 then closes every Blockade Runner port.
        state.game_over = True
        state.result = {'winner':'USA','rule':'17.22','checkpoint':'after_effect',
                        'reason':'All Confederate resource spaces destroyed, so every Blockade Runner port is closed (10.52)'}
        return True
    return False


def _friendly(state, side, name):
    if state.control_of(name) != side:
        raise ValueError('Event target must be friendly controlled')


def _csa_coastal_cap(state, name, amount):
    s = state.spaces[name]
    if s.coastal_fort and name != 'Fort Monroe' and _total(state,'CSA',name) + amount > 1:
        raise ValueError('6.83 Confederate coastal-fort garrison cannot exceed one SP')


def _add_infantry(state, side, name, amount, details):
    _no_enemy(state,side,name)
    if side == 'CSA':
        _csa_coastal_cap(state,name,amount)
    before = state.spaces[name].infantry[side]
    # An enemy general alone in the space (no SP) is displaced (5.74).
    from .military import _displace_enemy_generals
    _displace_enemy_generals(state, side, name, details.setdefault('entries', []))
    state.spaces[name].infantry[side] += amount
    details.setdefault('infantry_added', []).append({'side':side,'space':name,'amount':amount,'before':before,'after':before+amount})


def _safe_loss(state, side, name, amount):
    s = state.spaces[name]
    if amount > s.infantry[side]:
        raise ValueError('Event removes actual infantry only; no cavalry substitution')
    s.infantry[side] -= amount
    try:
        state.validate()
    except (ValueError, RulesBlocked) as exc:
        raise RulesBlocked('Infantry loss requires the actual Army/general consequence adapter',
                           subsystem='event_force_loss', details={'space':name,'reason':str(exc)}) from exc


def _losses(state, ctx, side, locations, count, details, *, distinct=False, no_last=False):
    locations = _targets(state,locations,'infantry losses',distinct=distinct)
    if len(locations) != count:
        raise ValueError('The printed fixed infantry loss must be allocated exactly')
    alloc = Counter(locations)
    for name, amount in alloc.items():
        current = state.spaces[name].infantry[side]
        if amount > current:
            raise ValueError('Selected loss exceeds actual infantry; cavalry is ineligible under4.24')
        if no_last and _total(state,side,name) - amount < 1:
            raise ValueError('The event cannot remove the last SP in this space')
    for name, amount in alloc.items():
        if ctx.infantry_loss is None:
            _safe_loss(state,side,name,amount)
        else:
            before = state.spaces[name].infantry[side]
            total_before = state.total_infantry(side)
            result = ctx.infantry_loss(state,side,name,amount,cause='event')
            if state.spaces[name].infantry[side] != before - amount or state.total_infantry(side) != total_before - amount:
                raise RulesBlocked('Infantry consequence adapter did not remove exactly the selected real infantry',subsystem='event_force_loss')
            details.setdefault('loss_consequences',[]).append(result)
        details.setdefault('infantry_removed',[]).append({'side':side,'space':name,'amount':amount})
        if _instant_campaign_end(state):
            details['terminal_before_later_losses']=True
            return True
    return False


def _selected_losses(state, ctx, choices, number, affected, chooser, count):
    if 'losses' in choices:
        if choices.get('loss_selector_side') != chooser:
            raise ValueError('Loss allocation must identify the actual printed chooser')
        return choices['losses']
    if ctx.loss_selector is None:
        raise RulesBlocked('The actual casualty chooser needs a decision',subsystem='event_loss_selection',
                           details={'card':number,'affected':affected,'chooser':chooser,'count':count})
    # Only this real chooser's hand is visible to its own policy. Neither hand
    # identities nor the future die/order are passed to the other faction.
    return ctx.loss_selector(state.public_view(chooser),number,affected,count)


def _pc_allowed(state, ctx, side, name):
    s = state.spaces[name]
    if _total(state,_enemy(side),name):
        raise ValueError('Event PC target contains enemy SPs')
    if _enemy_fort(state,side,name):
        raise ValueError('11.3D event PC cannot destroy an enemy fort')
    if state.capitals.get(_enemy(side)) == name:
        raise ValueError('11.3D event PC cannot displace a national capital')
    value = _property(ctx,name,'resource_value')
    if side == 'USA' and value > 0 and not s.resource_destroyed:
        raise ValueError('11.3D event PC cannot destroy a resource')
    if s.coastal_fort and s.control != side:
        raise ValueError('11.3D event PC cannot capture a coastal fort')
    if side == 'USA':
        for fort,port in COASTAL_PORTS.items():
            if port == name and state.spaces[fort].control == 'CSA' and _total(state,'CSA',fort) == 0:
                raise ValueError('11.3D event PC cannot indirectly capture an ungarrisoned coastal fort')
    if s.control == side:
        raise ValueError('This target already has the event faction control')


def _place_pc(state, side, name, details):
    s = state.spaces[name]
    before = s.control
    s.pc = None if s.home_side == side else side
    if side == 'USA':
        _remove_weapons(state,name,details.setdefault('weapons_removed',[]))
    details.setdefault('pc_changes',[]).append({'space':name,'before':before,'after':s.control})


def _range_positive(state, ctx, origin, target, distance):
    if origin == target:
        return
    if ctx.graph is None:
        raise RulesBlocked('Event distance needs the sourced graph',subsystem='event_range')
    q=deque([(origin,0)]);seen={origin}
    while q:
        name,depth=q.popleft()
        if depth == distance:continue
        for mode in ('land','river','coastal'):
            try:
                neighbors=ctx.graph.structural_neighbors(name,mode=mode,turn=state.turn,ordinary_strategy_round=False)
            except GraphNotReady as exc:
                raise RulesBlocked(str(exc),subsystem='event_range') from exc
            for other,_ in neighbors:
                if other == target:return
                if other not in seen:seen.add(other);q.append((other,depth+1))
    raise RulesBlocked('No positive in-range path proved; incomplete graph cannot certify absence',subsystem='event_range',details={'origin':origin,'target':target,'distance':distance})


def _forts(state, ctx, side, targets, maximum, details, *, need_loc):
    targets=_targets(state,targets,'fort placements',distinct=True)
    if len(targets)>maximum:raise ValueError('Too many forts for this event branch')
    if len(targets)>state.available_forts[side]:raise ValueError('Physical fort counters unavailable')
    for name in targets:
        _friendly(state,side,name);_no_enemy(state,side,name)
        s=state.spaces[name]
        if s.fort is not None or s.coastal_fort:raise ValueError('No second fort can be built in a fort space')
        if need_loc:_loc(state,ctx,side,name,details)
    for name in targets:
        state.spaces[name].fort=side;state.available_forts[side]-=1
        details.setdefault('forts_placed',[]).append(name)


def _port_names(state):
    flags=getattr(state,'event_flags',{})
    return BR_PORTS if flags.get('st_marks_blockade_runner') else BR_PORTS-{'St. Marks'}


def _port_reinforcements(state,ctx,side,number,placements,count,details):
    placements=_targets(state,placements,'port placements',distinct=True)
    if len(placements)>count:raise ValueError('Too many printed port reinforcements')
    # A full printed allocation needs no negative proof about unused ports.
    # Missing facts elsewhere matter only when claiming SPs are unavailable.
    if len(placements)==count:
        for name in placements:
            if name not in _port_names(state):raise ValueError('Target is not an active blockade-runner port')
            _no_enemy(state,side,name)
            if number!=26:
                answer=_pure(ctx.port_open,state,name,subsystem='event_runner_port')
                if answer is None:raise RulesBlocked('Selected runner-port eligibility is unknown',subsystem='event_runner_port',details={'space':name})
                if type(answer) is not bool:raise ValueError('Port eligibility query must return true,false orunknown')
                if not answer:raise ValueError('Selected blockade-runner port is closed')
        for name in placements:_add_infantry(state,side,name,1,details)
        details['lost_unavailable_infantry']=0
        return
    eligible=[];unknown=[]
    for name in sorted(_port_names(state)):
        try:_no_enemy(state,side,name)
        except ValueError:continue
        # Cotton is King alone permits any actual runner port, even closed.
        if number==26:
            eligible.append(name);continue
        answer=_pure(ctx.port_open,state,name,subsystem='event_runner_port')
        if answer is None:unknown.append(name)
        elif type(answer) is not bool:raise ValueError('Port eligibility query must return true,false orunknown')
        elif answer:eligible.append(name)
    if unknown:
        raise RulesBlocked('Complete printed port/excess-loss eligibility remains unknown',subsystem='event_runner_port',details={'ports':unknown})
    required=min(count,len(eligible))
    if len(placements)!=required or any(n not in eligible for n in placements):
        raise ValueError('Allocate all available printed port reinforcements, one per eligible port')
    for name in placements:_add_infantry(state,side,name,1,details)
    details['lost_unavailable_infantry']=count-required
    details['eligible_runner_ports']=eligible


def _weapons(state,ctx,number,targets,details):
    targets=_targets(state,targets,'naval weapon placements',distinct=True)
    family='torpedo' if number==51 else 'hunley' if number==56 else 'ironclad'
    group=TORPEDOES if family=='torpedo' else HUNLEY if family=='hunley' else IRONCLADS
    maximum=6 if family=='torpedo' else 1 if family=='hunley' else 3
    count=3 if number==51 else 1
    if len(targets)!=count:raise ValueError('Allocate the actual printed naval-weapon quantity')
    already=sum(1 for s in state.spaces.values() for k,owner in s.naval_weapons.items() if owner=='CSA' and _norm(k) in group)
    if already+count>maximum:raise ValueError('Physical naval-weapon marker supply exhausted')
    for name in targets:
        _friendly(state,'CSA',name)
        if not(state.spaces[name].coastal_fort or _property(ctx,name,'port')):
            raise ValueError('6.7 naval weapon requires a port or coastal fort')
        if any(_norm(k) in group for k in state.spaces[name].naval_weapons):raise ValueError('One marker of this naval-weapon family per space')
    for name in targets:
        state.spaces[name].naval_weapons[family]='CSA'
        details.setdefault('naval_weapons_placed',[]).append({'space':name,'weapon':family})


def _special(state,ctx,number,choices,details):
    if number==82:
        if state.foreign_intervention or state.sw['CSA']['value']<110:raise ValueError('Foreign Intervention prerequisite not met')
        state.foreign_intervention=True
        before=state.blockade;state.blockade=max(0,min(4,state.blockade-1))
        details['blockade']={'before':before,'after':state.blockade,'new_cap':4}
        details['future_union_reinforcement_reduction']=2
        _sw_delta(state,'USA',-10,'Foreign Intervention',details)
    else:
        if state.emancipation or not state.ep_qualified_while_held:raise ValueError('No qualifying medium/large Union victory while EP was held')
        state.emancipation=True
        if _sw_delta(state,'CSA',-10,'Emancipation Proclamation',details):
            details['terminal_before_later_effects']=True;return
        allocations=_selected_losses(state,ctx,choices,81,'CSA','CSA',3)
        if _losses(state,ctx,'CSA',allocations,3,details):
            details['terminal_before_later_effects']=True;return
        _sw_delta(state,'USA',-5,'Emancipation Proclamation',details)


def _random_discard(state,ctx,side,details):
    enemy=_enemy(side)
    if not state.hands[enemy]:raise ValueError('No opposing held card can be randomly discarded')
    if state.dice_rng_state is None:raise RulesBlocked('Random discard has no actual seeded RNG',subsystem='event_randomness')
    rng=random.Random();rng.setstate(state.dice_rng_state)
    index=rng.randrange(len(state.hands[enemy]))
    selected=state.hands[enemy][index]
    state.dice_rng_state=rng.getstate()
    qualified=(selected==81 and state.ep_qualified_while_held) or (selected==82 and state.sw['CSA']['value']>=110 and not state.foreign_intervention)
    details['random_hand_discard']={'side':enemy,'card':selected,'random_index':index,'eligible_special_trigger':qualified,
                                  'selection':'uniform real hand index after reservation; policy sees no opposing identities'}
    if qualified:
        def effect(work):
            nested={};_special(work,ctx,selected,{},nested)
            return EffectReceipt('forced-special-'+str(selected),('4.4','4.41' if selected==81 else '4.42'),details=nested)
        receipt=TurnDriver(state).play_response(enemy,selected,effect,
            authorization=CardAuthorization(event_legal=True,response_window_legal=True,remove_on_event=True,source_sections=('4.4',)))
        details['forced_special']=deepcopy(receipt.details)
    else:
        state.deck.force_discard(enemy,selected,special_qualified=False if selected in {81,82} else None)


def _apply_board_effect(state,ctx,side,number,choices,*,allow_random):
    details={'card':number,'side':side,'scope':'Explicit board-event branch; not legal action generation or a complete game'}
    enemy=_enemy(side)
    if number in EXTRA_EVENT_IDS:
        return apply_extra_event(state,ctx,side,number,dict(choices),details,allow_random=allow_random)
    if number in RANDOM_DISCARD:
        _choice_keys(choices,())
        if not state.hands[enemy]:raise ValueError('Random discard has no actual opposing card')
        if allow_random:_random_discard(state,ctx,side,details)
        else:details['randomness_deferred']=True
        return details
    if number in {81,82}:
        _choice_keys(choices,{'losses','loss_selector_side'} if number==81 else ())
        _special(state,ctx,number,choices,details);return details
    if number in {34,35,36}:
        _choice_keys(choices,{'army'})
        army=choices.get('army')
        if army not in state.armies or state.armies[army]['side']!=side:raise ValueError('Elite marker needs an actual friendly Army')
        total=sum(a.get('elite',0) for a in state.armies.values() if a['side']==side)
        if total>=2:raise ValueError('Both actual faction elite markers are already in play')
        state.armies[army]['elite']=state.armies[army].get('elite',0)+1
        details['elite_added_to']=army;return details
    if number in {51,53,54,55,56}:
        _choice_keys(choices,{'targets'});_weapons(state,ctx,number,choices.get('targets',()),details);return details
    if number==60:
        _choice_keys(choices,{'target'});name=choices.get('target')
        if name not in state.spaces:raise ValueError('Monitor needs an actual targeted ironclad space')
        kinds=[k for k,o in state.spaces[name].naval_weapons.items() if o=='CSA' and _norm(k) in IRONCLADS]
        if len(kinds)!=1:raise ValueError('Monitor removes one actual Confederate ironclad')
        del state.spaces[name].naval_weapons[kinds[0]]
        details['ironclad_removed']=name;return details
    if number in {24,109,113}:
        _choice_keys(choices,{'targets','branch'} if number==113 else {'targets'})
        maximum=2;need_loc=True
        if number==113:
            need_loc=False;branch=choices.get('branch')
            if branch not in {'capital_three','any_two'}:raise ValueError('Choose the printed Washington Defenses alternative')
            if branch=='capital_three':
                maximum=3
                if state.capitals['USA'] is None:raise ValueError('The capital is displaced and has no present range origin')
                for name in _targets(state,choices.get('targets',()),'fort placements'):
                    _range_positive(state,ctx,state.capitals['USA'],name,2)
            # Official Q&A (8/2004) explicitly makes 113/109/24 quantities
            # maxima, including when physical fort supply prevents all.
        _forts(state,ctx,side,choices.get('targets',()),maximum,details,need_loc=need_loc);return details
    if number==61:
        _choice_keys(choices,())
        before=state.blockade;cap=4 if state.foreign_intervention else 5
        state.blockade=min(cap,before+1);details['blockade']={'before':before,'after':state.blockade}
        name='Forts St. Philip/Jackson';s=state.spaces[name]
        iron=any(o=='CSA' and _norm(k) in IRONCLADS for k,o in s.naval_weapons.items())
        #6.85 supplies the ironclad condition missing from the old face text.
        if not _total(state,'CSA',name) and not iron and s.control!='USA':
            if s.generals:raise RulesBlocked('Coastal event capture has an unresolved general',subsystem='event_general_capture')
            _capture_coastal(state,name,'USA',details.setdefault('sw_transactions',[]),details.setdefault('coastal_captures',[]))
            _remove_weapons(state,name,details.setdefault('weapons_removed',[]))
        return details
    if number==126:
        _choice_keys(choices,())
        if not all(state.spaces[n].infantry['USA']>0 for n in VALLEY):raise ValueError('All three Valley spaces require actual Union infantry occupation')
        if not hasattr(state,'event_flags'):raise RulesBlocked('Durable Valley event state is unavailable',subsystem='event_flags')
        state.event_flags['shenandoah_devastated']=True
        for n in VALLEY:
            state.spaces[n].resource_destroyed=True
        details['valley_devastated']=list(VALLEY);details['generic_resource_sw']=0;return details
    if number in {5,20,31,39,65}:
        _choice_keys(choices,{'losses','loss_selector_side'})
        affected=enemy if number in {5,31} else 'USA'
        chooser='USA' if number in {31,39,65} else side
        count=1 if number==5 else 2 if number in {20,31} else 3
        if number==31 and state.emancipation:raise ValueError('Contraband of War is void after EP')
        locations=_selected_losses(state,ctx,choices,number,affected,chooser,count)
        locations=_targets(state,locations,'infantry losses',distinct=number in {20,31})
        if number==5 and (len(locations)!=1 or _total(state,affected,locations[0])<=1):raise ValueError('Dysentery target requires more than one enemy SP')
        if number==39:
            preferred={'Pennsylvania','Maryland','New Jersey','DC'}
            available=sum(s.infantry['USA'] for s in state.spaces.values() if s.state in preferred)
            selected=sum(state.spaces[n].state in preferred for n in locations)
            if selected!=min(3,available):raise ValueError('Draft Riots must exhaust the actual printed geographic preference first')
        _losses(state,ctx,affected,locations,count,details,distinct=number in {20,31},no_last=number==20)
        details['loss_chooser']=chooser;return details
    if number in {2,11,13,29,42,44,46,123}:
        _choice_keys(choices,{'targets','own_removal','branch'} if number==42 else {'targets','branch'} if number==2 else {'targets'})
        if number==2 and choices.get('branch')!='pc':raise ValueError('Use the existing scalar adapter for Copperheads SW branch')
        if number==123 and side!='CSA':raise ValueError('Use the existing scalar adapter for Union Quantrill SW branch')
        targets=_targets(state,choices.get('targets',()),distinct=True)
        if number==42:
            if len(targets)>3:raise ValueError('Kentucky Anarchy removes up to three opposing PC markers')
            for n in targets:
                if state.spaces[n].state!='Kentucky' or state.spaces[n].pc!=enemy:raise ValueError('Kentucky Anarchy enemy removals require actual opposite PC markers')
            own=[n for n,s in state.spaces.items() if s.state=='Kentucky' and s.pc==side]
            own_removal=choices.get('own_removal')
            if own and own_removal not in own:raise ValueError('Kentucky Anarchy must remove one own marker when present')
            if not own and own_removal is not None:raise ValueError('No own Kentucky PC exists to remove')
            for n in targets+((own_removal,) if own_removal else ()):
                state.spaces[n].pc=None
                details.setdefault('pc_removed',[]).append(n)
            return details
        if number==13:
            if len(targets)!=2:raise ValueError('Missouri Guerrilla Raids requires two distinct Union PC removals')
            for n in targets:
                s=state.spaces[n]
                if s.state!='Missouri' or s.pc!='USA' or _total(state,'USA',n) or s.fort=='USA':raise ValueError('Illegal Missouri Guerrilla Raid target')
            for n in targets:state.spaces[n].pc=None
            details['pc_removed']=list(targets);return details
        quantity=3 if number in {11,44} else 2
        if len(targets)!=quantity:raise ValueError('Fixed event PC quantity must use distinct legal targets')
        if number==29 and state.emancipation:raise ValueError('Crittenden Compromise is void after EP')
        for n in targets:
            s=state.spaces[n]
            _pc_allowed(state,ctx,side,n)
            if number==2 and s.state!='Ohio':raise ValueError('Copperheads PC targets must be in Ohio')
            if number in {11,123} and (s.state!='Missouri' or (number==123 and n=='St. Louis')):raise ValueError('Missouri event geography failed')
            if number==44 and s.state!='West Virginia':raise ValueError('Western Virginia targets must be in that state')
            if number==46 and (s.state!='Tennessee' or not _unionist(ctx,n)):raise ValueError('Pro Union event requires a printed Unionist Tennessee space')
            if number==29:
                if _property(ctx,n,'resource_value')>0 or n in _port_names(state) or s.coastal_fort:raise ValueError('Crittenden cannot place in any resource/runner/coastal-fort space')
                if s.pc==enemy and s.state not in {'Missouri','Kentucky','West Virginia'}:raise ValueError('Crittenden flips opposing PC only in Border States')
        for n in targets:_place_pc(state,side,n,details)
        return details
    # The remaining supported identities place actual printed infantry.
    _choice_keys(choices,{'placements','fort'} if number==117 else {'placements'})
    placements=_targets(state,choices.get('placements',()),'infantry placements')
    if number in PORT_REINFORCEMENTS:
        if side!='CSA':raise ValueError('This port-reinforcement branch belongs to Confederacy')
        _port_reinforcements(state,ctx,side,number,placements,PORT_REINFORCEMENTS[number],details);return details
    amounts=Counter(placements)
    quantity={9:3,10:3,22:3,28:1,30:3,33:1,37:3,38:2,40:5,41:2,43:1,47:2,79:1,80:3,114:5,117:2,118:2}.get(number)
    if quantity is None:raise RulesBlocked('No implemented board effect for this identity',subsystem='board_event',details={'card':number})
    if number==28 and side!='USA':raise ValueError('Confederate Sigel belongs to a battle window')
    if number==118:
        eligible=[n for n,s in state.spaces.items() if s.state=='Texas' and s.control=='CSA' and not _total(state,'USA',n) and not _enemy_fort(state,'CSA',n)]
        if not eligible:
            if placements:raise ValueError('No eligible Mexican Supply Line destination exists')
            details['lost_unavailable_infantry']=2;return details
    if len(placements)!=quantity:raise ValueError('The printed fixed placement quantity must be allocated fully')
    if number in {10,28,33,38,41,43,47,79,80,114,117,118} and len(amounts)!=1:raise ValueError('This event puts its SPs in a single actual space')
    if number in {9,22,37} and any(v>1 for v in amounts.values()):raise ValueError('This event permits no more than one SP in each space')
    if number==40 and any(v>2 for v in amounts.values()):raise ValueError('Volunteers permits no more than two new SPs per space')
    states=[]
    for n,amount in amounts.items():
        s=state.spaces[n];_no_enemy(state,side,n)
        if side=='CSA' and number!=80 and _unionist(ctx,n):
            raise ValueError('10.43 forbids Confederate card reinforcements in a Pro Union space except#80')
        if number==9:
            if _total(state,'USA',n)<1:raise ValueError('Clara Barton needs an existing Union SP; no empty-space bootstrap')
            _loc(state,ctx,'USA',n,details)
        elif number==10:
            # Actual face: capital is an independent option; an Army needs LOC.
            if n!=state.capitals['USA']:
                if s.army is None or state.armies[s.army]['side']!='USA':raise ValueError('Dix needs the actual capital or a Union Army')
                _loc(state,ctx,'USA',n,details)
        elif number in {22,37}:
            _friendly(state,'CSA',n);_loc(state,ctx,'CSA',n,details)
            if state.state_control.get(s.state)!='CSA':raise ValueError('Gorgas/Scientist needs a Confederate controlled state')
            if _unionist(ctx,n):raise ValueError('Gorgas/Scientist excludes printed Pro Union spaces')
            states.append(s.state)
        elif number==28:
            if n!='St. Louis':raise ValueError('Union Sigel infantry enters only St. Louis')
        elif number in {30,40,80}:
            _friendly(state,side,n)
            if number in {40,80}:_loc(state,ctx,side,n,details)
        elif number in {33,43}:
            expected='Kentucky' if number==33 else 'Missouri'
            if s.state!=expected or s.control not in {None,side}:raise ValueError('Kansas/Orphan arrival needs friendly or neutral printed state space')
        elif number in {38,41}:
            if s.state!='Tennessee':raise ValueError('Tennessee event destination is outside Tennessee')
            _friendly(state,'CSA',n);_loc(state,ctx,'CSA',n,details)
            if _unionist(ctx,n):raise ValueError('Tennessee event excludes Pro Union spaces')
        elif number==47:
            if s.state not in {'Kentucky','Missouri','Maryland','Delaware'}:raise ValueError('Recognition event geography failed')
            if not(s.army and state.armies[s.army]['side']=='CSA') and not any(state.generals[g]['side']=='CSA' for g in s.generals):raise ValueError('Recognition event requires a present Confederate general or Army')
        elif number==79:
            if s.state!='Arkansas':raise ValueError('Indian Allies requires Arkansas')
            _friendly(state,'CSA',n)
        elif number==114:
            _friendly(state,'USA',n);_loc(state,ctx,'USA',n,details)
            if ctx.card114_text_profile=='module_face_washington_dc':extra=n=='Washington, DC'
            elif ctx.card114_text_profile=='physical_face_current_capital':extra=n==state.capitals['USA']
            else:raise RulesBlocked('Unknown declared physical Frederick Douglas text profile',subsystem='card_face_profile')
            if s.state not in {'New Jersey','Delaware','Pennsylvania'} and not extra:raise ValueError('Frederick Douglas printed geography failed')
            details['card114_text_profile']=ctx.card114_text_profile
        elif number==117:
            if n!='St. Marks' or s.control!='CSA' or state.state_control.get('Florida')!='CSA':raise ValueError('Clandestine Runner requires both Florida and St Marks Confederate control')
        elif number==118:
            if s.state!='Texas':raise ValueError('Mexican Supply Line requires Texas')
            _friendly(state,'CSA',n)
    if len(states)!=len(set(states)):raise ValueError('Gorgas/Scientist permits only one SP per actual Confederate-controlled state')
    for n,amount in amounts.items():_add_infantry(state,side,n,amount,details)
    if number==80:_sw_delta(state,'CSA',-3,'Southern Religious Revival',details)
    if number==117:
        if not hasattr(state,'event_flags'):raise RulesBlocked('Durable St Marks event state unavailable',subsystem='event_flags')
        state.event_flags['st_marks_blockade_runner']=True
        if choices.get('fort',False):
            if type(choices['fort']) is not bool:raise ValueError('Optional St Marks fort is a boolean choice')
            _forts(state,ctx,'CSA',('St. Marks',),1,details,need_loc=False)
        elif choices.get('fort',False) is not False:raise ValueError('Optional fort choice must be true orfalse')
    return details


def prepare_board_event(state: WorldState,side:str,card_number:int,choices=None,
                        context: BoardEventContext | None=None) -> BoardEventPlan:
    """Prepare actual held normal EC choices without spending it or rolling.

    A validation clone executes deterministic effects. Random hand removal is
    explicitly deferred; triggered Specials are checked after the real draw.
    """
    state.validate();ctx=context or BoardEventContext();choices={} if choices is None else choices
    if not isinstance(ctx,BoardEventContext):raise TypeError('Use BoardEventContext')
    if type(card_number) is not int:raise ValueError('Strategy identity must be an integer')
    if side not in SIDES or card_number not in state.hands[side] or card_number not in CARDS:raise ValueError('Real held card and faction required')
    if state.game_over or state.phase!='strategy' or state.current_side!=side or state.deck.resolving:raise ValueError('Board event requires its actual normal Strategy round')
    if card_number not in BOARD_EVENT_IDS:raise RulesBlocked('Board event identity unsupported',subsystem='board_event',details={'card':card_number})
    if CARDS[card_number]['event_side'].upper() not in {side,'BOTH'}:raise ValueError('Wrong faction for this event')
    choices=deepcopy(dict(choices))
    # The driver independently checks all forced/Special/initiative precedence.
    auth=CardAuthorization(event_legal=True,remove_on_event=CARDS[card_number]['event_disposition_prototype']=='Card Removed',source_sections=('4.21',))
    TurnDriver(state)._check_card_use(side,card_number,'EC',auth,kind='normal')
    reserved=state.clone();reserved.deck.reserve(side,card_number,'EC',kind='normal')
    reserved_hash=reserved.canonical_hash()
    # Bind an ordinary event's required casualty choice exactly once. Random
    # discard-triggered EP cannot be preselected before the real random card;
    # its chooser is called only inside that later actual triggered event.
    loss_events={5:(_enemy(side),side,1),20:('USA','CSA',2),31:('CSA','USA',2),
                 39:('USA','USA',3),65:('USA','USA',3),81:('CSA','CSA',3)}
    if card_number in loss_events and 'losses' not in choices and ctx.loss_selector is not None:
        terminal_ep=(card_number==81 and state.scenario=='campaign' and state.sw['CSA']['value']<=10)
        if not terminal_ep:
            affected,chooser,count=loss_events[card_number]
            choices['losses']=list(_selected_losses(reserved,ctx,{},card_number,affected,chooser,count))
            choices['loss_selector_side']=chooser
    serialized=json.dumps(choices,sort_keys=True,separators=(',',':'))
    _apply_board_effect(reserved,ctx,side,card_number,json.loads(serialized),allow_random=False)
    # During preparation no RNG value or opposing identity is used. Any
    # pending Specials/random consequences are validated only on actual play.
    disposition='removed' if auth.remove_on_event else 'discard'
    return BoardEventPlan(side,card_number,serialized,state.canonical_hash(),reserved_hash,CARDS[card_number]['image_sha256'],disposition)


def play_prepared_board_event(driver:TurnDriver,plan:BoardEventPlan,
                              context:BoardEventContext|None=None)->EffectReceipt:
    state=driver.state;ctx=context or BoardEventContext()
    if not isinstance(plan,BoardEventPlan):raise TypeError('Use a prepared BoardEventPlan')
    if state.canonical_hash()!=plan.pre_state_hash:raise RulesBlocked('Board event is stale',subsystem='stale_board_event')
    rebound=prepare_board_event(state,plan.side,plan.card_number,plan.choices,ctx)
    if rebound!=plan:raise RulesBlocked('Board event source/payment/choice binding changed',subsystem='stale_board_event')
    def effect(work):
        if work.canonical_hash()!=plan.reserved_state_hash:raise RulesBlocked('Board-event reservation changed',subsystem='stale_board_event')
        details=_apply_board_effect(work,ctx,plan.side,plan.card_number,plan.choices,allow_random=True)
        if not work.game_over:_instant_campaign_end(work)   # 17.21/17.22 after the whole effect
        details['source_face_sha256']=plan.card_face_sha256
        details['card_disposition']=plan.source_disposition
        return EffectReceipt('normal-board-event-'+str(plan.card_number),('4.21','4.24','4.27','Strategy card '+str(plan.card_number)),details=details)
    return driver.play_normal(plan.side,plan.card_number,'EC',effect,
        authorization=CardAuthorization(event_legal=True,remove_on_event=plan.source_disposition=='removed',source_sections=('4.21',)))


def play_board_event(driver:TurnDriver,side:str,card_number:int,choices=None,
                     context:BoardEventContext|None=None)->EffectReceipt:
    return play_prepared_board_event(driver,prepare_board_event(driver.state,side,card_number,choices,context),context)

