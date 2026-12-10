"""Paid ordinary land operations and Army/fort construction (GMT 2024).

The adapter carries actual named pieces and consumes one real normal OC.  It
does not choose an action for the paper bot.  Enemy response, interception,
battle and naval crossing rules are explicit dependencies; an absent resolver
is an unsupported transition, never an assumed pass.  Every operation runs on
TurnDriver's clone and is atomic on an unsupported branch.
"""
from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

from .state import RulesBlocked, WorldState, SIDES, copy_context
from .turns import CARDS, CAMPAIGNS, CardAuthorization, EffectReceipt, TurnDriver, record_union_battle_victory_while_ep_held
from .graph import MapGraph, GraphNotReady
from .phases import COASTAL_PORTS, _capture_coastal, _query_loc, _resource_value, _sw

ARMY_MARKERS = {
    'USA': ('Army of the Potomac', 'Army of the Tennessee',
            'Army of the Cumberland', 'Army of the Missouri'),
    'CSA': ('Army of Northern Virginia', 'Army of Tennessee',
            'Army of Mississippi', 'Army of the West'),
}
KINDS = frozenset({'ARMY', 'CORPS', 'CAVALRY'})
# Belmont, Wilson's Creek, Big Bethel: "move up to two infantry SPs from the
# same space as if they were led by a General" -- a Corps move with no general.
LEADERLESS_CORPS_EVENTS = frozenset({19, 66, 104})
CAPACITY = {'ARMY': 15, 'CORPS': 6, 'CAVALRY': 1}
ALLOWANCE = {'ARMY': 6, 'CORPS': 8, 'CAVALRY': 10}


@dataclass(frozen=True)
class MilitaryStep:
    """One ordered instruction; transfers happen at the current space.

    ``move`` consumes one MP and names an exact source edge and land mode.
    ``convert`` consumes one MP; cavalry ``remove_pc`` has no added MP cost
    in5.53. ``transfer`` consumes no MP
    and explicitly lists infantry, cavalry and regular general pickups/drops.
    The activated general cannot be dropped and units never change identity.
    """
    action: str
    destination: str | None = None
    edge_id: str | None = None
    mode: str | None = None
    pickup_infantry: int = 0
    drop_infantry: int = 0
    pickup_cavalry: tuple[str, ...] = ()
    drop_cavalry: tuple[str, ...] = ()
    pickup_generals: tuple[str, ...] = ()
    drop_generals: tuple[str, ...] = ()


@dataclass(frozen=True)
class MilitaryPlan:
    side: str
    card_number: int
    kind: str
    origin: str
    commander: str
    army: str | None
    infantry: int
    cavalry: tuple[str, ...]
    generals: tuple[str, ...]
    second_in_command: str | None
    steps: tuple[MilitaryStep, ...]
    movement_allowance: int
    rail_bonus: bool
    pre_state_hash: str
    reserved_state_hash: str
    graph_hash: str
    activation_use: str = 'OC'
    elite: int = 0

    def formation(self):
        f = {'kind': self.kind, 'side': self.side, 'commander': self.commander,
             'army': self.army, 'infantry': self.infantry,
             'cavalry': tuple(self.cavalry), 'generals': tuple(self.generals),
             'elite': self.elite}
        if self.activation_use == 'EVENT':
            f['leaderless'] = True
        return f


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


def _ordered(value, label):
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(label + ' must be an ordered sequence')
    result = tuple(value)
    if len(result) != len(set(result)):
        raise ValueError(label + ' contains repeated physical identities')
    return result


def _natural(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(label + ' must be a nonnegative integer')


def _sp(state, name, side):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry
                                if state.cavalry[c]['side'] == side)


def _formation_sp(formation):
    return formation['infantry'] + len(formation['cavalry'])


def _graph_hash(graph):
    if hasattr(graph, 'content_hash'):
        return graph.content_hash()
    return sha256(json.dumps({'nodes': graph.nodes, 'edges': graph.edges},
                             sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _pure(provider, state, *args, subsystem):
    before = state.canonical_hash()
    result = provider(state, *args)
    if state.canonical_hash() != before:
        raise RulesBlocked('A rules query changed game state', subsystem=subsystem)
    return result


def _normal_card_gate(state, side, number):
    state.validate()
    if side not in SIDES or number not in CARDS or number not in state.hands[side]:
        raise ValueError('Use an actual held Strategy card and faction')
    if state.game_over or state.phase != 'strategy' or state.current_side != side or state.deck.resolving:
        raise ValueError('An ordinary operation needs its actual normal Strategy round')


def _regulars(state, name, side):
    return tuple(g for g in state.spaces[name].generals
                 if state.generals[g]['side'] == side and not state.generals[g]['cavalry'])


def _second(state, army, chosen=None, *, members=None):
    s = state.spaces[army['space']]
    candidates = [g for g in (s.generals if members is None else members)
                  if g != army['commander'] and not state.generals[g]['cavalry']]
    if not candidates:
        if chosen is not None:
            raise ValueError('This Army has no second-in-command')
        return None
    highest = max(state.generals[g]['political'] for g in candidates)
    tied = sorted(g for g in candidates if state.generals[g]['political'] == highest)
    if chosen is not None and chosen not in tied:
        raise ValueError('Protected second-in-command must have the highest non-commanding political rating')
    # The owning player chooses tied second-in-command.  The explicit default
    # is printed-name order; callers may name another tied legal choice.
    return chosen if chosen is not None else tied[0]


def _check_payload(state, formation):
    kind, side = formation['kind'], formation['side']
    _natural(formation['infantry'], 'Moving infantry')
    cav, gens = tuple(formation['cavalry']), tuple(formation['generals'])
    if len(cav) != len(set(cav)) or len(gens) != len(set(gens)):
        raise ValueError('Moving physical identities cannot be repeated')
    leaderless = bool(formation.get('leaderless'))
    if leaderless:
        if kind != 'CORPS' or gens or cav or formation['commander'] is not None or not 1 <= formation['infantry'] <= 2:
            raise ValueError('An event Corps is one or two infantry SP with no general')
    elif formation['commander'] not in gens:
        raise ValueError('The activated general remains with the moving formation')
    if any(g not in state.generals or state.generals[g]['side'] != side for g in gens):
        raise ValueError('Moving general has wrong identity/faction')
    if any(c not in state.cavalry or state.cavalry[c]['side'] != side for c in cav):
        raise ValueError('Moving Cavalry Brigade has wrong identity/faction')
    if any(state.cavalry[c]['general'] not in gens for c in cav):
        raise ValueError('A Cavalry Brigade must carry its actual general')
    if any(state.generals[g]['cavalry'] and g not in {state.cavalry[c]['general'] for c in cav} for g in gens):
        raise ValueError('A Cavalry General cannot be separated from its Brigade')
    total = _formation_sp(formation)
    if total > CAPACITY[kind]:
        raise ValueError('Moving formation exceeds its actual SP capacity')
    if kind == 'ARMY':
        if total < 1 or len(gens) > total + 3:
            raise ValueError('Moving Army must retain SP and meet5.29 throughout the operation')
    elif kind == 'CORPS':
        if leaderless:
            return
        if state.generals[formation['commander']]['cavalry'] or len(gens) > 2:
            raise ValueError('A Corps needs a regular active general and at most one companion')
    elif formation['infantry'] or len(cav) != 1 or len(gens) != 1 or state.cavalry[cav[0]]['general'] != formation['commander']:
        raise ValueError('Independent cavalry is exactly its indivisible Brigade/general')


def _edge(graph, state, origin, step, side, number, kind, *, campaign=False):
    records = {e['source_record_id']: e for e in graph.edges}
    e = records.get(step.edge_id)
    if e is None or {e['a'], e['b']} != {origin, step.destination}:
        raise ValueError('Move needs the exact source connection for its ordered endpoints')
    if e.get('reviewed') is not True:
        raise RulesBlocked('Map connection has not been reviewed', subsystem='military_graph')
    if e.get('ordinary_strategy_movement') is False:
        raise ValueError('This map connection forbids ordinary Strategy movement')
    if step.mode not in {'rail', 'road', 'special_path'}:
        raise ValueError('Land movement uses an explicit printed land connection mode')
    try:
        if not graph.available(e, step.mode, state.turn):
            raise ValueError('This land mode is unavailable on the current game turn')
    except GraphNotReady as exc:
        raise RulesBlocked(str(exc), subsystem='military_graph') from exc
    restrictions = e.get('restrictions', [])
    if restrictions:
        #5.10 is the sole source-defined ordinary special land connection.
        text = json.dumps(restrictions, sort_keys=True).lower()
        if not ('5.10' in text or 'northeast_alabama' in text or 'northeast alabama' in text):
            raise RulesBlocked('Special connection needs its actual movement permission',
                               subsystem='military_special_connection', details={'edge': e['source_record_id'], 'restrictions': restrictions})
        if side != 'CSA' or (not campaign and CARDS[number]['ops'] != 3) or kind not in KINDS:
            raise ValueError('Northeast Alabama needs a Confederate general activated by an actual3OC')
    bars = e.get('blue_bar_at_endpoints', {})
    if any(type(bars.get(n)) is not bool for n in (origin, step.destination)):
        raise RulesBlocked('Exact river crossing metadata is unknown', subsystem='military_crossing')
    return e


def _as_step(raw):
    if isinstance(raw, MilitaryStep):
        step = raw
    elif isinstance(raw, dict):
        values = deepcopy(raw)
        for field in ('pickup_cavalry', 'drop_cavalry', 'pickup_generals', 'drop_generals'):
            if field in values:
                values[field] = _ordered(values[field], field)
        step = MilitaryStep(**values)
    else:
        raise TypeError('Every operation instruction must be a MilitaryStep or its fields')
    if step.action not in {'move', 'convert', 'remove_pc', 'transfer'}:
        raise ValueError('Unknown military instruction')
    for n in ('pickup_infantry', 'drop_infantry'):
        _natural(getattr(step, n), n)
    for n in ('pickup_cavalry', 'drop_cavalry', 'pickup_generals', 'drop_generals'):
        _ordered(getattr(step, n), n)
    if step.action != 'transfer' and any((step.pickup_infantry, step.drop_infantry,
            step.pickup_cavalry, step.drop_cavalry, step.pickup_generals, step.drop_generals)):
        raise ValueError('Piece exchanges must be explicit separate transfer instructions')
    if step.action != 'move' and any(x is not None for x in (step.destination, step.edge_id, step.mode)):
        raise ValueError('Only a move names an edge/destination/mode')
    return step


def prepare_military_move(state: WorldState, graph: MapGraph, side: str, card_number: int,
                          *, kind: str, commander: str, infantry: int,
                          steps, cavalry=(), companions=None, army=None,
                          second_in_command=None, elite=0, _campaign=False,
                          _event=False, origin=None) -> MilitaryPlan:
    """Bind a named ordinary Army, Corps or cavalry plan to the actual state.

    Preparation checks payment and source composition.  Response outcomes and
    live pickups, conversions, supply, captures and stopping are checked during
    execution.  This distinction prevents a prepared route becoming permission
    to ignore a changed board after a response or battle.
    """
    if _campaign:
        state.validate()
        from .events_moves import CONCENTRATION
        from .events_richmond import FTR
        if side not in SIDES or (card_number not in CAMPAIGNS and card_number not in CONCENTRATION
                                 and not (card_number == FTR and side == 'USA')) or \
                state.game_over or state.phase!='strategy' or state.current_side!=side:
            raise ValueError('Campaign activation needs its actual acting faction, phase and Campaign')
        paid=[x for x in state.deck.resolving if x['card']==card_number and x['side']==side and x['use']=='EC']
        if len(paid)!=1:
            raise ValueError('Campaign activation needs exactly its actual already-reserved outerEC')
    else:
        _normal_card_gate(state, side, card_number)
    if kind not in KINDS:
        raise ValueError('Use ARMY, CORPS or CAVALRY')
    if _event:
        return _prepare_leaderless_corps(state, graph, side, card_number, origin, infantry, steps)
    if commander not in state.generals:
        raise ValueError('Actual general identity required')
    g = state.generals[commander]
    if g['side'] != side or g.get('status') != 'map' or g.get('space') not in state.spaces:
        raise ValueError('Activated general must be on the map for the acting faction')
    if not _campaign and CARDS[card_number]['ops'] < g['strategy']:
        raise ValueError('Actual OC does not meet the activated general strategy rating')
    origin = g['space']; s = state.spaces[origin]
    cavalry = _ordered(cavalry, 'Moving Cavalry Brigades')
    if companions is None:
        companions = tuple(n for n in _regulars(state, origin, side) if n != commander) if kind == 'ARMY' else ()
    companions = _ordered(companions, 'Moving companion generals')
    if commander in companions:
        raise ValueError('Activated general cannot also be a companion')
    generals = (commander,) + companions + tuple(state.cavalry[c]['general'] for c in cavalry
                                                 if c in state.cavalry and state.cavalry[c]['general'] != commander)
    formation = {'kind': kind, 'side': side, 'commander': commander, 'army': army,
                 'infantry': infantry, 'cavalry': cavalry, 'generals': generals}
    _check_payload(state, formation)
    if infantry > s.infantry[side] or any(c not in s.cavalry for c in cavalry) or any(n not in s.generals for n in generals):
        raise ValueError('Named source does not contain the actual selected pieces')
    protected = None
    if kind == 'ARMY':
        if army is None:
            army = s.army
        if army not in state.armies or state.armies[army]['side'] != side or s.army != army or state.armies[army]['commander'] != commander:
            raise ValueError('Army movement must activate its actual commanding general and marker')
        protected = _second(state, state.armies[army], second_in_command)
        if protected is not None and protected not in generals:
            raise ValueError('Army movement cannot leave its second-in-command behind')
    elif army is not None:
        raise ValueError('Only Army movement carries an Army marker')
    elif s.army is not None:
        a = state.armies[s.army]
        protected = _second(state, a, second_in_command)
        if commander in {a['commander'], protected}:
            raise ValueError('Corps/cavalry detachment cannot remove Army command positions')
        if any(n in {a['commander'], protected} for n in generals):
            raise ValueError('A detached companion cannot remove Army command positions')
    _natural(elite,'Committed elite markers')
    if elite > (state.armies[army].get('elite',0) if army else 0):
        raise ValueError('Cannot commit an absent Army elite marker')
    if kind == 'CORPS' and any(state.generals[n]['political'] > g['political'] for n in generals
                              if n != commander and not state.generals[n]['cavalry']):
        raise ValueError('A Corps companion at activation must not outrank its activated general')
    if not isinstance(steps, Sequence) or isinstance(steps, (str, bytes)) or not steps:
        raise ValueError('A military operation needs ordered actual instructions')
    steps = tuple(_as_step(x) for x in steps)
    if kind=='CORPS' and infantry==0 and not cavalry and not any(s.pickup_infantry or s.pickup_cavalry for s in steps):
        raise RulesBlocked('A whole general-only move uses the separate5.65reorganization adapter with its any-OC and unlimited-rail permissions',
                           subsystem='general_only_reorganization')
    location = origin; cost = 0; rail_bonus = kind != 'ARMY'; moved = False
    for step in steps:
        if step.action == 'move':
            if step.destination not in state.spaces or step.destination == location:
                raise ValueError('Move destination must be an adjacent different actual space')
            _edge(graph, state, location, step, side, card_number, kind,campaign=_campaign)
            moved = True
            rail_bonus = rail_bonus and step.mode == 'rail' and state.control_of(location) == side and state.control_of(step.destination) == side and _sp(state, step.destination, _enemy(side)) == 0
            location = step.destination; cost += 1
        elif step.action in {'convert', 'remove_pc'}:
            if step.action == 'convert' and (kind != 'ARMY' or infantry == 0):
                raise ValueError('Only an infantry Army may place/flip PC during movement (5.26)')
            # Q&A 1/2013: an Army of Cavalry Brigades only removes PCs as a Brigade can.
            if step.action == 'remove_pc' and not (kind == 'CAVALRY' or (kind == 'ARMY' and infantry == 0 and cavalry)):
                raise ValueError('This ordinary PC-removal instruction is for cavalry')
            rail_bonus = False; cost += int(step.action == 'convert')
    rail_bonus = rail_bonus and moved
    allowance = ALLOWANCE[kind] + (2 if rail_bonus else 0)
    if cost > allowance:
        raise ValueError('Recorded movement/conversion instructions exceed the actual allowance')
    if not moved and not any(s.action in {'convert', 'remove_pc'} for s in steps):
        raise ValueError('A movement play needs actual displacement or a permitted PC effect')
    reserved = state.clone()
    if not _campaign:
        reserved.deck.reserve(side, card_number, 'OC', kind='normal')
    return MilitaryPlan(side, card_number, kind, origin, commander, army, infantry, cavalry,
                        generals, protected, steps, allowance, rail_bonus,
                        state.canonical_hash(), reserved.canonical_hash(), _graph_hash(graph),'EC' if _campaign else 'OC',elite)


def _prepare_leaderless_corps(state, graph, side, card_number, origin, infantry, steps):
    if card_number not in LEADERLESS_CORPS_EVENTS:
        raise ValueError('Only Belmont, Wilson\'s Creek or Big Bethel moves a Corps with no general')
    if CARDS[card_number]['event_side'].upper() not in {side, 'BOTH'}:
        raise ValueError('Wrong faction for this event')
    if origin not in state.spaces:
        raise ValueError('Name the actual source space')
    formation = {'kind': 'CORPS', 'side': side, 'commander': None, 'army': None, 'infantry': infantry,
                 'cavalry': (), 'generals': (), 'leaderless': True}
    _check_payload(state, formation)
    if infantry > state.spaces[origin].infantry[side]:
        raise ValueError('Named source does not contain the actual selected infantry')
    if not isinstance(steps, Sequence) or isinstance(steps, (str, bytes)) or not steps:
        raise ValueError('A military operation needs ordered actual instructions')
    steps = tuple(_as_step(x) for x in steps)
    location = origin; cost = 0; rail_bonus = True
    for step in steps:
        if step.action != 'move':
            raise ValueError('An event Corps only moves (no conversion, pickup or drop)')
        if step.destination not in state.spaces or step.destination == location:
            raise ValueError('Move destination must be an adjacent different actual space')
        _edge(graph, state, location, step, side, card_number, 'CORPS')
        rail_bonus = rail_bonus and step.mode == 'rail' and state.control_of(location) == side and \
            state.control_of(step.destination) == side and _sp(state, step.destination, _enemy(side)) == 0
        location = step.destination; cost += 1
    allowance = ALLOWANCE['CORPS'] + (2 if rail_bonus else 0)
    if cost > allowance:
        raise ValueError('Recorded movement exceeds the actual allowance')
    reserved = state.clone()
    reserved.deck.reserve(side, card_number, 'EC', kind='normal')
    return MilitaryPlan(side, card_number, 'CORPS', origin, None, None, infantry, (), (), None, steps,
                        allowance, rail_bonus, state.canonical_hash(), reserved.canonical_hash(),
                        _graph_hash(graph), 'EVENT', 0)


def prepare_event_corps_move(state: WorldState, graph: MapGraph, side: str, card_number: int,
                             origin: str, infantry: int, steps) -> MilitaryPlan:
    """Prepare #19/#66/#104: up to two infantry SP from one space move as a Corps with no general."""
    _normal_card_gate(state, side, card_number)
    return prepare_military_move(state, graph, side, card_number, kind='CORPS', commander=None,
                                 infantry=infantry, steps=steps, _event=True, origin=origin)


def prepare_campaign_military_move(state: WorldState, graph: MapGraph, side: str,
                                   card_number: int, **choices) -> MilitaryPlan:
    """Prepare a land activation inside the actual already-paid CampaignEC.

    The outer Campaign adapter owns slots and distinct component tokens. This
    function grants no additional card, phase, OC payment or activation slot.
    """
    if '_campaign' in choices:
        raise ValueError('Campaign authority comes from the actual resolving card')
    return prepare_military_move(state,graph,side,card_number,_campaign=True,**choices)


def _stationary_floor(state, name, side, *, final=False, transactions=None, entries=None):
    s = state.spaces[name]; total = _sp(state, name, side)
    gens = [g for g in s.generals if state.generals[g]['side'] == side]
    if s.army is not None:
        if total == 0:
            if transactions is None:
                raise RulesBlocked('Last-SP Army detachment needs its actual Army elimination', subsystem='army_elimination')
            # 5.36: a Corps taking the Army's last SP eliminates the Army at
            # once; its generals return next turn (Confederate cavalry
            # generals in three) and 12.7 costs the SW (5.21).
            from .battle import _remove_army, _track_general
            marker = s.army
            _remove_army(state, marker, transactions, '5.36 last-SP Corps detachment')
            for general in gens:
                _track_general(state, general)
            if entries is not None:
                entries.append({'kind': 'last_sp_army_detachment', 'space': name, 'army': marker,
                                'generals_returning': tuple(gens)})
            _checkpoint(state)
            return
        if len(gens) > total + 3:
            raise ValueError('Remaining Army violates5.29')
    elif gens and ((final and len(gens) > total + 1) or (total == 0 and not (s.fort == side or s.coastal_fort))):
        raise ValueError('Move strands inactive generals or violates5.34')


def relocate_formation(state, formation, origin, destination):
    """Move exactly the selected pieces, after battle/entry legality is settled.

    This low-level transaction is shared with battle resolution. It does not
    certify any route, response, capture, Army merger or stopping permission.
    """
    side = formation['side']; a = state.spaces[origin]; b = state.spaces[destination]
    if a.infantry[side] < formation['infantry'] or any(c not in a.cavalry for c in formation['cavalry']) or any(g not in a.generals for g in formation['generals']):
        raise ValueError('Moving pieces are not present at their recorded source')
    if _sp(state, destination, _enemy(side)):
        raise ValueError('Resolve opposing forces before entering their occupied space')
    transit_into = None
    if formation['kind'] == 'ARMY' and b.army is not None and b.army != formation['army']:
        if state.armies[b.army]['side'] != side:
            raise ValueError('Resolve opposing forces before entering their occupied space')
        # 5.24: an Army may move through a space with another friendly Army.
        # Its marker travels with it ('transit_with'); if it stops there,
        # _final_membership merges the two (battle.merge_armies).
        transit_into = b.army
    a.infantry[side] -= formation['infantry']; b.infantry[side] += formation['infantry']
    for c in formation['cavalry']:
        a.cavalry.remove(c); b.cavalry.append(c); state.cavalry[c]['space'] = destination
    for g in formation['generals']:
        a.generals.remove(g); b.generals.append(g); state.generals[g]['space'] = destination
    moving_army = formation.get('army')
    if moving_army is not None:
        record = state.armies[moving_army]
        if a.army == moving_army:
            a.army = None
        elif not (record.get('transit_with') == a.army and record.get('space') == origin):
            raise ValueError('Moving Army marker is not at the recorded source')
        record.pop('transit_with', None)
        if transit_into is not None:
            record['transit_with'] = transit_into
        else:
            b.army = moving_army
        record['space'] = destination
        state.armies[moving_army]['subordinates'] = [g for g in formation['generals'] if g != formation['commander']]
        state.armies[moving_army]['cavalry'] = list(formation['cavalry'])
    formation['space']=destination
    if a.army is not None:
        army = state.armies[a.army]
        army['subordinates'] = [g for g in army.get('subordinates', []) if g in a.generals]
        army['cavalry'] = [c for c in army.get('cavalry', []) if c in a.cavalry]


def _crossing(state, graph, formation, origin, destination, edge, provider, checks):
    bars = edge['blue_bar_at_endpoints']; side = formation['side']; s = state.spaces[destination]
    if bars[destination] and (s.fort == _enemy(side) or (s.coastal_fort and s.control == _enemy(side))):
        raise ValueError('Neither side may cross a river into an enemy fort')
    if side == 'CSA' and any(bars.values()):
        if provider is None:
            raise RulesBlocked('Confederate river crossing requires the actual bar-specific naval resolver', subsystem='military_naval_crossing')
        result = _pure(provider, state, side, origin, destination, deepcopy(edge), deepcopy(formation), subsystem='military_crossing_query')
        if result is None:
            raise RulesBlocked('Confederate river crossing remains unknown', subsystem='military_naval_crossing')
        if type(result) is not bool:
            raise TypeError('Crossing resolver returns allowed true/false or unknown')
        checks.append({'edge': edge['source_record_id'], 'from': origin, 'to': destination, 'allowed': result})
        if not result:
            raise ValueError('Confederate river crossing is forbidden by actual Union naval control')


def _capture_entry(state, formation, name, transactions, entries, *, formal_battle_winner=None, battle_occurred=False):
    side = formation['side']; enemy = _enemy(side); s = state.spaces[name]
    # Settled ruling 25: a force that ends in the enemy capital occupies it, and
    # the government flees (11.22), whether it entered unopposed, won the
    # battle, or lost it formally while the defenders were all eliminated.
    if state.capitals[enemy] == name and _formation_sp(formation) > 0:
        from .administration import force_capital_flight
        result = force_capital_flight(state, enemy, captured_space=name)
        entries.append({'kind': 'capital_flight', 'side': enemy, 'space': name, 'details': result})
    #6.7 actual Union SP occupation destroys weapons after all retreats.
    if side == 'USA' and _formation_sp(formation) > 0 and s.naval_weapons:
        for weapon, owner in s.naval_weapons.items():
            if owner != 'CSA':
                raise RulesBlocked('Unexpected naval weapon ownership', subsystem='naval_weapon_capture')
        entries.append({'kind': 'weapons_destroyed', 'space': name, 'weapons': sorted(s.naval_weapons)})
        s.naval_weapons.clear()


def _empty_fort(state, formation, name, transactions, entries):
    side = formation['side']; enemy = _enemy(side); s = state.spaces[name]
    enemy_fort = s.fort == enemy or (s.coastal_fort and s.control == enemy)
    if not enemy_fort or _sp(state, name, enemy):
        return
    if s.generals:
        enemy_gens = [g for g in s.generals if state.generals[g]['side'] == enemy]
        for g in enemy_gens:
            s.generals.remove(g); state.generals[g].update(status='returning', space=None, arrival_turn=state.turn + 1, revealed=False)
    if s.coastal_fort:
        #This is the explicit land6.81capture, separate from army5.26PC.
        captures=[]; _capture_coastal(state, name, side, transactions, captures)
        entries.append({'kind': 'empty_coastal_fort_capture', 'side': side, 'space': name})
    else:
        s.fort = None
        state.fort_return_track.append({'side': enemy, 'return_turn': state.turn + 1})
        if enemy == 'CSA':
            _sw(state, 'USA', 1, 'remove '+name+' fort', transactions)
            _sw(state, 'CSA', -1, 'remove '+name+' fort', transactions)
        entries.append({'kind': 'empty_counter_fort_removed', 'side': enemy, 'space': name})
    if side == 'USA':
        record_union_battle_victory_while_ep_held(state, total_prebattle_sp=6, winner='USA')


def _remove_defeated_counterfort(state, side, name, transactions, entries):
    """6.86/12.11 after actual winning land occupation and all retreats."""
    s=state.spaces[name];enemy=_enemy(side)
    if s.fort!=enemy:
        return
    if _sp(state,name,enemy):
        raise ValueError('Cannot remove a fort still occupied by its defending force')
    s.fort=None
    state.fort_return_track.append({'side':enemy,'return_turn':state.turn+1})
    if enemy=='CSA':
        _sw(state,'USA',1,'remove '+name+' fort',transactions)
        _sw(state,'CSA',-1,'remove '+name+' fort',transactions)
    if side=='USA':
        record_union_battle_victory_while_ep_held(state,total_prebattle_sp=6,winner='USA')
    entries.append({'kind':'defeated_counterfort_removed','side':enemy,'space':name})


def _displace_enemy_generals(state, side, name, entries):
    """5.74 on actual unopposed entry; never a free reorganization choice."""
    s=state.spaces[name];enemy=_enemy(side)
    if _sp(state,name,enemy):
        return
    for general in tuple(s.generals):
        g=state.generals[general]
        if g['side']!=enemy:
            continue
        if g['cavalry']:
            raise RulesBlocked('A cavalry general cannot be present without its actual Brigade',subsystem='cavalry_identity')
        s.generals.remove(general)
        g.update(status='returning',space=None,arrival_turn=state.turn+1,revealed=False)
        entries.append({'kind':'enemy_general_displaced','general':general,'space':name,'return_turn':state.turn+1})


def _army_convert(state, graph, formation, name, loc, transactions, entries, supply_checks):
    side = formation['side']; enemy = _enemy(side); s = state.spaces[name]
    if formation['kind'] != 'ARMY' or formation['infantry'] < 1:
        raise ValueError('Movement PC conversion requires an Army with actual infantry')
    if s.control == side:
        raise ValueError('Army conversion needs an uncontrolled/enemy space')
    if state.capitals[enemy]==name:
        raise RulesBlocked('A still-present enemy capital after prior nonwinning occupation needs its actual displacement ruling',subsystem='capital_capture')
    if state.turn < 10:
        supplied = _query_loc(loc, state, side, name, supply_checks)
        if supplied is None:
            raise RulesBlocked('Army conversion needs an actual known LOC before1864', subsystem='supply')
        if not supplied:
            raise ValueError('Army out of supply cannot convert before1864')
    if s.fort == enemy:
        raise RulesBlocked('Enemy counterfort entry was not resolved', subsystem='fort_capture')
    if s.coastal_fort:
        captures=[]; _capture_coastal(state, name, side, transactions, captures)
    else:
        s.pc = None if s.home_side == side else side
    entries.append({'kind': 'army_pc', 'side': side, 'space': name})
    if side == 'USA':
        if s.naval_weapons:
            if any(owner!='CSA' for owner in s.naval_weapons.values()):
                raise RulesBlocked('Unexpected naval weapon ownership',subsystem='naval_weapon_capture')
            entries.append({'kind':'weapons_destroyed_by_pc','space':name,'weapons':sorted(s.naval_weapons)})
            s.naval_weapons.clear()
        value = _resource_value(state, name, None)
        if value and not s.resource_destroyed:
            s.resource_value=value; s.resource_destroyed=True
            if name not in state.destroyed_resources:
                state.destroyed_resources.append(name)
            _sw(state, 'USA', value, 'destroy '+name, transactions)
            _sw(state, 'CSA', -value, 'destroy '+name, transactions)
            entries.append({'kind': 'resource_destroyed', 'space': name, 'value': value})
            _checkpoint(state)
            if state.game_over:
                return
        for fort, port in COASTAL_PORTS.items():
            if port == name and state.spaces[fort].control == 'CSA' and _sp(state, fort, 'CSA') == 0:
                # Settled ruling 20: lone enemy generals in the fort are
                # displaced (5.74), as on any entry.
                _displace_enemy_generals(state, side, fort, entries)
                captures=[]; _capture_coastal(state, fort, side, transactions, captures)
                if state.spaces[fort].naval_weapons:
                    if any(owner!='CSA' for owner in state.spaces[fort].naval_weapons.values()):
                        raise RulesBlocked('Unexpected associated-fort naval weapon ownership',subsystem='naval_weapon_capture')
                    entries.append({'kind':'weapons_destroyed_by_pc','space':fort,'weapons':sorted(state.spaces[fort].naval_weapons)})
                    state.spaces[fort].naval_weapons.clear()
                _checkpoint(state)
                if state.game_over:
                    return


def _transfer(state, formation, location, step, protected):
    if formation['kind'] == 'CAVALRY':
        raise ValueError('Independent cavalry cannot pick up/drop SPs or generals')
    side=formation['side']; s=state.spaces[location]
    infantry=formation['infantry']-step.drop_infantry+step.pickup_infantry
    if step.drop_infantry > formation['infantry'] or step.pickup_infantry > s.infantry[side]-formation['infantry']+step.drop_infantry:
        raise ValueError('Infantry pickup/drop lacks the actual selected units')
    cav=list(formation['cavalry']); gens=list(formation['generals'])
    if formation['commander'] in step.drop_generals or protected in step.drop_generals:
        raise ValueError('Cannot drop the active general or Army second-in-command')
    if set(step.pickup_cavalry) & set(step.drop_cavalry) or set(step.pickup_generals) & set(step.drop_generals):
        raise ValueError('One transfer cannot simultaneously pick up and drop the same piece')
    for c in step.drop_cavalry:
        if c not in cav:
            raise ValueError('Cannot drop an uncarried Cavalry Brigade')
        cav.remove(c); gens.remove(state.cavalry[c]['general'])
    for g in step.drop_generals:
        if g not in gens or state.generals[g]['cavalry']:
            raise ValueError('Only a carried regular companion may be dropped by name')
        gens.remove(g)
    for c in step.pickup_cavalry:
        if c not in s.cavalry or c in cav or state.cavalry[c]['side'] != side:
            raise ValueError('Cavalry pickup lacks an actual unused friendly Brigade')
        cav.append(c); gens.append(state.cavalry[c]['general'])
    for g in step.pickup_generals:
        if g not in s.generals or g in gens or state.generals[g]['side'] != side or state.generals[g]['cavalry']:
            raise ValueError('General pickup lacks an actual unused friendly regular general')
        if s.army is not None and s.army != formation.get('army'):
            a=state.armies[s.army]
            assigned=tuple(dict.fromkeys((a['commander'],)+tuple(a.get('subordinates',()))+
                           tuple(state.cavalry[c]['general'] for c in a.get('cavalry',()))))
            if g in {a['commander'], _second(state,a,members=assigned)}:
                raise ValueError('Pickup cannot remove another Army command position')
        gens.append(g)
    candidate={**formation,'infantry':infantry,'cavalry':tuple(cav),'generals':tuple(gens)}
    _check_payload(state,candidate)
    #No total board count changes: transfer changes which real SPs/generals
    #travel with the next step, not where stationary pieces are placed.
    formation.update(candidate)
    if formation.get('army') is not None:
        a=state.armies[formation['army']]
        a['subordinates']=[g for g in gens if g!=formation['commander']]
        a['cavalry']=list(cav)


def _final_membership(state, formation, location, transactions, *, floor=True):
    s=state.spaces[location]; side=formation['side']
    if formation['kind']=='ARMY' and formation.get('army') in state.armies and \
            state.armies[formation['army']].get('transit_with'):
        from .battle import merge_armies
        result=merge_armies(state,location,side,formation['army'],transactions)
        if result and result['removed']==formation['army']:
            formation['army']=None
    if s.army is not None and formation['kind'] != 'ARMY':
        a=state.armies[s.army]
        if a['side'] != side:
            raise ValueError('Unresolved enemy Army remains at the endpoint')
        if a['commander'] is None:
            #5.22/5.28 first unrestricted regular entering commands; tied
            #simultaneous Corps generals are handled using the active general.
            incoming=[g for g in formation['generals'] if not state.generals[g]['cavalry']]
            if len(incoming)>1:
                # Settled ruling: a moving force enters under its own commander,
                # who is the first regular to enter the default Army (5.22/5.28).
                leader=formation.get('commander')
                if leader not in incoming:
                    best=max(state.generals[g]['political'] for g in incoming)
                    leader=sorted(g for g in incoming if state.generals[g]['political']==best)[0]
                incoming=[leader]
            if incoming:
                a['commander']=incoming[0]
                higher=[g for n,t in state.spaces.items() if t.army is None
                        for g in t.generals if state.generals[g]['side']==side and not state.generals[g]['cavalry'] and
                        state.generals[g]['political']>state.generals[incoming[0]]['political']]
                if higher:
                    _sw(state,side,-2,'replace default Army commander political precedence',transactions)
        a['subordinates']=[g for g in s.generals if g!=a['commander']]
        a['cavalry']=list(s.cavalry)
    if floor:   # a retreat repairs the general limits instead (7.6)
        _stationary_floor(state,location,side,final=True)


def _mark_transit(state, formation, location):
    """The moving force is mid-move at ``location``: its pieces do not count
    toward that space's stationary 5.29/5.34 limits until the move ends."""
    state.__dict__['_in_transit'] = {'space': location, 'generals': tuple(formation.get('generals', ())),
                                     'sp': formation.get('infantry', 0) + len(formation.get('cavalry', ())),
                                     'army': formation.get('army')}


def _checkpoint(state):
    if state.scenario == 'campaign' and state.sw['CSA']['value'] <= 0:
        state.game_over=True
        state.result={'winner':'USA','rule':'17.21','checkpoint':'after_effect',
                      'reason':'Confederate SW at or belowzero after an actual movement effect'}
    elif state.scenario == 'campaign' and not any(
            x.resource_value and not x.resource_destroyed for x in state.spaces.values()):
        # 17.22 is instant: the last Confederate resource is gone, so 10.52
        # closes every Blockade Runner port.
        state.game_over=True
        state.result={'winner':'USA','rule':'17.22','checkpoint':'after_effect',
                      'reason':'All Confederate resource spaces destroyed, so every Blockade Runner port is closed (10.52)'}


def play_prepared_military_move(driver: TurnDriver, graph: MapGraph, plan: MilitaryPlan,
                               loc=None, *, crossing=None, response=None, battle=None,
                               context=None, _effect_only=False) -> EffectReceipt:
    """Execute an actual normal land OC, checking every changed position.

    ``response(work, formation, origin, destination, edge, context)`` is an
    implemented response adapter. It may change the cloned board by paying a
    real interrupt/interception/retreat and returns a dict with ``implemented``
    true, ``source_sections`` and optional ``cancelled``/``stop`` flags.  Missing
    response code always blocks, including an empty opposing hand because an
    actual public force may still intercept. ``battle`` uses the shared
    battle.resolve_land_battle interface and moves only its selected attacker.
    """
    state=driver.state
    if not isinstance(plan,MilitaryPlan):
        raise TypeError('Use a prepared MilitaryPlan')
    if plan.activation_use not in {'OC','EC','EVENT'} or (plan.activation_use=='EC')!=bool(_effect_only):
        raise ValueError('Normal OC and already-paid Campaign activation use their separate adapters')
    if state.canonical_hash()!=plan.pre_state_hash or _graph_hash(graph)!=plan.graph_hash:
        raise RulesBlocked('Military plan or map is stale',subsystem='stale_military_action')
    if plan.activation_use=='EVENT':
        rebuilt=prepare_event_corps_move(state,graph,plan.side,plan.card_number,plan.origin,plan.infantry,plan.steps)
    else:
        rebuilt=prepare_military_move(state,graph,plan.side,plan.card_number,kind=plan.kind,
                commander=plan.commander,infantry=plan.infantry,cavalry=plan.cavalry,
                companions=tuple(g for g in plan.generals if g!=plan.commander and not state.generals[g]['cavalry']),
                army=plan.army,steps=plan.steps,second_in_command=plan.second_in_command,
                elite=plan.elite,_campaign=plan.activation_use=='EC')
    if rebuilt!=plan:
        raise RulesBlocked('Military plan does not match its actual source facts',subsystem='stale_military_action')

    def effect(work):
        if work.canonical_hash()!=plan.reserved_state_hash:
            raise RulesBlocked('Actual military payment state differs from the prepared state',subsystem='stale_military_action')
        f=plan.formation(); location=plan.origin; spent=0; allowance=plan.movement_allowance
        entries=[]; transactions=[]; checks=[]; supply_checks=[]
        steps_executed=[]; stopped=None
        #Keep caller-owned mutable reaction facts isolated until the enclosing
        #operation succeeds. The complete bridge stores its durable ledger in
        #the supplied work state, so rollback also rolls back reaction usage.
        reaction=deepcopy((context or {}).get('reaction_state'))
        def response_window(window,index,destination=None,edge=None,inherited=None):
            nonlocal f,allowance,stopped
            if response is None:
                raise RulesBlocked('Actual interrupt/interception/retreat resolver is required',subsystem='military_responses')
            current={**copy_context(context),**(inherited or {}),'plan':asdict(plan),'step_index':index,
                     'window':window,'movement_spent':spent,'movement_remaining':allowance-spent,
                     'announced_action':'activation' if index<0 else plan.steps[index].action,
                     'move_id':getattr(reaction,'move_id',None) or (context or {}).get('move_id') or
                               f'{plan.side}:{work.turn}:{work.normal_round[plan.side]}:{plan.card_number}'}
            if reaction is not None:
                current['reaction_state']=reaction
            if loc is not None and 'loc' not in current:
                current['loc']=loc
            target=location if destination is None else destination
            rr=response(work,deepcopy(f),location,target,deepcopy(edge),current)
            if not isinstance(rr,dict) or rr.get('implemented') is not True or not rr.get('source_sections'):
                raise RulesBlocked('Response adapter has not certified the actual window',subsystem='military_responses')
            entries.append({'kind':'response','window':window,'from':location,'to':target,'details':deepcopy(rr)})
            if rr.get('cancelled') or rr.get('stop'):
                stopped='response_cancelled' if rr.get('cancelled') else 'response_stop'
            if rr.get('movement_limit') is not None:
                limit=rr['movement_limit']
                if type(limit) is not int or limit<0:
                    raise ValueError('Response movement limit must be actual nonnegative MPs')
                allowance=min(allowance,limit)
                if window!='activation' and spent>=allowance:
                    stopped='response_movement_limit'
            if rr.get('formation') is not None:
                f=deepcopy(rr['formation']);_check_payload(work,f)
            battle_context=rr.get('battle_context',{})
            if not isinstance(battle_context,dict):
                raise TypeError('Response battle context must be an explicit mapping')
            for key,value in battle_context.items():
                if key=='responses':
                    current[key]=tuple(current.get(key,()))+tuple(value)
                else:
                    current[key]=value
            return current
        response_window('activation',-1)
        for index,step in enumerate(plan.steps):
            if stopped:
                break
            if work.game_over:
                stopped='game_over'; break
            if step.action=='transfer':
                if plan.activation_use=='EC' and any((step.pickup_infantry,step.pickup_cavalry,step.pickup_generals)):
                    claim=(context or {}).get('campaign_pickup')
                    if claim is None:
                        raise RulesBlocked('Campaign pickup needs its actual unused-component ledger claim',subsystem='campaign_components')
                    claim(work,deepcopy(f),location,step)
                protected=plan.second_in_command
                if f['kind']=='ARMY':
                    a=work.armies[f['army']]
                    candidates=[g for g in f['generals'] if g!=f['commander'] and not work.generals[g]['cavalry']]
                    if candidates:
                        highest=max(work.generals[g]['political'] for g in candidates)
                        tied=sorted(g for g in candidates if work.generals[g]['political']==highest)
                        protected=protected if protected in tied else tied[0]
                    else:
                        protected=None
                _transfer(work,f,location,step,protected)
                steps_executed.append({'index':index,'action':'transfer','space':location,'formation':deepcopy(f)})
                continue
            if step.action!='remove_pc' and spent>=allowance:
                stopped='movement_limit';break
            if step.action in {'convert','remove_pc'}:
                response_window('before_expenditure',index)
                if stopped:
                    break
            if step.action=='convert':
                # A conversion is the mover's option at the moment it is made:
                # one the live position no longer allows (battle losses, a
                # merger, supply or control changed on the way) is skipped and
                # costs nothing, rather than voiding the whole move.
                # (_army_convert raises ValueError only before it changes anything.)
                try:
                    _army_convert(work,graph,f,location,loc,transactions,entries,supply_checks)
                except ValueError as exc:
                    entries.append({'kind':'conversion_not_possible','space':location,'reason':str(exc)})
                    steps_executed.append({'index':index,'action':'convert_skipped','space':location,'movement_spent':spent})
                    continue
                spent+=1; _checkpoint(work)
            elif step.action=='remove_pc':
                s=work.spaces[location]
                cavalry_only=f['kind']=='CAVALRY' or (f['kind']=='ARMY' and f['infantry']==0 and f['cavalry'])
                if not cavalry_only or s.home_side not in {None,plan.side}:
                    raise ValueError('Cavalry may remove an enemy PC only in a friendly-original or Border space')
                if s.pc!=_enemy(plan.side):
                    # Settled ruling 19 (as for a conversion): a PC removal the
                    # live position no longer allows is skipped at no cost.
                    entries.append({'kind':'pc_removal_not_possible','space':location})
                    steps_executed.append({'index':index,'action':'remove_pc_skipped','space':location,'movement_spent':spent})
                    continue
                s.pc=None
                entries.append({'kind':'cavalry_pc_removed','space':location,'side':plan.side})
            else:
                edge=_edge(graph,work,location,step,plan.side,plan.card_number,plan.kind,campaign=plan.activation_use=='EC')
                _crossing(work,graph,f,location,step.destination,edge,crossing,checks)
                if plan.rail_bonus and (step.mode!='rail' or work.control_of(location)!=plan.side or work.control_of(step.destination)!=plan.side or _sp(work,step.destination,_enemy(plan.side))):
                    raise ValueError('Live position no longer permits the whole-move friendly rail bonus')
                if _formation_sp(f)==0 and (work.control_of(step.destination)==_enemy(plan.side) or _sp(work,step.destination,_enemy(plan.side)) or work.spaces[step.destination].fort==_enemy(plan.side)):
                    raise ValueError('An active general moving alone cannot enter an enemy-controlled/occupied space')
                response_window('before_expenditure',index,step.destination,edge)
                if stopped:
                    break
                current_context=response_window('entry',index,step.destination,edge)
                if stopped:
                    break
                target=step.destination; enemy=_enemy(plan.side)
                defending_sp=_sp(work,target,enemy)
                fort=work.spaces[target].fort==enemy or (work.spaces[target].coastal_fort and work.spaces[target].control==enemy)
                if defending_sp and _formation_sp(f)>=10*defending_sp and not fort:
                    from .battle import remove_destroyed_force
                    eliminated=remove_destroyed_force(work,enemy,target,cause='overrun')
                    entries.append({'kind':'overrun','space':target,'eliminated':eliminated,
                                    'attacker_sp':_formation_sp(f),'defender_sp':defending_sp})
                    if plan.side=='USA':
                        record_union_battle_victory_while_ep_held(work,total_prebattle_sp=6,winner='USA')
                    relocate_formation(work,f,location,target)
                    old=location;location=target;spent+=1
                    _mark_transit(work,f,location)
                    _stationary_floor(work,old,plan.side,transactions=transactions,entries=entries)
                    _capture_entry(work,f,location,transactions,entries)
                elif defending_sp:
                    if battle is None:
                        raise RulesBlocked('Entry battle/overrun has no implemented resolver',subsystem='military_battle')
                    current_context=response_window('battle_start',index,target,edge,inherited=current_context)
                    if stopped:
                        break
                    result=battle(work,deepcopy(f),location,target,current_context)
                    if not isinstance(result,dict) or not all(k in result for k in ('location','surviving_formation','continue_allowed','entry_consumed','details')):
                        raise RulesBlocked('Battle resolver returned no complete actual result',subsystem='military_battle')
                    entries.append({'kind':'battle','details':deepcopy(result['details'])})
                    after_battle=(context or {}).get('after_battle') or getattr(response,'after_battle',None)
                    if after_battle is not None:
                        after_battle(work,deepcopy(result),current_context)
                    if reaction is not None:
                        reaction.battle_finished()
                    spent+=1 if result['entry_consumed'] else 0
                    location=result['location']; f=deepcopy(result['surviving_formation'])
                    if f is None:
                        stopped='formation_eliminated'; break
                    _mark_transit(work,f,location)
                    # A battle casualty can take the activated general: the
                    # survivors stay where the battle left them and the move ends.
                    commander_lost=not f.get('leaderless') and f.get('commander') not in f['generals']
                    if not commander_lost:
                        _check_payload(work,f)
                    if location==target:
                        _remove_defeated_counterfort(work,plan.side,location,transactions,entries)
                        _checkpoint(work)
                        formal_winner=result['details'].get('winner')
                        if work.capitals[enemy]==location and formal_winner not in SIDES:
                            raise RulesBlocked('Capital battle entry requires the formal winner',subsystem='capital_capture')
                        if not work.game_over:
                            _capture_entry(work,f,location,transactions,entries,
                                           formal_battle_winner=formal_winner,battle_occurred=True)
                    if not result['continue_allowed'] or commander_lost:
                        stopped='commander_casualty' if commander_lost else 'battle_stop'; break
                else:
                    _empty_fort(work,f,target,transactions,entries)
                    _checkpoint(work)
                    _displace_enemy_generals(work,plan.side,target,entries)
                    relocate_formation(work,f,location,target)
                    old=location;location=target;spent+=1
                    _mark_transit(work,f,location)
                    _stationary_floor(work,old,plan.side,transactions=transactions,entries=entries)
                    if not work.game_over:
                        _capture_entry(work,f,location,transactions,entries)
                _checkpoint(work)
            steps_executed.append({'index':index,'action':step.action,'space':location,'movement_spent':spent})
        work.__dict__.pop('_in_transit',None)   # the move is over: full checks again
        if f is not None:
            planned=[x.destination for x in plan.steps if x.action=='move']
            if planned and location!=planned[-1] and _sp(work,location,plan.side):
                # Settled ruling 21: a move stopped short of its endpoint (by a
                # response or a battle) in a friendly stack over the general
                # limit sheds the excess generals as after a battle.
                from .battle import _repair_density
                from .phase_actions import choose_excess_generals
                _final_membership(work,f,location,transactions,floor=False)
                _repair_density(work,location,plan.side,{'choose_excess_generals':choose_excess_generals})
            else:
                _final_membership(work,f,location,transactions)
        #Actual general-support checks apply to the whole resulting board.
        work.validate()
        return EffectReceipt(f'land-{plan.kind.lower()}-{plan.origin}-{location}',
            ('4.1A','5.11-5.15','5.21-5.29','5.31-5.37','5.51-5.55','5.66','5.7-5.10','6.24-6.26','6.81','11.22','12.2','12.6','12.11'),
            details={'plan':asdict(plan),'endpoint':location,'formation':deepcopy(f),
                     'movement_spent':spent,'movement_allowance':allowance,
                     'stopped':stopped,'steps_executed':steps_executed,'entries':entries,
                     'sw_transactions':transactions,'crossing_checks':checks,'supply_checks':supply_checks,
                     'scope':'Actual ordinary land operation with explicit response/battle dependencies; not policy generation or a complete game'})

    if _effect_only:
        return effect(state)
    if plan.activation_use=='EVENT':
        return driver.play_normal(plan.side,plan.card_number,'EC',effect,
              authorization=CardAuthorization(event_legal=True,
                  remove_on_event=CARDS[plan.card_number]['event_disposition_prototype']=='Card Removed',
                  source_sections=('4.21','Strategy card '+str(plan.card_number))))
    return driver.play_normal(plan.side,plan.card_number,'OC',effect,
              authorization=CardAuthorization(minimum_ops=state.generals[plan.commander]['strategy'],source_sections=('4.1A','5.14')))


def execute_prepared_military_activation(state: WorldState, graph: MapGraph,
                                          plan: MilitaryPlan, loc=None, **dependencies):
    """Atomically resolve one Campaign land activation without paying twice.

    The caller must consume the outer ledger's real activation/component slot
    before invoking this function and report its exact infantry token changes.
    ``campaign_pickup`` in context must reserve any newly carried actual SP,
    cavalry or regular general before that pickup is executed.
    """
    if not isinstance(plan,MilitaryPlan) or plan.activation_use!='EC':
        raise ValueError('Use an actual prepared Campaign military activation')
    if '_effect_only' in dependencies:
        raise ValueError('Use the public Campaign adapter')
    work=state.clone()
    receipt=play_prepared_military_move(TurnDriver(work),graph,plan,loc,
                                      _effect_only=True,**dependencies)
    work.validate();state.replace_with(work)
    return receipt


def play_create_army(driver: TurnDriver, side: str, card_number: int, space: str,
                     army_name: str, commander: str, loc) -> EffectReceipt:
    """Create exactly one available Army with a real2/3OC under5.21-5.22."""
    state=driver.state;_normal_card_gate(state,side,card_number)
    if CARDS[card_number]['ops']<2:
        raise ValueError('Army creation costs an actual2or3OC')
    if army_name not in ARMY_MARKERS[side] or army_name in state.armies:
        raise ValueError('Use an available actual same-side Army marker')
    if any(x.get('name')==army_name for x in state.army_return_track):
        raise ValueError('Removed Army marker is unavailable until its actual return')
    if space not in state.spaces or state.control_of(space)!=side or state.spaces[space].army is not None:
        raise ValueError('Army creation needs a controlled space without an existing Army')
    s=state.spaces[space]
    if _sp(state,space,side)<5 or _sp(state,space,_enemy(side)):
        raise ValueError('Army creation needs at leastfive actual friendlySP and no enemy force')
    eligible=_regulars(state,space,side)
    if commander not in eligible or state.generals[commander]['political']!=max(state.generals[g]['political'] for g in eligible):
        raise ValueError('New Army commander must be a present highest-political regular general')

    def effect(work):
        checks=[];transactions=[]
        supplied=_query_loc(loc,work,side,space,checks)
        if supplied is None:
            raise RulesBlocked('Army creation requires an actual known LOC',subsystem='supply')
        if not supplied:
            raise ValueError('Army creation requires in-supplySPs')
        s=work.spaces[space]
        #5.22 refers to other map generals, excluding all Army display generals.
        outside=[g for n,t in work.spaces.items() if t.army is None and n!=space
                 for g in t.generals if work.generals[g]['side']==side and not work.generals[g]['cavalry'] and
                 work.generals[g]['political']>work.generals[commander]['political']]
        if outside:
            _sw(work,side,-2,'Army creation political precedence',transactions)
        s.army=army_name
        work.armies[army_name]={'side':side,'space':space,'commander':commander,
                              'subordinates':[g for g in s.generals if g!=commander],
                              'cavalry':list(s.cavalry),'elite':0}
        _checkpoint(work);work.validate()
        return EffectReceipt('create-'+army_name,('4.1B','5.21','5.22'),details={
            'army':army_name,'space':space,'commander':commander,'sp':min(15,_sp(work,space,side)),
            'space_excess_sp':max(0,_sp(work,space,side)-15),
            'higher_map_generals':outside,'sw_transactions':transactions,'supply_checks':checks})
    return driver.play_normal(side,card_number,'OC',effect,authorization=CardAuthorization(minimum_ops=2,source_sections=('5.21',)))


def play_build_fort(driver: TurnDriver, side: str, card_number: int, space: str,
                    loc) -> EffectReceipt:
    """Place one actual counterfort, paying Union1+OC or Confederate3OC."""
    state=driver.state;_normal_card_gate(state,side,card_number)
    minimum=1 if side=='USA' else 3
    if CARDS[card_number]['ops']<minimum:
        raise ValueError('Actual card cannot pay this faction fort construction cost')
    if space not in state.spaces or state.control_of(space)!=side:
        raise ValueError('Fort construction needs a controlled actual space')
    s=state.spaces[space]
    if s.fort is not None or s.coastal_fort or _sp(state,space,_enemy(side)):
        raise ValueError('No second fort, coastal-fort overlay or enemy force is allowed')
    if state.available_forts[side]<1:
        raise ValueError('No actual fort counter is available')
    def effect(work):
        checks=[]
        supplied=_query_loc(loc,work,side,space,checks)
        if supplied is None:
            raise RulesBlocked('Fort construction requires an actual known LOC',subsystem='supply')
        if not supplied:
            raise ValueError('Fort construction requires supply')
        work.spaces[space].fort=side;work.available_forts[side]-=1
        work.validate()
        return EffectReceipt('build-fort-'+space,('4.1E','6.86'),details={
            'side':side,'space':space,'supply_checks':checks,'forts_remaining':work.available_forts[side]})
    return driver.play_normal(side,card_number,'OC',effect,authorization=CardAuthorization(minimum_ops=minimum,source_sections=('6.86',)))
