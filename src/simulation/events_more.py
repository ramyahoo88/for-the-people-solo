"""Board effects for the events the first adapter left out (2006 GMT card list).

Each effect follows the publisher's card list wording as read for this
engine; the module docstring of every branch names its card. Choices are
explicit and validated; a die is drawn only on actual play (``allow_random``),
never while a plan is prepared. Owner choices a card leaves to the opposing
player have a fixed convention, documented where they are made.
"""
from __future__ import annotations

from collections import deque
import random

from .state import RulesBlocked, SIDES
from .phases import COASTAL_PORTS, _sw
from .supply import BR_PORTS, COASTAL_GUARDS, SupplyResult
from ..phase_math import compute_attrition

# Normal-round effects added here. #1 and #105 also keep their response
# branches in responses.py; #75's concentration branch is in events_moves.
EXTRA_EVENT_IDS = frozenset({1, 3, 4, 6, 15, 16, 73, 74, 75, 76, 78, 92, 105, 111, 115, 122, 124})
# Printed branches not yet executable (the card's other branch is).
PARTIAL_BRANCHES = {}
# Cards whose only event is a response window: no normal-round event exists.
RESPONSE_ONLY_IDS = frozenset({7, 8, 89, 107, 112, 130})
CRISIS_STATES = frozenset({'Tennessee', 'Alabama', 'Mississippi', 'Arkansas', 'Louisiana', 'Texas'})
WESTERN_CONCENTRATION_EXCLUDED = frozenset({'Virginia', 'North Carolina', 'South Carolina', 'Florida'})


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


def _total(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == side)


def _enemy_fort(state, side, name):
    s = state.spaces[name]
    return s.fort == _enemy(side) or bool(s.coastal_fort and s.control == _enemy(side))


def within(state, graph, origin, distance, *, river=False, special=False):
    """Spaces within ``distance`` connections of ``origin`` (land; rivers/special paths only when printed)."""
    modes = ['land'] + (['river'] if river else []) + (['special_path'] if special else [])
    dist = {origin: 0}
    queue = deque([origin])
    while queue:
        name = queue.popleft()
        if dist[name] == distance:
            continue
        for mode in modes:
            for other, _edge in graph.structural_neighbors(name, mode=mode, turn=state.turn,
                                                           ordinary_strategy_round=False):
                if other in state.spaces and other not in dist:
                    dist[other] = dist[name] + 1
                    queue.append(other)
    return dist


def _die(state, details, label):
    if state.dice_rng_state is None:
        raise RulesBlocked('Event die has no seeded game RNG', subsystem='event_randomness')
    rng = random.Random()
    rng.setstate(state.dice_rng_state)
    value = rng.randint(1, 6)
    state.dice_rng_state = rng.getstate()
    details.setdefault('dice', []).append({'purpose': label, 'die': value})
    return value


def _pick(state, details, label, items):
    if state.dice_rng_state is None:
        raise RulesBlocked('Random event selection has no seeded game RNG', subsystem='event_randomness')
    rng = random.Random()
    rng.setstate(state.dice_rng_state)
    index = rng.randrange(len(items))
    state.dice_rng_state = rng.getstate()
    details.setdefault('random_selections', []).append({'purpose': label, 'index': index, 'item': items[index]})
    return items[index]


def _keys(choices, permitted):
    unknown = set(choices) - set(permitted)
    if unknown:
        raise ValueError('Unsupported choices may not be silently ignored: ' + ','.join(sorted(unknown)))


def _loc_status(ctx, state, side, name):
    if ctx.loc is None:
        raise RulesBlocked('Event needs the live LOC service', subsystem='event_loc')
    result = ctx.loc(state, side, name)
    status = result.status if isinstance(result, SupplyResult) else getattr(result, 'status', result)
    if status == 'unknown':
        raise RulesBlocked('Event force LOC is unknown', subsystem='event_loc', details={'space': name})
    return status == 'supplied'


# ----------------------------------------------------------------- attrition
def _attrition(state, ctx, affected, name, details):
    """#1 (normal branch) and #124: one force executes attrition, then forage without a LOC (9.1, 9.2)."""
    from .battle import apply_force_loss
    from .phase_actions import default_sp_losses, choose_excess_generals
    total = _total(state, affected, name)
    if total < 1:
        raise ValueError('The event needs an actual enemy force')
    context = {'choose_excess_generals': choose_excess_generals}
    record = {'space': name, 'side': affected, 'before': total}
    normal = compute_attrition(total, True).normal_loss
    if normal:
        cavalry = default_sp_losses(state.public_view(affected), affected, name, normal)
        result = apply_force_loss(state, affected, name, normal, cavalry_losses=cavalry,
                                  cause='event attrition 9.1', context=context)
        details.setdefault('sw_transactions', []).extend(result.get('sw_transactions', []))
    remaining = _total(state, affected, name)
    forage = compute_attrition(remaining, True).normal_loss if remaining else 0
    supplied = None
    if forage:
        supplied = _loc_status(ctx, state, affected, name)
        if not supplied:
            cavalry = default_sp_losses(state.public_view(affected), affected, name, forage)
            result = apply_force_loss(state, affected, name, forage, cavalry_losses=cavalry,
                                      cause='event forage 9.2', context=context)
            details.setdefault('sw_transactions', []).extend(result.get('sw_transactions', []))
        else:
            forage = 0
    record.update(normal_loss=normal, forage_loss=forage, supplied=supplied, after=_total(state, affected, name))
    details['attrition'] = record
    return details


def attrition_losses(state, loc, affected, name):
    """Expected (normal, forage) losses for the bot's choice; no state change."""
    total = _total(state, affected, name)
    normal = compute_attrition(total, True).normal_loss
    remaining = total - normal
    forage = compute_attrition(remaining, True).normal_loss if remaining else 0
    if forage:
        status = loc(state, affected, name)
        status = getattr(status, 'status', status)
        if status != 'out_of_supply':
            forage = 0
    return normal, forage


# ----------------------------------------------------------------- generals
def _general_casualty(state, name, details, *, killed):
    """A general killed or wounded by an event (5.54 for a cavalry general)."""
    from .battle import _remove_cavalry, _track_general
    general = state.generals[name]
    space = general.get('space')
    if general['cavalry']:
        unit = next((c for c, u in state.cavalry.items() if u.get('general', c) == name), None)
        if unit is None:
            raise RulesBlocked('Cavalry general has no actual Brigade', subsystem='cavalry_identity')
        side = state.cavalry[unit]['side']
        if killed:
            _remove_cavalry(state, unit, killed=True)
        else:
            # Settled ruling: a wounded cavalry general leaves his Brigade's SP
            # on the map as infantry and returns as a reinforcement (5.51).
            _remove_cavalry(state, unit, killed=False)
            state.spaces[space].infantry[side] += 1
    else:
        _track_general(state, name, killed=killed)
        if not killed:
            general.update(return_turn=state.turn + 1, arrival_turn=state.turn + 1)
    for army in state.armies.values():
        if army.get('second_in_command') == name:
            army.pop('second_in_command', None)
    details.setdefault('general_casualties', []).append({'general': name, 'space': space,
                                                        'result': 'killed' if killed else 'wounded'})


def _repair(state, space, side):
    from .battle import _repair_density
    from .phase_actions import choose_excess_generals
    if space is not None:
        _repair_density(state, space, side, {'choose_excess_generals': choose_excess_generals})


def _costly_mistake(state, side, choices, details, allow_random):
    """#4: an enemy Army with two or more subordinates; a random one; 1-3 killed, 4-6 wounded."""
    _keys(choices, {'army'})
    enemy = _enemy(side)
    army = choices.get('army')
    record = state.armies.get(army)
    if record is None or record['side'] != enemy:
        raise ValueError('Costly Mistake needs an actual enemy Army')
    space = state.spaces[record['space']]
    subordinates = sorted(g for g in space.generals if state.generals[g]['side'] == enemy and g != record.get('commander'))
    if len(subordinates) < 2:
        raise ValueError('Costly Mistake needs an enemy Army with two or more subordinate generals')
    details['army'] = army
    if not allow_random:
        details['randomness_deferred'] = True
        return details
    victim = _pick(state, details, 'Costly Mistake general', subordinates)
    die = _die(state, details, 'Costly Mistake casualty')
    _general_casualty(state, victim, details, killed=die <= 3)
    _repair(state, record['space'], enemy)
    return details


def _ambush(state, side, choices, details, allow_random):
    """#6: an enemy cavalry general not with an Army; 1-3 killed, 4-6 no effect."""
    _keys(choices, {'target'})
    target = choices.get('target')
    general = state.generals.get(target)
    if general is None or general['side'] != _enemy(side) or not general['cavalry'] or general.get('space') is None:
        raise ValueError('Ambush needs an actual enemy cavalry general on the map')
    space = state.spaces[general['space']]
    if space.army is not None and state.armies[space.army]['side'] == general['side']:
        raise ValueError('Ambush cannot target a cavalry general located with an Army')
    details['target'] = target
    if not allow_random:
        details['randomness_deferred'] = True
        return details
    die = _die(state, details, 'Ambush casualty')
    if die <= 3:
        location = general['space']
        _general_casualty(state, target, details, killed=True)
        _repair(state, location, general['side'])
    return details


def _command(state, side, number, choices, details):
    """#74, #75 (first branch), #76, #78: own command changes at no relief cost."""
    branch = choices.get('branch')
    if branch == 'remove_general':
        if number == 75:
            raise ValueError('Western Concentration Block has no general-removal branch')
        _keys(choices, {'branch', 'general'})
        name = choices.get('general')
        general = state.generals.get(name)
        if general is None or general['side'] != side or general.get('status') != 'map':
            raise ValueError('Remove an actual own general on the map')
        if any(a.get('commander') == name for a in state.armies.values()):
            raise ValueError('This branch removes only a non-commanding general')
        location = general['space']
        from .battle import _remove_cavalry, _track_general
        if general['cavalry']:
            unit = next(c for c, u in state.cavalry.items() if u.get('general', c) == name)
            _remove_cavalry(state, unit, killed=False)
            state.spaces[location].infantry[side] += 1
        else:
            _track_general(state, name)
        state.generals[name].update(status='removed', space=None, return_turn=None, arrival_turn=None)
        for army in state.armies.values():
            if army.get('second_in_command') == name:
                army.pop('second_in_command', None)
        details['general_removed_from_game'] = name
        _repair(state, location, side)
        return details
    if branch != 'relieve':
        raise ValueError('Choose the printed command alternative')
    _keys(choices, {'branch', 'army', 'commander', 'disposition'})
    army_name, new = choices.get('army'), choices.get('commander')
    disposition = choices.get('disposition', 'demote')
    if disposition not in {'demote', 'remove'} or (number == 76 and disposition != 'remove'):
        raise ValueError('Choose the printed relief disposition')
    army = state.armies.get(army_name)
    if army is None or army['side'] != side:
        raise ValueError('Actual friendly Army required')
    if number == 75 and state.spaces[army['space']].state in WESTERN_CONCENTRATION_EXCLUDED:
        raise ValueError('Western Concentration Block excludes Virginia, the Carolinas and Florida')
    old = army.get('commander')
    space = state.spaces[army['space']]
    if old is None or new == old or new not in space.generals:
        raise ValueError('Relief needs the present commander and another present regular general')
    incoming = state.generals[new]
    if incoming['side'] != side or incoming['cavalry'] or incoming['status'] != 'map':
        raise ValueError('Only a revealed friendly regular general may command')
    bypassed = sorted(g for g in space.generals if g not in {old, new} and not state.generals[g]['cavalry']
                      and state.generals[g]['side'] == side
                      and (state.generals[g]['political'] or 0) > (incoming['political'] or 0))
    army['commander'] = new
    army.pop('second_in_command', None)
    space.generals.remove(old)
    state.generals[old].update(space=None, status='returning' if disposition == 'demote' else 'removed')
    if disposition == 'demote':
        state.generals[old].update(return_turn=state.turn + 1, arrival_turn=state.turn + 1)
    else:
        state.generals[old].update(return_turn=None, arrival_turn=None)
    army['subordinates'] = [g for g in space.generals if g != new and not state.generals[g]['cavalry']]
    transactions = details.setdefault('sw_transactions', [])
    # #74, #76, #78: the promotion penalty still applies; #75 is "at no
    # political cost", so no SW at all.
    if bypassed and number != 75:
        _sw(state, side, -2 * len(bypassed), 'promote over ' + ', '.join(bypassed), transactions)
    details.update(army=army_name, old_commander=old, new_commander=new, disposition=disposition,
                   bypassed_generals=bypassed)
    return details


# ---------------------------------------------------------------- PC effects
def _raid(state, ctx, side, number, choices, details):
    """#16, #111, #105 (PC branch): PCs within four spaces of one friendly Cavalry Brigade."""
    from .board_events import _pc_allowed, _place_pc, _remove_weapons
    permitted = {'brigade', 'targets', 'branch'} if number == 105 else {'brigade', 'targets'}
    _keys(choices, permitted)
    if number == 105 and choices.get('branch') != 'pc':
        raise ValueError('Detached Cavalry in a normal round uses its PC branch')
    if number in {16, 111} and side != 'USA':
        raise ValueError('This raid belongs to the Union')
    brigade = choices.get('brigade')
    unit = state.cavalry.get(brigade)
    if unit is None or unit['side'] != side:
        raise ValueError('The raid traces from one actual friendly Cavalry Brigade')
    targets = list(choices.get('targets') or ())
    maximum = 1 if number == 105 else 2
    if not 1 <= len(targets) <= maximum or len(set(targets)) != len(targets) or any(t not in state.spaces for t in targets):
        raise ValueError('Name one to %d distinct actual target spaces' % maximum)
    reach = within(state, ctx.graph, unit['space'], 4, river=True, special=number == 111)
    for name in targets:
        if name not in reach:
            raise ValueError('Raid target lies beyond four spaces of the Brigade')
        s = state.spaces[name]
        if _total(state, _enemy(side), name) or _enemy_fort(state, side, name):
            raise ValueError('Raid target may not contain an enemy SP or fort')
        if number == 111:
            # The card's own exception to 11.3D: blockade-runner ports and
            # resource spaces may be taken; resources are destroyed at once.
            if s.control == side:
                raise ValueError('This target already has the event faction control')
            if state.capitals.get(_enemy(side)) == name or (s.coastal_fort and s.control != side):
                raise ValueError('11.3D event PC cannot take a capital or a coastal fort')
        else:
            _pc_allowed(state, ctx, side, name)
    transactions = details.setdefault('sw_transactions', [])
    for name in targets:
        s = state.spaces[name]
        _place_pc(state, side, name, details)
        if number == 111:
            value = s.resource_value if s.resource_value is not None else \
                (ctx.graph.nodes.get(name, {}).get('properties', {}).get('resource_value') or 0)
            if value and not s.resource_destroyed:
                s.resource_value = value
                s.resource_destroyed = True
                if name not in state.destroyed_resources:
                    state.destroyed_resources.append(name)
                _sw(state, 'USA', value, 'destroy ' + name, transactions)
                _sw(state, 'CSA', -value, 'destroy ' + name, transactions)
                details.setdefault('resources_destroyed', []).append(name)
        if number == 111 and s.control == 'USA':
            # 6.84 (11.3D names Wilson's Raid): a port turned Union takes its
            # ungarrisoned Confederate coastal fort with it.
            from .phases import _capture_coastal
            for fort, port in COASTAL_PORTS.items():
                f = state.spaces[fort]
                if port == name and f.control == 'CSA' and not sum(f.infantry.values()) and not f.cavalry and not f.generals:
                    _capture_coastal(state, fort, 'USA', transactions, details.setdefault('coastal_captures', []))
    details['brigade'] = brigade
    return details


def _mosby(state, ctx, side, choices, details):
    """#15: remove two Union PCs in Virginia within two spaces of Winchester."""
    _keys(choices, {'targets'})
    targets = list(choices.get('targets') or ())
    if not 1 <= len(targets) <= 2 or len(set(targets)) != len(targets):
        raise ValueError('Mosby removes one or two distinct Union PC markers')
    reach = within(state, ctx.graph, 'Winchester, VA', 2)
    for name in targets:
        s = state.spaces.get(name)
        if s is None or s.state != 'Virginia' or s.pc != 'USA' or name not in reach:
            raise ValueError('Mosby targets a Union PC in Virginia within two spaces of Winchester')
    for name in targets:
        state.spaces[name].pc = None
        details.setdefault('pc_removed', []).append(name)
    return details


def _balls_bluff(state, ctx, choices, details):
    """#73: one Union SP, chosen by the Confederacy, within two spaces (rivers count) of a Confederate SP."""
    from .battle import apply_force_loss
    from .phase_actions import choose_excess_generals
    _keys(choices, {'target'})
    target = choices.get('target')
    # 4.24: an SP-removal event takes infantry, never a cavalry SP.
    if target not in state.spaces or state.spaces[target].infantry['USA'] < 1:
        raise ValueError("Ball's Bluff needs an actual Union infantry SP")
    reach = within(state, ctx.graph, target, 2, river=True)
    if not any(_total(state, 'CSA', n) for n in reach):
        raise ValueError("Ball's Bluff target lies beyond two spaces of every Confederate SP")
    result = apply_force_loss(state, 'USA', target, 1, cavalry_losses=(), cause="Ball's Bluff",
                              context={'choose_excess_generals': choose_excess_generals})
    details.setdefault('sw_transactions', []).extend(result.get('sw_transactions', []))
    details['sp_removed'] = target
    return details


def _baltimore(state, choices, details):
    """#92: a Confederate PC in Baltimore, only if the space is vacant."""
    _keys(choices, set())
    s = state.spaces['Baltimore']
    if any(s.infantry.values()) or s.generals or s.cavalry or s.army or s.fort == 'USA':
        raise ValueError('Baltimore must be vacant')
    if s.control == 'CSA':
        raise ValueError('Baltimore is already Confederate')
    before = s.control
    s.pc = 'CSA'
    details.setdefault('pc_changes', []).append({'space': 'Baltimore', 'before': before, 'after': 'CSA'})
    return details


def _galveston(state, choices, details):
    """#115: one SP from a blockade-runner port into its ungarrisoned Union coastal fort, then a Confederate PC."""
    from .phases import _capture_coastal
    _keys(choices, {'port'})
    port = choices.get('port')
    if port not in BR_PORTS or port not in state.spaces:
        raise ValueError('Galveston moves from an actual blockade-runner port')
    fort = COASTAL_GUARDS.get(port)
    if fort is None:
        fort = next((f for f, p in COASTAL_PORTS.items() if p == port), None)
    if fort is None or fort not in state.spaces:
        raise ValueError('This port has no associated coastal fort')
    if state.spaces[port].infantry['CSA'] < 1:
        raise ValueError('Galveston needs a Confederate infantry SP in the port')
    f = state.spaces[fort]
    if f.control != 'USA' or _total(state, 'USA', fort):
        raise ValueError('The coastal fort must be Union-controlled with no Union SP')
    # A Union general alone in the fort (no SP) is displaced as on any entry.
    from .military import _displace_enemy_generals
    _displace_enemy_generals(state, 'CSA', fort, details.setdefault('entries', []))
    state.spaces[port].infantry['CSA'] -= 1
    f.infantry['CSA'] += 1
    _capture_coastal(state, fort, 'CSA', details.setdefault('sw_transactions', []),
                     details.setdefault('coastal_captures', []))
    details.update(port=port, fort=fort)
    return details


def crisis_destinations(state, graph):
    out = []
    for name, s in state.spaces.items():
        if s.state not in CRISIS_STATES or s.control != 'CSA':
            continue
        if _total(state, 'USA', name) or s.fort == 'USA':
            continue
        props = graph.nodes.get(name, {}).get('properties', {})
        resource = (props.get('resource_value') or 0) > 0
        riverine = bool(props.get('port') and (props.get('river_code') or props.get('river_port_codes')))
        if resource or riverine or name in BR_PORTS:
            out.append(name)
    return sorted(out)


def _crisis_in_the_west(state, ctx, choices, details):
    """#122: with two or more Confederate Armies in Virginia, the Confederacy places one in the West.

    Convention for the Confederate player's choice when the event's own
    choices do not name it: the Army with fewer SP (then name) goes, to the
    undestroyed resource space of highest value (then name), else the first
    eligible space by name.
    """
    _keys(choices, {'army', 'destination'})
    in_virginia = sorted(n for n, a in state.armies.items()
                         if a['side'] == 'CSA' and state.spaces[a['space']].state == 'Virginia')
    if len(in_virginia) < 2:
        raise ValueError('Crisis in the West needs two or more Confederate Armies in Virginia')
    destinations = crisis_destinations(state, ctx.graph)
    if not destinations:
        raise ValueError('No eligible western destination')
    # The Confederate choice (Event Guide routine 34): keep the Army that
    # defends Richmond; otherwise send the smaller one.
    army = choices.get('army') or min(in_virginia, key=lambda n: (state.armies[n]['space'] == state.capitals.get('CSA'),
                                                                 _total(state, 'CSA', state.armies[n]['space']), n))
    if army not in in_virginia:
        raise ValueError('The chosen Army must be a Confederate Army in Virginia')

    def value(n):
        props = ctx.graph.nodes.get(n, {}).get('properties', {})
        live = (props.get('resource_value') or 0) if not state.spaces[n].resource_destroyed else 0
        return (-live, n)
    destination = choices.get('destination') or min(destinations, key=value)
    if destination not in destinations:
        raise ValueError('Crisis in the West places the Army in an eligible western space')
    record = state.armies[army]
    origin = record['space']
    space = state.spaces[origin]
    from .military import relocate_formation, _final_membership
    formation = {'side': 'CSA', 'kind': 'ARMY', 'army': army, 'commander': record.get('commander'),
                 'infantry': space.infantry['CSA'],
                 'cavalry': tuple(c for c in space.cavalry if state.cavalry[c]['side'] == 'CSA'),
                 'generals': tuple(g for g in space.generals if state.generals[g]['side'] == 'CSA'),
                 'space': origin}
    from .military import _displace_enemy_generals
    _displace_enemy_generals(state, 'CSA', destination, details.setdefault('entries', []))
    relocate_formation(state, formation, origin, destination)
    _final_membership(state, formation, destination, details.setdefault('sw_transactions', []))
    details.update(army=army, origin=origin, destination=destination)
    return details


def apply_extra_event(state, ctx, side, number, choices, details, *, allow_random):
    if number in RESPONSE_ONLY_IDS:
        raise ValueError('This card has no normal-round event; it is played only in its response window')
    if number in {1, 124}:
        _keys(choices, {'target'})
        if side != 'USA':
            raise ValueError('This attrition event belongs to the Union')
        target = choices.get('target')
        if target not in state.spaces or _total(state, 'CSA', target) < 1:
            raise ValueError('The event targets an actual Confederate force')
        return _attrition(state, ctx, 'CSA', target, details)
    if number == 3:
        if side != 'CSA':
            raise ValueError('The Union Forward to Richmond is an Army move (events_richmond)')
        _keys(choices, set())
        from .events_richmond import confederate_event
        return confederate_event(state, ctx, details, allow_random=allow_random)
    if number == 4:
        return _costly_mistake(state, side, choices, details, allow_random)
    if number == 6:
        return _ambush(state, side, choices, details, allow_random)
    if number == 15:
        return _mosby(state, ctx, side, choices, details)
    if number in {16, 111, 105}:
        return _raid(state, ctx, side, number, choices, details)
    if number == 73:
        return _balls_bluff(state, ctx, choices, details)
    if number in {74, 75, 76, 78}:
        if number == 75 and choices.get('branch') == 'concentration':
            raise RulesBlocked('Strategic concentration is a movement event (see events_moves)',
                               subsystem='event_concentration', details={'card': number})
        return _command(state, side, number, choices, details)
    if number == 92:
        return _baltimore(state, choices, details)
    if number == 115:
        return _galveston(state, choices, details)
    if number == 122:
        return _crisis_in_the_west(state, ctx, choices, details)
    raise RulesBlocked('Event has no effect adapter', subsystem='board_event', details={'card': number})
