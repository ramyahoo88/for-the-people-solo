"""Forward to Richmond! (#3; rules 4.26 and 4.61-4.65, 2006 card list).

Union event: the Union activates a Union Army within four spaces of Richmond
whose commander is not the default commander (4.61, 4.63). The Army moves by
a shortest path toward Richmond (the Union chooses among equal paths), takes
all of its SP with it and picks up or drops no general (4.62). If the move
starts in a fort space one SP may stay behind; if that was the Army's last
SP the move is complete. The Army may convert spaces on the way (which may
use up its movement), must attack if possible, and its move ends when it
enters Richmond and converts the space if possible. 4.64: the same applies
when Richmond is already Union controlled.

Confederate event: legal only while the Union holds a card (4.65) and a
qualifying Union Army exists (4.61). The Confederate draws one Union card at
random and discards it; the Union then uses Forward to Richmond as its card
play for its next strategy round (4.26). The engine models that literally:
the played card goes to the Union hand, and the Union's next normal play
must be that card as its Union event.

Ruling: if no qualifying Army exists when the Union must make that play, the
card is played with no effect (the round is spent).
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy

from .state import RulesBlocked
from .turns import CARDS, CardAuthorization, EffectReceipt, TurnDriver

FTR = 3
RICHMOND = 'Richmond'
DUE = 'forward_to_richmond_due'
REACH = 4


def _land_edges(state, graph, name):
    for other, edge in graph.structural_neighbors(name, mode='land', turn=state.turn):
        if other in state.spaces and edge.get('ordinary_strategy_movement') is not False:
            yield other, edge


def richmond_distance(state, graph):
    """Map distance in land connections from every space to Richmond."""
    dist = {RICHMOND: 0}
    queue = deque([RICHMOND])
    while queue:
        name = queue.popleft()
        for other, _edge in _land_edges(state, graph, name):
            if other not in dist:
                dist[other] = dist[name] + 1
                queue.append(other)
    return dist


def qualifying_armies(state, graph, dist=None):
    """Union Armies within four spaces of Richmond with a non-default commander."""
    dist = richmond_distance(state, graph) if dist is None else dist
    return sorted(name for name, a in state.armies.items()
                  if a['side'] == 'USA' and a.get('commander') is not None and not a.get('transit_with')
                  and dist.get(a['space'], REACH + 1) <= REACH)


def forced_round_due(state):
    return bool(state.event_flags.get(DUE))


def _fort_space(s):
    return s.fort == 'USA' or bool(s.coastal_fort and s.control == 'USA')


def next_steps(state, graph, location, dist):
    """Legal single steps that shorten the distance to Richmond by one."""
    from .military import MilitaryStep
    here = dist.get(location)
    if here is None or here == 0:
        return []
    out = []
    for other, edge in sorted(_land_edges(state, graph, location), key=lambda x: (x[0], x[1]['source_record_id'])):
        if dist.get(other) != here - 1:
            continue
        target = state.spaces[other]
        if edge['blue_bar_at_endpoints'].get(other) and (target.fort == 'CSA' or (target.coastal_fort and target.control == 'CSA')):
            continue   # no river crossing into an enemy fort
        for mode in ('road', 'rail'):
            if mode in edge['modes'] and graph.available(edge, mode, state.turn):
                out.append(MilitaryStep('move', other, edge['source_record_id'], mode))
                break
    return out


def _composition(state, army, leave):
    record = state.armies[army]
    origin = record['space']
    s = state.spaces[origin]
    if leave not in (0, 1) or (leave and not _fort_space(s)):
        raise ValueError('One SP may stay behind only when the move starts in a fort space (4.62)')
    from .military import CAPACITY
    cavalry = tuple(sorted(c for c in s.cavalry if state.cavalry[c]['side'] == 'USA'))
    if len(cavalry) > CAPACITY['ARMY']:
        cavalry = cavalry[:CAPACITY['ARMY']]
    # Ruling: "all its SP" is the Army itself, at most 15 SP (5.24); SP in
    # the space beyond an Army's maximum are not part of it and stay.
    infantry = min(s.infantry['USA'] - leave, CAPACITY['ARMY'] - len(cavalry))
    if infantry < 0:
        raise ValueError('The Army has no SP to leave behind')
    return record, origin, infantry, cavalry


def _prepare(work, graph, army, leave, steps):
    from .military import _as_step, prepare_military_move
    record, origin, infantry, cavalry = _composition(work, army, leave)
    if infantry + sum(work.cavalry[c]['sp'] for c in cavalry) == 0:
        return None, 'last_sp_left_behind'
    dist = richmond_distance(work, graph)
    steps = tuple(_as_step(x) for x in steps or ())
    location, cost = origin, 0
    for step in steps:
        if step.action == 'move':
            if location == RICHMOND:
                raise ValueError('The move ends when the Army enters Richmond (4.62)')
            if dist.get(step.destination) != dist[location] - 1:
                raise ValueError('Forward to Richmond moves along a shortest path to Richmond (4.62)')
            location = step.destination
            cost += 1
        elif step.action == 'convert':
            cost += 1
        else:
            raise ValueError('Forward to Richmond picks up or drops nothing; only moves and conversions')
    if not steps:
        if location == RICHMOND or not next_steps(work, graph, location, dist):
            return None, 'no_move_possible'
        raise ValueError('The Army must move toward Richmond')

    def build(seq):
        return prepare_military_move(work, graph, 'USA', FTR, kind='ARMY', commander=record['commander'],
                                     infantry=infantry, cavalry=cavalry, army=army, steps=seq,
                                     elite=record.get('elite', 0), _campaign=True)
    plan = build(steps)
    if cost < plan.movement_allowance:
        if location != RICHMOND:
            for extra in next_steps(work, graph, location, dist):
                try:
                    build(steps + (extra,))
                except ValueError:
                    continue
                raise ValueError('The Army must move as close to Richmond as possible (4.62)')
        elif work.control_of(RICHMOND) != 'USA' and work.capitals.get('CSA') != RICHMOND and infantry \
                and steps[-1].action != 'convert':
            raise ValueError('Having entered Richmond the Army converts it if possible (4.62)')
    return plan, None


def _validate_choices(choices):
    extra = set(choices) - {'army', 'leave', 'steps'}
    if extra:
        raise ValueError('Unsupported choices may not be silently ignored: ' + ','.join(sorted(extra)))


def prepare_forward_to_richmond(state, graph, choices):
    """Validate the Union event on a reserved clone; no dice."""
    from .military import _normal_card_gate
    _normal_card_gate(state, 'USA', FTR)
    auth = CardAuthorization(event_legal=True, source_sections=('4.26', '4.6'))
    TurnDriver(state)._check_card_use('USA', FTR, 'EC', auth, kind='normal')
    _validate_choices(choices)
    work = state.clone()
    work.deck.reserve('USA', FTR, 'EC', kind='normal')
    armies = qualifying_armies(work, graph)
    army = choices.get('army')
    if army is None:
        if armies:
            raise ValueError('Activate one of the qualifying Union Armies: ' + ', '.join(armies))
        if not forced_round_due(state):
            raise ValueError('No Union Army with a regular commander is within four spaces of Richmond (4.61)')
        return work, None, 'no_qualifying_army'
    if army not in armies:
        raise ValueError('That Army does not qualify (within four spaces, non-default commander)')
    plan, reason = _prepare(work, graph, army, int(choices.get('leave', 0)), choices.get('steps'))
    return work, plan, reason


def play_forward_to_richmond(driver, graph, choices, services):
    state = driver.state
    prepare_forward_to_richmond(state, graph, choices)
    forced = forced_round_due(state)

    def effect(work):
        from .military import execute_prepared_military_activation
        details = {'card': FTR, 'side': 'USA', 'forced_by_confederate_play': forced,
                   'army': choices.get('army'), 'left_behind': int(choices.get('leave', 0))}
        army = choices.get('army')
        if army is None:
            details['no_effect'] = 'no_qualifying_army'
            return EffectReceipt('forward-to-richmond-no-army', ('4.26', '4.61'), details=details)
        plan, reason = _prepare(work, graph, army, int(choices.get('leave', 0)), choices.get('steps'))
        if plan is None:
            details['no_effect'] = reason
            return EffectReceipt('forward-to-richmond-complete', ('4.62',), details=details)
        response = services.response_policy
        context = {'loc': services.supply, 'convert_if_possible': True,
                   'after_battle': response.after_battle if response else None}
        receipt = execute_prepared_military_activation(work, graph, plan, services.supply,
                                                       crossing=services.crossing, response=response,
                                                       battle=services.battle, context=context)
        details['activation'] = deepcopy(receipt.details)
        details['sw_transactions'] = list(receipt.details.get('sw_transactions', ()))
        return EffectReceipt('forward-to-richmond', ('4.26', '4.61', '4.62', '4.63', '4.64'), details=details)

    return driver.play_normal('USA', FTR, 'EC', effect,
                              authorization=CardAuthorization(event_legal=True, remove_on_event=False,
                                                              source_sections=('4.26', '4.6')))


def confederate_event(state, ctx, details, *, allow_random):
    """4.65/4.61 gates, the blind random discard and the forced Union play."""
    from .board_events import _random_discard
    if not state.hands['USA']:
        raise ValueError('Forward to Richmond needs a Union card to discard (4.65)')
    if ctx.graph is None:
        raise RulesBlocked('Forward to Richmond needs the map to find a qualifying Army', subsystem='board_event')
    armies = qualifying_armies(state, ctx.graph)
    if not armies:
        raise ValueError('No Union Army with a regular commander is within four spaces of Richmond (4.61)')
    details['qualifying_armies'] = armies
    if allow_random:
        _random_discard(state, ctx, 'CSA', details)
    else:
        details['randomness_deferred'] = True
    state.event_flags[DUE] = True
    details['forced_union_play'] = 'Union uses Forward to Richmond as its next card play (4.26)'
    return details


def _view_distance(view, graph):
    spaces = view['spaces']
    dist = {RICHMOND: 0}
    queue = deque([RICHMOND])
    while queue:
        name = queue.popleft()
        for other, edge in graph.structural_neighbors(name, mode='land', turn=view['turn']):
            if other in spaces and other not in dist and edge.get('ordinary_strategy_movement') is not False:
                dist[other] = dist[name] + 1
                queue.append(other)
    return dist


def view_qualifying_armies(view, graph, dist=None):
    dist = _view_distance(view, graph) if dist is None else dist
    return sorted(n for n, a in view['armies'].items()
                  if a['side'] == 'USA' and a.get('commander') is not None and not a.get('transit_with')
                  and dist.get(a['space'], REACH + 1) <= REACH)


def choices_for(view, graph, *, forced):
    """Union choices: one maximal shortest-path move per qualifying Army.

    Bot tie-breaks among equal shortest paths: the weakest Confederate
    opposition, then no Confederate fort, then space name. One SP stays to
    garrison a fort the move starts in when the Army has two or more.
    Returns (target, choices, route_summary) triples.
    """
    from .planner import _control, _sp
    spaces = view['spaces']
    dist = _view_distance(view, graph)
    armies = view_qualifying_armies(view, graph, dist)
    if not armies:
        return [('', {'army': None}, None)] if forced else []
    out = []
    for army in armies:
        origin = view['armies'][army]['space']
        s = spaces[origin]
        fort = s['fort'] == 'USA' or (s['coastal_fort'] and _control(s) == 'USA')
        leave = 1 if fort and s['infantry']['USA'] >= 2 else 0
        location, steps, opposition = origin, [], []
        while location != RICHMOND and len(steps) < 6:
            here = dist[location]
            options = []
            for other, edge in graph.structural_neighbors(location, mode='land', turn=view['turn']):
                if other not in spaces or dist.get(other) != here - 1 or edge.get('ordinary_strategy_movement') is False:
                    continue
                t = spaces[other]
                if edge['blue_bar_at_endpoints'].get(other) and (t['fort'] == 'CSA' or (t['coastal_fort'] and _control(t) == 'CSA')):
                    continue
                mode = next((m for m in ('road', 'rail') if m in edge['modes'] and graph.available(edge, m, view['turn'])), None)
                if mode is not None:
                    options.append(((_sp(view, 'CSA', other), int(t['fort'] == 'CSA'), other),
                                    {'action': 'move', 'destination': other,
                                     'edge_id': edge['source_record_id'], 'mode': mode}))
            if not options:
                break
            options.sort(key=lambda x: x[0])
            step = options[0][1]
            steps.append(step)
            location = step['destination']
            opposition.append(_sp(view, 'CSA', location))
        if location == RICHMOND and steps and len(steps) < 6 and _control(spaces[RICHMOND]) != 'USA' \
                and view['capitals'].get('CSA') != RICHMOND:
            steps.append({'action': 'convert'})
        moving = min(15, s['infantry']['USA'] - leave + sum(view['cavalry'][c]['sp'] for c in s['cavalry']
                                                            if view['cavalry'][c]['side'] == 'USA'))
        summary = {'army': army, 'origin': origin, 'endpoint': location, 'reaches_richmond': location == RICHMOND,
                   'moving_sp': moving, 'max_opposition': max(opposition, default=0),
                   'origin_is_capital': view['capitals'].get('USA') == origin}
        out.append((location, {'army': army, 'leave': leave, 'steps': steps}, summary))
    return out
