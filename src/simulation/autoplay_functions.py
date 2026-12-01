"""Concrete choices for the game functions the move constructor leaves open.

The planner lists relief, reorganization and naval movement as placeholders
("some such play is possible with this card"). Autoplay fills them in here,
following the bot's own procedures:

* NAVAL and naval SUPPORT (Design Specification 5; Force Procedure C-F): a
  Union naval move of up to 3 SP and one general from a Union-controlled port,
  or a Confederate riverine move of one infantry. Landings prefer capturing a
  gate, port or resource; port-to-port reinforcement only feeds an Army, the
  objective or a threatened space.
* COMMAND (Design Specification 5): relieve an Army commander only when the
  replacement lets the Army activate with the remaining hand or brings a better
  battle rating to an Army already facing the enemy; reorganize generals to a
  leaderless Army or to an infantry stack that has no general to lead it.
* Strategic movement (Force Procedure I): fill ranked infantry needs from the
  lowest-priority donors within the real capacity.

Every choice is still assessed and executed by the engine's own adapters.
"""
from __future__ import annotations

from collections import deque
import json

from .naval import NavalResolver, ROOT as _NAVAL_ROOT
from .turns import CARDS

NAVAL_EC_CARDS = (57, 58, 59, 93, 94, 95, 96)   # Foote, Porter, Farragut, Strategy Board (four identical cards)
_NETWORK = None


def naval_resolver(state, graph):
    """A NavalResolver without re-reading the network file for every query."""
    global _NETWORK
    if _NETWORK is None:
        _NETWORK = json.loads((_NAVAL_ROOT / 'data/simulation/naval_network.json').read_text())
    return NavalResolver(state, graph, network=_NETWORK)


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


def _sp(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == side)


def _own_army(state, side, name):
    army = state.spaces[name].army
    return army if army is not None and state.armies[army]['side'] == side else None


def _adjacent_enemy_sp(state, graph, side, name):
    enemy = _enemy(side)
    return sum(_sp(state, enemy, other)
               for other, _edge in graph.structural_neighbors(name, mode='land', turn=state.turn))


def _enemy_within(state, graph, side, name, steps):
    """Force Procedure D's light-package screen: an enemy force within one activation's reach.

    Conservatively, any enemy SP within ``steps`` land connections (a Division's
    5 spaces) could enter the landing space before the next bot play.
    """
    enemy = _enemy(side)
    seen = {name}
    frontier = [name]
    for _ in range(steps):
        nxt = []
        for here in frontier:
            for other, _edge in graph.structural_neighbors(here, mode='land', turn=state.turn):
                if other in seen or other not in state.spaces:
                    continue
                if _sp(state, enemy, other):
                    return True
                seen.add(other)
                nxt.append(other)
        frontier = nxt
    return False


def _regulars(state, side, name):
    return [g for g in state.spaces[name].generals
            if state.generals[g]['side'] == side and not state.generals[g]['cavalry']
            and state.generals[g].get('status') == 'map']


def _protected(state, side, name):
    """Generals an ordinary detachment may not take from an Army (5.36)."""
    army = _own_army(state, side, name)
    if army is None:
        return set()
    record = state.armies[army]
    commander = record.get('commander')
    others = [g for g in _regulars(state, side, name) if g != commander]
    protected = {commander} if commander else set()
    if others:
        high = max(state.generals[g]['political'] or 0 for g in others)
        tied = [g for g in others if (state.generals[g]['political'] or 0) == high]
        second = record.get('second_in_command')
        protected.update([second] if second in tied else tied if len(tied) == 1 else [])
    return protected


def _floor_ok(state, side, name, sp_leaving, generals_leaving, *, guard=0):
    """5.29/5.34 floors (and a soft infantry guard) for the force left behind."""
    s = state.spaces[name]
    remaining = _sp(state, side, name) - sp_leaving
    stay = [g for g in s.generals if state.generals[g]['side'] == side and g not in generals_leaving]
    if s.infantry[side] - (sp_leaving) < guard:
        return False
    if _own_army(state, side, name):
        return remaining >= 1 and len(stay) <= remaining + 3
    if stay and remaining <= 0 and not (s.fort == side or s.coastal_fort):
        return False
    return len(stay) <= remaining + 1


UNION_STATES = ('Illinois', 'Indiana', 'Ohio', 'Maryland', 'Pennsylvania', 'New Jersey', 'Delaware')


def _union_state_exposed(state, graph, name):
    """An original Union state space with an enemy force within two spaces, or in a state
    that already holds a Confederate PC (12.1.2 counts them)."""
    s = state.spaces[name]
    if s.state not in UNION_STATES:
        return False
    if any(x.state == s.state and x.control == 'CSA' for x in state.spaces.values()):
        return True
    return _enemy_within(state, graph, 'USA', name, 2)


def soft_guard(state, graph, side, name):
    """Force Procedure B soft guards for the moves autoplay builds itself.

    The capital keeps 1 infantry, 2 if an enemy land force is adjacent. A
    Union garrison in an exposed original Union state keeps its last infantry.
    """
    guard = 0
    if state.capitals.get(side) == name:
        guard = 2 if _adjacent_enemy_sp(state, graph, side, name) else 1
    if side == 'USA' and state.spaces[name].infantry['USA'] and _union_state_exposed(state, graph, name):
        guard = max(guard, 1)
    return guard


# ---------------------------------------------------------------- naval ----

def _naval_general(state, side, origin):
    """The best attacking general a naval move may legally carry (one at most)."""
    if side != 'USA':
        return None
    protected = _protected(state, side, origin)
    options = [g for g in _regulars(state, side, origin) if g not in protected]
    if not options:
        return None
    return min(options, key=lambda g: (-(state.generals[g]['offense'] or 0),
                                       -(state.generals[g]['defense'] or 0), g.casefold()))


def _naval_package(state, graph, side, origin, general):
    """Largest movable infantry (cap 3 Union, exactly 1 Confederate) after floors and guards."""
    cap = 3 if side == 'USA' else 1
    guard = soft_guard(state, graph, side, origin)
    for k in range(min(cap, state.spaces[origin].infantry[side]), 0, -1):
        if _floor_ok(state, side, origin, k, {general} if general else set(), guard=guard):
            return k
    return 0


def naval_specs(services, view):
    """Concrete naval proposals for the side to act (payment restrictions included)."""
    state, graph = services._state, services.graph
    side = view['current_side']
    enemy = _enemy(side)
    hand = list(view['own_hand'])
    ec_cards = [c for c in NAVAL_EC_CARDS if c in hand] if side == 'USA' else []
    has_oc = any(CARDS[c]['ops'] == 3 for c in hand) if side == 'USA' else bool(hand)
    if not has_oc and not ec_cards:
        return []
    resolver = naval_resolver(state, graph)
    threats = services._threats(view, side)
    objective = view.get('objectives', {}).get(side, {})
    objective = objective.get('target') if objective.get('plays_remaining', 0) > 0 else None
    ports = sorted(resolver.port_stations)
    specs = []
    for origin in ports:
        o = state.spaces[origin]
        if o.infantry[side] <= 0 or _sp(state, enemy, origin):
            continue
        if side == 'USA' and o.control != side:
            continue
        general = _naval_general(state, side, origin)
        field = _naval_package(state, graph, side, origin, general)
        field_no_general = _naval_package(state, graph, side, origin, None)
        if not field_no_general:
            continue
        for destination in ports:
            if destination == origin:
                continue
            route = resolver.assess_route(side, origin, destination, allow_run_guns=side == 'USA')
            if route.status != 'allowed':
                continue
            d = state.spaces[destination]
            hostile_fort = d.fort == enemy or (d.coastal_fort and d.control == enemy)
            opposed = bool(_sp(state, enemy, destination)) or hostile_fort
            own = state.control_of(destination) == side
            if side == 'CSA' and opposed:
                continue    # the engine has no Confederate amphibious battle profile
            if hostile_fort and _sp(state, side, destination):
                continue    # reinforcing a besieged enemy-PC fort needs its own ruling
            if not own and not opposed and _sp(state, side, destination):
                continue    # already occupied: it converts at the Political Control Phase
            if own and not opposed:
                if not (destination in threats or _own_army(state, side, destination)
                        or destination == objective):
                    continue
                packages = [(field_no_general, None)]
                purposes = ['SUPPORT']
            else:
                purposes = (['NAVAL'] if side == 'USA' else []) + (['ATTACK'] if opposed else ['MANEUVER'])
                if opposed:
                    packages = [(field, general)] if general and field else [(field_no_general, None)]
                elif _enemy_within(state, graph, side, destination, 5):
                    packages = [(field_no_general, None)]
                else:
                    packages = [(1, None)]       # light package for an unopposed, unthreatened landing
            for infantry, carried in packages:
                payload = {'origin': origin, 'destination': destination, 'infantry': infantry,
                           'general': carried, 'cavalry': None, 'path': None}
                for purpose in purposes:
                    if has_oc:
                        specs.append({'kind': 'naval', 'use': 'OC', 'minimum_ops': 3 if side == 'USA' else 1,
                                      'purpose': purpose, 'target': destination, 'payload': payload})
                    if ec_cards:
                        specs.append({'kind': 'naval', 'use': 'EC', 'cards': ec_cards,
                                      'purpose': purpose, 'target': destination, 'payload': payload})
    return specs


# --------------------------------------------------------------- relief ----

def _army_attack_pairs(services, state, side, army, commander, target):
    """Capture-and-survive pairs for the whole Army attacking ``target`` under ``commander``."""
    from .battle import prepare_land_battle
    space = state.armies[army]['space']
    s = state.spaces[space]
    raw = {'side': side, 'kind': 'ARMY', 'space': space, 'infantry': min(15, s.infantry[side]),
           'generals': tuple(g for g in s.generals if state.generals[g]['side'] == side),
           'cavalry': tuple(c for c in s.cavalry if state.cavalry[c]['side'] == side),
           'army': army, 'commander': commander, 'elite': 0}
    clone = state.clone()
    clone.armies[army]['commander'] = commander
    try:
        ctx = services.battle_context(clone)
        defender = services.defender_commander(clone, _enemy(side), target)
        if defender is not None:
            ctx['defender_commander'] = defender
        return prepare_land_battle(clone, raw, space, target, ctx).forecast()['capture_pairs']
    except Exception:       # an attack the engine cannot forecast gives no named gain
        return None


def relief_specs(services, view, dispatch):
    """Relieve an Army commander only for a named command or battle gain.

    COMMAND (Design Specification 5): relief must let the Army do something
    its present command cannot. Either no held card can activate the Army
    under its commander while another held card can under the replacement, or
    an attack on an adjacent enemy force fails the Dispatch gate under the
    commander and passes under the replacement. Political rank is obeyed, so
    no general is promoted over a senior (5.64).
    """
    state, graph = services._state, services.graph
    side = view['current_side']
    enemy = _enemy(side)
    hand = list(view['own_hand'])
    if len(hand) < 2:
        return []      # the new commander needs a later play to matter
    gate = dispatch['normal_attack_wins_required']
    specs = []
    for army, record in sorted(state.armies.items()):
        if record['side'] != side or not record.get('space') or record.get('commander') is None:
            continue
        space = record['space']
        old = record['commander']
        targets = [n for n, _e in graph.structural_neighbors(space, mode='land', turn=state.turn)
                   if n in state.spaces and _sp(state, enemy, n)]
        old_pairs = {}
        for new in _regulars(state, side, space):
            if new == old:
                continue
            g_old, g_new = state.generals[old], state.generals[new]
            if any(g not in {old, new} and (state.generals[g]['political'] or 0) > (g_new['political'] or 0)
                   for g in _regulars(state, side, space)):
                continue
            cost = g_old['political'] or 0
            if state.sw[side]['value'] - cost <= 5:
                continue
            whole = max(CARDS[c]['ops'] for c in hand)
            command_gain = whole < g_old['strategy']
            battle_gain = False
            if not command_gain and (g_new['offense'] or 0) > (g_old['offense'] or 0):
                for target in targets:
                    if target not in old_pairs:
                        old_pairs[target] = _army_attack_pairs(services, state, side, army, old, target)
                    before = old_pairs[target]
                    if before is None or before >= gate:
                        continue
                    after = _army_attack_pairs(services, state, side, army, new, target)
                    if after is not None and after >= gate:
                        battle_gain = True
                        break
            if not (command_gain or battle_gain):
                continue
            cards = [pay for pay in hand
                     if max((CARDS[c]['ops'] for c in hand if c != pay), default=0) >= g_new['strategy']]
            if cards:
                specs.append({'kind': 'relief', 'use': 'OC', 'cards': cards, 'purpose': 'COMMAND',
                              'target': space,
                              'payload': {'army': army, 'commander': new, 'disposition': 'demote'}})
                transfer = _transfer_target(state, side, army, old, cost)
                if transfer is not None:
                    specs.append({'kind': 'relief', 'use': 'OC', 'cards': cards, 'purpose': 'COMMAND',
                                  'target': space,
                                  'payload': {'army': army, 'commander': new, 'disposition': 'transfer',
                                              'transfer_chain': (transfer,), 'final_disposition': 'demote'}})
    return specs


def _transfer_target(state, side, army, relieved, cost):
    """5.62: a second Army the relieved commander would command better.

    Bot doctrine: only an Army of 8+ infantry whose commander needs a
    strictly higher card to activate (strategy) and attacks no better
    (offense), when both reliefs together still leave the side above 5 SW.
    The engine checks supply and the LOC between the two Armies.
    """
    g = state.generals[relieved]
    best = None
    for name, record in sorted(state.armies.items()):
        if name == army or record['side'] != side or record.get('commander') is None or record.get('transit_with'):
            continue
        other = state.generals[record['commander']]
        if state.spaces[record['space']].infantry[side] < 8:
            continue
        if not (g['strategy'] < other['strategy'] and (g['offense'] or 0) >= (other['offense'] or 0)):
            continue
        if state.sw[side]['value'] - cost - (other['political'] or 0) <= 5:
            continue
        key = (other['strategy'] - g['strategy'], -(other['political'] or 0), name)
        if best is None or key > best[0]:
            best = (key, name)
    return best[1] if best else None


# -------------------------------------------------------- reorganization ----

def _general_route(state, graph, side, origin, destination):
    """A 5.65/5.66 route: friendly-controlled rail, else road of at most 10 spaces."""
    enemy = _enemy(side)
    records = {}

    def open_space(name, rail):
        s = state.spaces[name]
        if _sp(state, enemy, name) or s.fort == enemy or (s.coastal_fort and s.control == enemy):
            return False
        control = state.control_of(name)
        return control == side if rail else control != enemy

    for mode, limit in (('rail', None), ('road', 10)):
        if mode == 'rail' and state.control_of(origin) != side:
            continue
        queue = deque([(origin, (origin,), ())])
        seen = {origin}
        while queue:
            here, path, ids = queue.popleft()
            if here == destination:
                return {'route': path, 'edge_ids': ids, 'mode': mode}
            if limit is not None and len(path) - 1 >= limit:
                continue
            for other, edge in graph.structural_neighbors(here, mode=mode, turn=state.turn,
                                                          ordinary_strategy_round=True):
                if other in seen or other not in state.spaces:
                    continue
                if edge.get('restrictions') or edge.get('ordinary_strategy_movement') is False:
                    continue
                if mode not in edge['modes'] or not graph.available(edge, mode, state.turn):
                    continue
                if any(edge.get('blue_bar_at_endpoints', {}).values()):
                    allowed = naval_resolver(state, graph).crossing_allowed(side, here, other, edge)
                    if allowed is not True:
                        continue
                if not open_space(other, mode == 'rail'):
                    continue
                seen.add(other)
                queue.append((other, path + (other,), ids + (edge['source_record_id'],)))
    return None


def reorganization_specs(services, view):
    """Send spare generals where a command is missing (Design Specification 5 COMMAND)."""
    state, graph = services._state, services.graph
    side = view['current_side']
    threats = services._threats(view, side)
    objective = view.get('objectives', {}).get(side, {})
    objective = objective.get('target') if objective.get('plays_remaining', 0) > 0 else None
    needs = []
    for name, s in state.spaces.items():
        if _sp(state, _enemy(side), name):
            continue
        army = _own_army(state, side, name)
        if army and state.armies[army].get('commander') is None:
            needs.append((0, name))
        elif not army and s.infantry[side] >= 4 and not _regulars(state, side, name):
            needs.append((1, name))
    if not needs:
        return []
    needs.sort(key=lambda row: (row[1] not in threats, row[1] != objective, row[0],
                                -state.spaces[row[1]].infantry[side], row[1].casefold()))
    # Donors: regular generals whose departure leaves a legal stack and who are
    # not needed where they stand (an extra general beside another leader).
    donors = []
    for name in state.spaces:
        here = _regulars(state, side, name)
        if not here:
            continue
        protected = _protected(state, side, name)
        for g in here:
            if g in protected:
                continue
            if not _own_army(state, side, name) and len(here) == 1 and state.spaces[name].infantry[side] >= 4:
                continue      # the only leader of a large stack stays
            if not _floor_ok(state, side, name, 0, {g}):
                continue
            donors.append((name, g))
    transfers, used = [], set()
    for _rank, need in needs[:3]:
        best = None
        for origin, g in donors:
            if g in used or origin == need:
                continue
            route = _general_route(state, graph, side, origin, need)
            if route is None:
                continue
            info = state.generals[g]
            key = (-(info['offense'] or 0), info['strategy'], g.casefold())
            if best is None or key < best[0]:
                best = (key, g, route)
        if best is None:
            continue
        _key, g, route = best
        used.add(g)
        transfers.append((need, {'general': g, 'route': list(route['route']),
                                 'edge_ids': list(route['edge_ids']), 'mode': route['mode']}))
    specs = []
    if transfers:
        specs.append({'kind': 'reorganization', 'use': 'OC', 'minimum_ops': 1, 'purpose': 'COMMAND',
                      'target': transfers[0][0], 'payload': {'transfers': [transfers[0][1]]}})
        if len(transfers) > 1:
            specs.append({'kind': 'reorganization', 'use': 'OC', 'minimum_ops': 1, 'purpose': 'COMMAND',
                          'target': transfers[0][0], 'payload': {'transfers': [t for _n, t in transfers]}})
    return specs


# ---------------------------------------------------- strategic movement ----

def strategic_transfers(work, graph, side, loc, naval, *, dispatch=None):
    """Force Procedure I steps 1, 3-5: ranked needs, lowest-priority donors, real capacity."""
    from .reinforcements import StrategicTransfer, strategic_route
    enemy = _enemy(side)
    capacity = 15 if side == 'USA' else 7
    theatres = (dispatch or {}).get('theatres', ['EAST', 'CENTER', 'WEST'])

    def theatre(name):
        from .planner import EAST, CENTER
        state_name = work.spaces[name].state
        return 'EAST' if state_name in EAST else 'CENTER' if state_name in CENTER else 'WEST'

    def supplied(name):
        result = loc(work, side, name)
        return getattr(result, 'status', result) == 'supplied'

    # 1. Needs: a threatened capital, threatened Armies, then other Armies (goal 15 SP).
    needs = []
    capital = work.capitals.get(side)
    if capital and not _sp(work, enemy, capital):
        danger = _adjacent_enemy_sp(work, graph, side, capital)
        fort = 2 if (work.spaces[capital].fort == side or work.spaces[capital].coastal_fort) else 0
        deficit = danger - fort + 1 - _sp(work, side, capital)
        if danger and deficit > 0:
            needs.append([0, capital, deficit])
    for army, record in sorted(work.armies.items()):
        if record['side'] != side or not record.get('space'):
            continue
        here = record['space']
        if _sp(work, enemy, here):
            continue
        own = _sp(work, side, here)
        cavalry = own - work.spaces[here].infantry[side]
        room = 15 - own
        if room <= 0:
            continue
        danger = _adjacent_enemy_sp(work, graph, side, here)
        if danger and danger * 2 >= own * 3:
            needs.append([1, here, min(room, (2 * danger) // 3 + 1 - own)])
        else:
            needs.append([2, here, min(room, 15 - cavalry - work.spaces[here].infantry[side])])
    needs = [n for n in needs if n[2] > 0]
    needs.sort(key=lambda n: (n[0], theatres.index(theatre(n[1])), n[1].casefold()))
    if not needs:
        return []
    need_rank = {n[1]: n[0] for n in needs}
    sim = work.clone()
    movable = {n: s.infantry[side] for n, s in sim.spaces.items()}
    transfers = []
    supply_cache = {}

    def surplus(name):
        s = sim.spaces[name]
        if movable.get(name, 0) <= 0 or _sp(sim, enemy, name):
            return 0
        if name in need_rank and need_rank[name] <= 1:
            return 0        # never strip a threatened capital or Army
        guard = soft_guard(sim, graph, side, name)
        best = 0
        for k in range(min(movable[name], s.infantry[side]), 0, -1):
            if _floor_ok(sim, side, name, k, set(), guard=guard):
                best = k
                break
        return best

    for rank, destination, deficit in needs:
        while deficit > 0 and capacity > 0:
            donors = []
            for name in sim.spaces:
                if name == destination:
                    continue
                spare = surplus(name)
                if not spare:
                    continue
                donor_rank = need_rank.get(name, 3)
                if donor_rank <= rank:
                    continue        # a donor must be a lower-priority location
                donors.append((-donor_rank, -spare, theatres.index(theatre(name)), name.casefold(), name, spare))
            donors.sort()
            chosen = None
            for *_key, name, spare in donors:
                if name not in supply_cache:
                    supply_cache[name] = supplied(name)
                if not supply_cache[name]:
                    continue
                amount = min(deficit, spare, capacity)
                for mode in ('ordinary', 'army_loc'):
                    if mode == 'army_loc' and not _own_army(sim, side, destination):
                        continue
                    proof = strategic_route(sim, graph, side, StrategicTransfer(name, destination, amount, mode),
                                            loc, naval)
                    if proof.status == 'allowed':
                        chosen = (name, amount, mode)
                        break
                if chosen:
                    break
            if chosen is None:
                break
            name, amount, mode = chosen
            sim.spaces[name].infantry[side] -= amount
            sim.spaces[destination].infantry[side] += amount
            movable[name] -= amount
            deficit -= amount
            capacity -= amount
            transfers.append(StrategicTransfer(name, destination, amount, mode))
    return transfers
