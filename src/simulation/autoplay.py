"""Autonomous bot-versus-bot games for A House Divided.

This module turns the existing proposal constructor (planner.py), the live
rules services and the phase handlers into a complete unattended game loop.

Two modes:

* ``strict`` keeps the project's fail-closed contract. A normal round halts
  whenever an option the engine cannot assess could outrank the chosen play.
* ``approximate`` treats every option the engine cannot assess or execute as
  unavailable, chooses the best remaining legal play by the same Dispatch
  ranking, and records a deviation whenever an excluded option could have
  outranked the chosen play. Approximate games are labelled as such and are
  never mixed into strict results.

What this module adds (see docs/AUTOPLAY.md):

* movement assessment: route/source legality by the real prepare_* functions,
  intermediate-stop rules, battle prospects from the real prepare_land_battle
  forecast (no future dice), and a usefulness test;
* fort and Army-creation assessment by executing on a private clone (both are
  deterministic and roll no dice);
* a heuristic public priority scan (capital and Army threats, expiring
  political gains) that sets the paper bot's urgency levels;
* automatic capital-replacement choices, and a game loop with objective
  bookkeeping, execution fallback and a per-game deviation log.

It does not claim paper-policy parity. Every simplification is listed in
docs/AUTOPLAY.md and counted in each game record.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import asdict, replace
from hashlib import sha256
import json
import os
import time

from .controller import DISPATCHES, initialize_dispatches, policy_view, prepare_normal_dispatch
from .graph import MapGraph
from .planner import Assessment, plan_normal, _tier, _sp as view_sp, _control as view_control, \
    union_state_pressure, cancellation_states, ORIGINAL_UNION as UNION_STATES
from .autoplay_functions import NAVAL_EC_CARDS
from .services import RulesServices
from .state import RulesBlocked, SIDES, WorldState, new_1861_state
from .victory import ScoringAmbiguity
from .turns import TurnDriver, CAMPAIGNS, CARDS

MODES = ('strict', 'approximate')
AUTOPLAY_VERSION = '0.15.3'
import os as _os
_DEBUG = bool(_os.environ.get('AUTOPLAY_DEBUG'))
UNION_REPLACEMENT_ORDER = ('Harrisburg', 'Trenton', 'Dover, DE', 'Annapolis', 'Columbus, OH',
                           'Indianapolis', 'Springfield, IL', 'Philadelphia')


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


_PROPOSAL_FIELDS = ('kind', 'side', 'card_number', 'use', 'purpose', 'target', 'payload', 'id',
                    'target_tier', 'plays_to_benefit', 'known_sw_benefit', 'exposed_infantry', 'package')


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()


class Deviations:
    """Per-game record of every place the approximate bot left the paper bot."""

    def __init__(self):
        self.rows = []

    def add(self, kind, **details):
        self.rows.append({'kind': kind, **details})

    def summary(self):
        return dict(Counter(r['kind'] for r in self.rows))


class AutoServices(RulesServices):
    """Rules services with the assessments the unattended planner needs."""

    def __init__(self, state, graph, *, mode='approximate', deviations=None, **kwargs):
        if mode not in MODES:
            raise ValueError('mode must be strict or approximate')
        super().__init__(state, graph, local_connectivity_complete=True, **kwargs)
        self.mode = mode
        self.deviations = deviations if deviations is not None else Deviations()
        self.unresolved = []          # (proposal, reason) assessed unknown this decision
        self._scan_cache = {}
        self._forecast_cache = {}

    def naval(self, work):
        from .autoplay_functions import naval_resolver
        return naval_resolver(work, self.graph)

    # ------------------------------------------------- function proposals
    def function_proposals(self, view, dispatch):
        """Concrete relief, reorganization and naval choices for the planner."""
        if self.__dict__.get('skip_functions'):
            return []
        from .autoplay_functions import naval_specs, relief_specs, reorganization_specs
        return naval_specs(self, view) + relief_specs(self, view, dispatch) + reorganization_specs(self, view)

    # --------------------------------------------------------------- supply
    _GLOBAL_LOC_QUESTIONS = ('Source graph has missing node records', 'Unreviewed source node',
                             'Unknown source properties at', 'Unreviewed source edge records')

    def _negative_loc(self, result, side, space):
        from .supply import SupplyResult
        if self.mode != 'approximate' or getattr(result, 'status', None) != 'unknown':
            return result
        questions = [q for q in result.evidence.get('unresolved', [])
                     if not q.startswith(self._GLOBAL_LOC_QUESTIONS)]
        if questions:
            seen = self.deviations.__dict__.setdefault('_loc_seen', set())
            key = (self._state.turn, side, tuple(questions))
            if key not in seen:
                seen.add(key)
                self.deviations.add('loc_uncertain_link_assumed_blocked', turn=self._state.turn,
                                    side=side, space=space, questions=questions[:4])
        return SupplyResult('out_of_supply', (), None,
                            'approximate: no positive LOC through the transcribed map',
                            {'approximate': True, 'unresolved': questions})

    def supply(self, work, side, space, *, excluded_space=None):
        return self._negative_loc(super().supply(work, side, space, excluded_space=excluded_space), side, space)

    def valley_loc(self, work, side, space):
        return self._negative_loc(super().valley_loc(work, side, space), side, space)

    # ----------------------------------------------------------------- scan
    def global_context(self, view, dispatch):
        context = super().global_context(view, dispatch)
        context['public_priority_scan_complete'] = True
        context['priority_scan_mode'] = 'autoplay_heuristic'
        return context

    def _threats(self, view, side):
        """Public one-activation threats to the capital and to own Armies."""
        # Planner views are read-only during a decision (it checks), so the
        # spaces object itself identifies the position; keep it alive.
        key = (id(view['spaces']), side)
        hit = self._scan_cache.get(key)
        if hit is not None and hit[0] is view['spaces']:
            return hit[1]
        enemy = _enemy(side)
        turn = view['turn']

        def adjacent_enemy_sp(name):
            total = 0
            for other, _edge in self.graph.structural_neighbors(name, mode='land', turn=turn):
                total += view_sp(view, enemy, other)
            return total

        threatened = {}
        capital = view['capitals'].get(side)
        if capital:
            own = view_sp(view, side, capital)
            fort = view['spaces'][capital]['fort'] == side or view['spaces'][capital]['coastal_fort']
            danger = adjacent_enemy_sp(capital)
            if danger and danger >= own + (2 if fort else 0):
                threatened[capital] = 'capital'
        for name, army in view['armies'].items():
            if army['side'] != side or not army.get('space'):
                continue
            here = army['space']
            own = view_sp(view, side, here)
            danger = adjacent_enemy_sp(here)
            if danger and danger * 2 >= own * 3:
                threatened.setdefault(here, 'army')
        self._scan_cache[key] = (view['spaces'], threatened)
        return threatened

    # ------------------------------------------------------------ assessing
    def _validate_view(self, view, side):
        key = (id(view), side)
        cache = self.__dict__.setdefault('_validated_views', {})
        if cache.get(key) is view:
            return
        super()._validate_view(view, side)
        cache[key] = view

    @staticmethod
    def _min_ops(proposal, view):
        p = proposal.payload
        if proposal.kind == 'move':
            if p['kind'] == 'DIVISION':
                return p['infantry']
            if p.get('leaderless') or p.get('commander') is None:
                return 1   # an event Corps move with no general (#19, #66, #104)
            return view['generals'][p['commander']]['strategy']
        if proposal.kind == 'fort':
            return 1 if proposal.side == 'USA' else 3
        if proposal.kind == 'army':
            return 2
        if proposal.kind == 'naval':
            return 3 if proposal.side == 'USA' and proposal.use == 'OC' else 1
        if proposal.kind in {'relief', 'reorganization'}:
            return 1
        return None

    def assess(self, view, dispatch, proposal):
        # Card-independent actions are assessed once per decision; only the
        # payment differs between the copies the constructor emits per card.
        minimum = self._min_ops(proposal, view) if proposal.kind in {'move', 'fort', 'army', 'naval',
                                                                      'relief', 'reorganization'} else None
        if minimum is not None:
            if proposal.card_number not in view['own_hand']:
                return Assessment(False, 'Real held payment required')
            if proposal.use == 'OC' and CARDS[proposal.card_number]['ops'] < minimum:
                return Assessment(False, 'Insufficient OPS for this action')
            if proposal.side == 'USA' and proposal.card_number == 14 and proposal.use == 'OC':
                return self._red_river_cost(view, proposal, self._assess_uncached(view, dispatch, proposal))
            if proposal.card_number in {81, 82}:
                return self._assess_uncached(view, dispatch, proposal)
            ignore = {'id', 'card_number'} if proposal.use == 'OC' else {'id'}
            # Field-by-field (no dataclasses.asdict deep copy); payloads are JSON data.
            key = (proposal.kind, _hash({f: getattr(proposal, f) for f in _PROPOSAL_FIELDS if f not in ignore}))
            cache = self.__dict__.setdefault('_assess_cache', {})
            if key not in cache:
                cache[key] = self._assess_uncached(view, dispatch, proposal)
            result = cache[key]
            if result.legal is None:
                self.unresolved.append((proposal, result.reason))
            return result
        if proposal.kind == 'politics' and proposal.card_number not in {14, 81, 82} \
                and proposal.card_number in view['own_hand']:
            # The same ordered placements with the same OPS value are one
            # action; only the paying card differs.
            key = ('politics', CARDS[proposal.card_number]['ops'], tuple(proposal.payload['targets']))
            cache = self.__dict__.setdefault('_assess_cache', {})
            if key not in cache:
                cache[key] = self._assess_uncached(view, dispatch, proposal)
            return cache[key]
        return self._assess_uncached(view, dispatch, proposal)

    def _assess_uncached(self, view, dispatch, proposal):
        kind = proposal.kind
        try:
            if kind == 'move':
                result = self._assess_move(view, dispatch, proposal)
            elif kind in {'fort', 'army', 'relief', 'reorganization'}:
                result = self._assess_by_clone(view, proposal)
            elif kind == 'naval':
                result = self._assess_naval(view, dispatch, proposal)
            elif kind == 'politics':
                result = self._assess_politics(view, proposal)
            elif kind == 'event' and proposal.card_number in CAMPAIGNS:
                result = self._assess_campaign(view, dispatch, proposal)
            elif kind == 'event' and proposal.side == 'USA' and proposal.card_number in NAVAL_EC_CARDS:
                result = Assessment(False, 'Naval event played through the concrete naval proposals')
            elif proposal.payload.get('selection_unresolved'):
                result = Assessment(None, f'No automatic {kind} selector', execution_supported=False)
            else:
                result = super().assess(view, dispatch, proposal)
        except RulesBlocked as exc:
            result = Assessment(None, str(exc), execution_supported=False, details=exc.to_dict())
        if result.legal is True:
            result = self._apply_urgency(view, dispatch, proposal, result)
        # Unknown stays unknown: plan_normal ranks it optimistically, so a
        # strict game halts and an approximate game records a deviation
        # whenever such an option could outrank the chosen play.
        return result

    @staticmethod
    def defender_commander(work, side, space):
        """Owning side's tie choice for a defending Corps (highest political, Dispatch name order)."""
        regulars = [g for g in work.spaces[space].generals
                    if work.generals[g]['side'] == side and not work.generals[g]['cavalry']]
        if not regulars or (work.spaces[space].army and work.armies[work.spaces[space].army]['side'] == side):
            return None
        best = max(work.generals[g]['political'] or 0 for g in regulars)
        tied = sorted(g for g in regulars if (work.generals[g]['political'] or 0) == best)
        current = work.dispatch_state.get(side, {}).get('deck', {}).get('current')
        descending = DISPATCHES.get(current, {}).get('tie_direction') == 'descending'
        tied.sort(key=lambda g: g.casefold(), reverse=descending)
        return tied[0]

    def battle(self, work, formation, origin, destination, context=None):
        context = dict(context or {})
        if 'defender' not in context and 'defender_commander' not in context:
            commander = self.defender_commander(work, _enemy(formation['side']), destination)
            if commander is not None:
                context['defender_commander'] = commander
        return super().battle(work, formation, origin, destination, context)

    def _open_ports(self):
        """Blockade-Runner ports open now (10.52), by zone; cached per position."""
        st = self._state   # cheap position key: any executed play adds a log entry
        key = (st.turn, st.phase, st.strategy_round, st.current_side, len(st.logs), len(st.deck.resolving))
        cached = self.__dict__.get('_open_ports_cache')
        if cached and cached[0] == key:
            return cached[1]
        from .reinforcements import BLOCKADE_ZONES, blockade_port_open
        result = {}
        for zone, ports in BLOCKADE_ZONES.items():
            result[zone] = tuple(p for p in ports
                                 if blockade_port_open(self._state, self.graph, p, self.naval(self._state)) is True)
        self.__dict__['_open_ports_cache'] = (key, result)
        return result

    def _csa_stake(self, view, name):
        stake = _csa_stake(view, self.graph, name)
        if CSA_PORTS and view.get('scenario') == 'campaign':
            # Port guard (0.14 candidate): an open Blockade-Runner port of a zone
            # with at most two open ports keeps the zone open: 2 SW a remaining
            # turn for the last one, 1 for one of the last two (10.5).
            from .reinforcements import BLOCKADE_ZONES
            for zone, ports in BLOCKADE_ZONES.items():
                open_ports = self._open_ports()[zone]
                if name in open_ports and len(open_ports) <= 2:
                    stake += (2 if len(open_ports) == 1 else 1) * max(1, 13 - view['turn'])
        return stake

    def _csa_need(self, view, name):
        return _csa_need(view, self.graph, name)

    def _csa_fort_value(self, view, proposal):
        """Fort garrison (0.15 candidate): one infantry SP into the empty,
        Confederate-held coastal guard fort of an open Blockade-Runner port.

        An empty fort falls to any Union landing (6.81) and closes its port for
        good (10.52); a garrison makes that a battle against the fort. Worth the
        port's share of its zone's blockade: 2 SW a remaining turn for a zone's
        last open port, 1 otherwise. 6.83 allows a single SP.
        """
        from .reinforcements import BLOCKADE_ZONES
        from .supply import COASTAL_GUARDS
        from .planner import _control
        p = proposal.payload
        target = proposal.target
        route = tuple(p.get('route', ()))
        ends = (route[-1:] == (target,)) if route else (p.get('destination') == target)
        if not ends or p.get('infantry', 0) != 1 or p.get('cavalry') or view_sp(view, 'CSA', target) or \
                view_sp(view, 'USA', target) or _control(view['spaces'][target]) != 'CSA':
            return 0
        for port, fort in COASTAL_GUARDS.items():
            if fort != target:
                continue
            for zone, ports in BLOCKADE_ZONES.items():
                open_ports = self._open_ports()[zone]
                if port in open_ports:
                    return (2 if len(open_ports) == 1 else 1) * max(1, 13 - view['turn'])
        return 0

    def _csa_guard_value(self, view, proposal, fields):
        """Confederate SW a play protects or wins back (0.14), else 0.

        A move or naval move whose infantry ends on an exposed undestroyed
        resource or the capital (fewer Confederate SP than _csa_need) guards its
        stake; an attack on a Union force standing on one wins it back before
        the Political Phase converts it. An attack on, or a move into, a
        Union-held Blockade-Runner port of a fully closed zone whose coastal guard
        fort is still Confederate reopens the zone: 2 SW a remaining turn.
        """
        from .reinforcements import BLOCKADE_ZONES
        from .supply import COASTAL_GUARDS
        from .planner import _control
        if proposal.kind not in {'move', 'naval'}:
            return 0
        p = proposal.payload
        target = proposal.target
        if p.get('infantry', 0) <= 0 or target not in view['spaces']:
            return 0
        if CSA_FORTS:
            fort = self._csa_fort_value(view, proposal)
            if fort:
                return fort
        route = tuple(p.get('route', ()))
        ends = (route[-1:] == (target,)) if route else (p.get('destination') == target)
        union_here = view_sp(view, 'USA', target)
        attack = bool(union_here) and (fields.get('requires_battle') or proposal.purpose == 'ATTACK')
        value = 0
        stake = self._csa_stake(view, target)
        if stake:
            if attack:
                value = stake
            elif not union_here and ends and view_sp(view, 'CSA', target) < self._csa_need(view, target):
                value = stake
        for zone, ports in BLOCKADE_ZONES.items():
            if target in ports and not self._open_ports()[zone]:
                guard = COASTAL_GUARDS.get(target)
                if guard and _control(view['spaces'][guard]) != 'CSA':
                    break
                if attack or (ends and not union_here and _control(view['spaces'][target]) == 'USA'):
                    value = max(value, 2 * max(1, 13 - view['turn']))
                break
        return value

    def _anaconda_closes(self, view, proposal):
        """SW worth of the Anaconda focus-zone port a Union play closes, else 0.

        The focus zone is the zone with the fewest open ports (ties: the
        printed zone order). A move or naval landing that ends there with
        infantry, or a political placement there, on an open port of that
        zone or on its coastal guard fort closes the port. Worth 2 SW per
        remaining turn if it closes the zone, 1 per remaining turn otherwise.
        """
        from .supply import COASTAL_GUARDS
        if proposal.side != 'USA' or view.get('scenario') != 'campaign':
            return 0
        open_ports = self._open_ports()
        live = [(len(ports), zone) for zone, ports in open_ports.items() if ports]
        if not live:
            return 0
        order = list(open_ports)
        _n, zone = min(live, key=lambda x: (x[0], order.index(x[1])))
        ports = open_ports[zone]
        guards = {COASTAL_GUARDS.get(p): p for p in ports if COASTAL_GUARDS.get(p)}
        p = proposal.payload
        if proposal.kind == 'politics':
            targets = set(p.get('targets', ()))
        elif proposal.kind in {'move', 'naval'} and p.get('infantry', 0) > 0:
            if proposal.kind == 'move' and tuple(p.get('route', ()))[-1:] != (proposal.target,):
                return 0
            targets = {proposal.target}
        else:
            return 0
        closed = {t for t in targets if t in ports} | {guards[t] for t in targets if t in guards}
        if not closed:
            return 0
        remaining = max(1, 13 - view['turn'])
        return remaining * (2 if set(ports) <= closed else 1)

    def _endpoint_supplied(self, side, target, converted=()):
        """F.4: would the moving force have a LOC once it holds the target?

        The enemy force is removed and one own infantry placed there (a
        Union-occupied coastal fort is itself a sea source under 8.2). Spaces
        the move itself converts on the way (the conversion march) count as
        converted, so a march that builds its own LOC is not refused.
        """
        cache = self.__dict__.setdefault('_endpoint_cache', {})
        converted = tuple(sorted(set(converted) - {target}))
        key = (side, target, converted)
        if key not in cache:
            clone = self.__dict__.get('_screen_clone')
            if clone is None:
                clone = self._screen_clone = self._state.clone()
            space = clone.spaces[target]
            enemy = _enemy(side)
            saved = (space.infantry[enemy], space.infantry[side], list(space.cavalry))
            saved_pc = {n: clone.spaces[n].pc for n in converted}
            space.infantry[enemy] = 0
            space.infantry[side] += 1
            space.cavalry[:] = [c for c in space.cavalry if clone.cavalry[c]['side'] != enemy]
            for n in converted:
                t = clone.spaces[n]
                t.pc = None if t.home_side == side else side
            try:
                result = self.supply(clone, side, target)
                cache[key] = getattr(result, 'status', None) == 'supplied'
            finally:
                space.infantry[enemy], space.infantry[side] = saved[0], saved[1]
                space.cavalry[:] = saved[2]
                for n, pc in saved_pc.items():
                    clone.spaces[n].pc = pc
        return cache[key]

    def _red_river_cost(self, view, proposal, result):
        """Paying with #14 costs the Union 5 SW unless a Union SP ends on or next to Grand Ecore."""
        from .turns import red_river_area
        if result.legal is not True:
            return result
        area = red_river_area()
        present = any(view_sp(view, 'USA', n) for n in area if n in view['spaces'])
        p = proposal.payload
        ends = p.get('route', (p.get('destination'),))[-1] if (p.get('route') or p.get('destination')) else None
        if present or (ends in area and p.get('infantry', 0) + len(p.get('cavalry', ()) or ()) > 0):
            return result
        fields = dict(result.candidate_fields)
        fields['known_sw_benefit'] = fields.get('known_sw_benefit', 0) - 5
        return Assessment(result.legal, result.reason, fields, result.execution_supported, result.details)

    def _apply_urgency(self, view, dispatch, proposal, result):
        side = proposal.side
        threats = self._threats(view, side)
        fields = dict(result.candidate_fields)
        target = proposal.target
        if proposal.kind in {'move', 'naval'} and target in threats and proposal.payload.get('infantry', 0) > 0 \
                and view_sp(view, _enemy(side), target) == 0:
            fields['urgency'] = 2 if threats[target] == 'capital' else 3
            fields['meaningful'] = True
        elif side == 'USA' and proposal.kind in {'move', 'naval'} and proposal.payload.get('infantry', 0) > 0 \
                and _clearing_urgent(view, target):
            # Design Specification 3, item 4: supplied Union infantry in the space
            # removes the Confederate PC at Step 1, before 12.1.2 or the 17.3
            # count can use it.
            fields['urgency'] = 3
            fields['meaningful'] = True
        if CSA_PRESSURE and side == 'CSA' and view.get('scenario') == 'campaign' and fields.get('urgency', 5) > 3:
            pressure = _csa_pressure_value(view, proposal)
            if pressure:
                # Union-state pressure (0.15 candidate): a third Confederate PC
                # in an original Union state moves 5 SW from the Union to the
                # Confederacy at every Political Phase it stands (12.1.2).
                fields.update(urgency=3, meaningful=True,
                              known_sw_benefit=max(fields.get('known_sw_benefit', 0), pressure), tier=-pressure)
        if CSA_GUARD and side == 'CSA' and _sw_war(view, 'CSA') and fields.get('urgency', 5) > 3:
            guard = self._csa_guard_value(view, proposal, fields)
            if guard:
                # Confederate SW defence (0.14): a play that keeps an
                # undestroyed resource or the capital out of Union hands, or
                # reopens a closed blockade zone, saves that SW for good; it
                # ranks with the Border State race, the larger stake first.
                fields.update(urgency=3, meaningful=True,
                              known_sw_benefit=max(fields.get('known_sw_benefit', 0), guard), tier=-guard)
        if side == 'CSA' and view.get('scenario') == 'campaign' and proposal.kind == 'event' \
                and proposal.card_number == 128 and view.get('blockade', 0) > 0 and fields.get('urgency', 5) > 3:
            # 0.15.2: Union Naval Supply Shortage (#128) cuts the blockade for
            # good. Each Reinforcement Phase still to come, every zone with a
            # Confederate port then fails one die in six less often (10.5: a
            # failure costs 2 SW and the arrival), so the expected saving is
            # phases x zones x 2/6 SW. It ranks with the SW-defence plays.
            from .reinforcements import BLOCKADE_ZONES
            phases = sum(1 for t in range(view['turn'] + 1, 14) if t != 3)
            zones = sum(1 for ports in BLOCKADE_ZONES.values()
                        if any(n in view['spaces'] and view_control(view['spaces'][n]) == 'CSA' for n in ports))
            value = round(phases * zones * 2 / 6)
            if value:
                fields.update(urgency=3, meaningful=True,
                              known_sw_benefit=max(fields.get('known_sw_benefit', 0), value), tier=-value)
        if proposal.kind == 'relief' and proposal.payload.get('disposition') == 'transfer':
            # The 5.62 transfer is offered only when the second Army gains a
            # better commander; prefer it to the plain demotion of the same relief.
            fields['known_sw_benefit'] = max(fields.get('known_sw_benefit', 0), 1)
        if ANACONDA and fields.get('urgency', 5) > 3:
            closes = self._anaconda_closes(view, proposal)
            if closes:
                # Anaconda (0.11): a play that closes an open Blockade-Runner
                # port in the focus zone (the zone with fewest open ports)
                # ranks with item 5: a closed zone costs the Confederacy 2 SW
                # and its blockade arrival every turn (10.5), and closed ports
                # count toward 12.1.1 and 17.22.
                fields.update(urgency=3, meaningful=True,
                              known_sw_benefit=max(fields.get('known_sw_benefit', 0), closes))
                if SW_FIRST:
                    fields['tier'] = -fields['known_sw_benefit']
        if EMANCIPATION_PUSH and fields.get('urgency', 5) > 3 and _emancipation_push(view, proposal, fields):
            # Emancipation push (0.11): with #81 held and not yet qualified, a
            # gated Union attack of 6+ total SP qualifies it if won (4.41):
            # Emancipation costs the Confederacy 10 SW and 5 more each Fall.
            fields.update(urgency=3)
        seized = _resource_seizure(view, self.graph, proposal) if fields.get('urgency', 5) > 3 else 0
        if seized and SW_FIRST and DRIVE_SW and proposal.target == view['capitals'].get('CSA'):
            seized += CAPITAL_FLIGHT_SW   # 11.22: taking the capital also puts its government to flight
        drive = proposal.payload.get('drive_value') if proposal.kind == 'move' else None
        if drive and not seized and SW_FIRST and DRIVE_SW and fields.get('urgency', 5) > 3:
            # Drives in the SW order (0.13): a drive on an undestroyed
            # resource or the capital (its value, and 15 more for the capital's
            # flight) ranks with the blockade and resource plays at that value
            # shared over the plays still needed to get there.
            value = drive // max(1, fields.get('plays_to_benefit') or proposal.plays_to_benefit)
            if value:
                fields.update(urgency=3, meaningful=True,
                              known_sw_benefit=max(fields.get('known_sw_benefit', 0), value), tier=-value)
        if seized:
            # Union resource war (0.10; Design Specification 3, item 5): taking
            # an undestroyed Confederate resource (or the capital) moves its
            # value in SW from the Confederacy to the Union at once and for
            # good, and counts toward 12.1.1 and 17.22, so it is not an
            # ordinary gain the opponent can undo. Like the Border State race
            # it ranks with item 5 however many cards remain (urgency 3). Any
            # battle still has to pass the Dispatch gate.
            fields.update(urgency=3, meaningful=True,
                          known_sw_benefit=max(fields.get('known_sw_benefit', 0), seized))
            if SW_FIRST:
                fields['tier'] = -fields['known_sw_benefit']
            csa = view['sw']['CSA']
            loss = seized + (3 if csa['direction'] == '+' else 0)   # 12.4: a turn of direction costs 3
            if csa['value'] - loss <= 0 and not fields.get('requires_battle') and proposal.purpose != 'ATTACK' \
                    and _beyond_interception(view, self.graph, proposal):
                # Design Specification 3, item 2 (win now): an unopposed seizure
                # whose SW loss alone takes the Confederacy to 0 ends the game at
                # once under 17.21, with no die or enemy decision before it.
                fields.update(urgency=1, future_victory_certain=True)
        if proposal.kind == 'politics':
            hand = len(view['own_hand'])
            if hand <= 2 and view['opponent_card_count'] <= 1 and proposal.target_tier <= 3:
                fields['urgency'] = 4
        race = _border_race_state(view, side, proposal)
        if race is not None and fields.get('urgency', 5) > 3:
            # Design Specification 3, item 5: the Union can still reach this Border
            # State's threshold before the coming Political Phase. Work on the
            # state closest to its threshold first, then the larger SW value.
            from .planner import BORDERS
            own = sum(1 for x in view['spaces'].values() if x['state'] == race and view_control(x) == side)
            fields.update(urgency=3, meaningful=True,
                          plays_to_benefit=max(1, -(-(BORDERS[race] - own) // 3)),
                          known_sw_benefit=5 if race == 'West Virginia' else 10)
            if CSA_GUARD and side == 'CSA' and _sw_war(view, 'CSA'):
                fields['tier'] = -fields['known_sw_benefit']   # the race in the Confederate SW order
            if (RACE_1861 or (RACE_1861_CSA and side == 'CSA')) and view.get('scenario') == '1861':
                # 1861 race (candidate): 13.2 scores control of the three states,
                # not SW. Play first where either side is closest to deciding a
                # state, and where the opponent is closer, deny it first.
                opp = sum(1 for x in view['spaces'].values() if x['state'] == race and view_control(x) == _enemy(side))
                d_own, d_opp = max(0, BORDERS[race] - own), max(0, BORDERS[race] - opp)
                if side == 'CSA' and RACE_1861_CSA_MODE == 'finish':
                    fields['tier'] = 10 * d_own + d_opp   # finish one state, then the next
                else:
                    fields['tier'] = 10 * min(d_own, d_opp) + d_opp
        if fields != result.candidate_fields:
            result = Assessment(result.legal, result.reason, fields, result.execution_supported, result.details)
        return result

    def _assess_politics(self, view, proposal):
        """Bind the ordered placements with the real preparation (11.3).

        The constructor already limits targets to supplied-infantry and neutral
        Border State spaces. Sequential LOC is rechecked by the real execution;
        a rejected execution falls back to the next-ranked play.
        """
        from .political_action import prepare_political_oc
        self._validate_view(view, proposal.side)
        state = self._state
        ops = CARDS[proposal.card_number]['ops']
        if len(proposal.payload['targets']) < ops:
            # Design Specification 5 (POLITICS): a card is used only when every
            # one of its OPS buys a placement; partial spending is never planned.
            return Assessment(False, 'POLITICS uses a card only at a value its placements fill')
        enemy_capital = view['capitals'].get(_enemy(proposal.side))
        if enemy_capital in proposal.payload['targets']:
            # The enemy government still sits in a space our infantry holds:
            # its 11.22 flight resolves at the Capital Relocation step, and the
            # bot does not place a PC there before it (bot convention).
            return Assessment(False, 'The enemy capital flight (11.22) resolves before a PC is placed there')
        if '_planning_hash' not in self.__dict__:
            self._planning_hash = state.canonical_hash()
        try:
            _fast_prepare(state, True, self._planning_hash)
            prepare_political_oc(state, proposal.side, proposal.card_number, proposal.payload['targets'])
        except (ValueError, KeyError, TypeError) as exc:
            return Assessment(False, str(exc))
        finally:
            _fast_prepare(state, False)
        return Assessment(True, 'Prepared ordered political placements', {'meaningful': True}, True)

    def _assess_by_clone(self, view, proposal):
        """Fort and Army creation are deterministic: run them on a private clone."""
        self._validate_view(view, proposal.side)
        if proposal.card_number not in view['own_hand']:
            return Assessment(False, 'Real held payment required')
        target = proposal.target
        tier = _tier(view, self.graph, proposal.side, target) if target in view['spaces'] else 6
        threats = self._threats(view, proposal.side)
        meaningful = proposal.kind in {'army', 'relief', 'reorganization'} or target in threats or tier <= 5 or \
            target == view['capitals'].get(proposal.side)
        if not meaningful:
            # Same verdict the Dispatch ranking would give (no useful effect),
            # without paying for a private execution.
            return Assessment(True, 'Legal check skipped: no useful effect', {'meaningful': False}, True)
        clone = self._state.clone()
        shadow = AutoServices(clone, self.graph, mode=self.mode, deviations=Deviations())
        try:
            shadow.execute(proposal)
        except RulesBlocked as exc:
            return Assessment(None, str(exc), execution_supported=False, details=exc.to_dict())
        except (ValueError, KeyError) as exc:
            return Assessment(False, str(exc))
        return Assessment(True, 'Deterministic action executed on a private clone',
                          {'meaningful': meaningful}, True)

    def _assess_move(self, view, dispatch, proposal):
        from .military import MilitaryStep, prepare_military_move, relocate_formation, _mark_transit
        from .division_live import prepare_division_move
        from .battle import prepare_land_battle
        from src.combat import UnsupportedEncounter
        self._validate_view(view, proposal.side)
        side = proposal.side
        enemy = _enemy(side)
        p = proposal.payload
        if proposal.card_number not in view['own_hand']:
            return Assessment(False, 'Real held payment required')
        state = self._state
        steps = tuple(s if isinstance(s, MilitaryStep) else MilitaryStep(**s) for s in p['steps'])
        route = tuple(p['route'])
        # Cheap screens first: movement allowance and intermediate stops.
        allowance = {'ARMY': 6, 'CORPS': 8, 'CAVALRY': 10, 'DIVISION': 5}[p['kind']] + 2
        if len(route) - 1 > allowance:
            return Assessment(False, 'Route exceeds the largest possible allowance')
        for name in route[1:-1]:
            s = view['spaces'][name]
            if view_sp(view, enemy, name) or s['fort'] == enemy or (s['coastal_fort'] and view_control(s) == enemy):
                return Assessment(False, 'Route enters an enemy force or fort before its target')
        last = view['spaces'][route[-1]]['army']
        if p['kind'] == 'ARMY' and len(route) > 1 and last not in (None, p.get('army')) and \
                view['armies'].get(last, {}).get('side') == side:
            # Force Procedure E.5: never end a voluntary Army move on another
            # friendly Army; 5.24 would remove one of them (12.7 SW plus the
            # removed commander's political rating). Passing through is legal.
            return Assessment(False, 'No voluntary Army merger (Force Procedure E.5, rule 5.24)')
        # 1. Real source, payment and route preparation (no dice, no state change).
        try:
            if '_planning_hash' not in self.__dict__:
                self._planning_hash = state.canonical_hash()
            _fast_prepare(state, True, self._planning_hash)
            if p.get('leaderless'):
                from .military import prepare_event_corps_move
                plan = prepare_event_corps_move(state, self.graph, side, proposal.card_number, p['origin'],
                                                p['infantry'], steps)
            elif p['kind'] == 'DIVISION':
                plan = prepare_division_move(state, self.graph, side, proposal.card_number, p['origin'],
                                             p['infantry'], steps, use='OC')
            else:
                values = {k: p[k] for k in ('kind', 'commander', 'infantry', 'cavalry', 'companions',
                                            'army', 'second_in_command') if k in p}
                values['cavalry'] = tuple(values.get('cavalry', ()))
                values['companions'] = tuple(values.get('companions', ()))
                plan = prepare_military_move(state, self.graph, side, proposal.card_number,
                                             steps=steps, **values)
        except (ValueError, KeyError, TypeError) as exc:
            return Assessment(False, str(exc))
        finally:
            _fast_prepare(state, False)
        # 2. River crossings: no crossing into an enemy fort; Confederate
        # crossings need the bar-specific naval-control answer (6.24-6.26).
        edges = self.__dict__.setdefault('_edges', {e['source_record_id']: e for e in self.graph.edges})
        moving = plan.formation()
        location = route[0]
        for step in steps:
            if step.action != 'move':
                continue
            edge = edges[step.edge_id]
            bars = edge.get('blue_bar_at_endpoints', {})
            dest = state.spaces[step.destination]
            if bars.get(step.destination) and (dest.fort == enemy or (dest.coastal_fort and dest.control == enemy)):
                return Assessment(False, 'No river crossing into an enemy fort')
            if side == 'CSA' and any(bars.values()):
                allowed = self.crossing(state, side, location, step.destination, deepcopy(edge), deepcopy(moving))
                if allowed is None:
                    return Assessment(None, 'Confederate river crossing remains unknown', execution_supported=False)
                if not allowed:
                    return Assessment(False, 'Confederate river crossing forbidden by Union naval control')
            location = step.destination
        target = route[-1]
        ts = view['spaces'][target]
        enemy_sp = view_sp(view, enemy, target)
        enemy_fort = ts['fort'] == enemy or (ts['coastal_fort'] and view_control(ts) == enemy)
        formation = plan.formation()
        moving_sp = formation['infantry'] + len(formation['cavalry'])
        # 5.29/5.34 at departure and at the endpoint (military._stationary_floor).
        floor = _floor_violation(view, side, formation, route[0], route[-1])
        if floor:
            return Assessment(False, floor)
        # Force Procedure F.4: an infantry force normally ends with an actual LOC;
        # a cavalry raid may end out of supply only when it removes a PC.
        raid = p['kind'] == 'CAVALRY' and any(x.action == 'remove_pc' for x in steps)
        converted, here = [], route[0]
        for x in steps:
            if x.action == 'move':
                here = x.destination
            elif x.action == 'convert':
                converted.append(here)
        if not raid and not self._endpoint_supplied(side, target, converted if RESOURCE_WAR else ()):
            return Assessment(False, 'Endpoint has no LOC (Force Procedure F.4)')
        # F.5: no trivial sacrifice to a neighbouring 10:1 overrun.
        own_fort = ts['fort'] == side or (ts['coastal_fort'] and view_control(ts) == side)
        if not own_fort:
            for other, _edge in self.graph.structural_neighbors(target, mode='land', turn=view['turn']):
                if moving_sp and view_sp(view, enemy, other) >= 10 * moving_sp:
                    return Assessment(False, 'Endpoint exposed to a 10:1 overrun (Force Procedure F.5)')
        fields = {}
        details = {}
        # 3. Battle prospect from the real CRT inputs, before any die exists.
        if enemy_sp or (enemy_fort and len(route) > 1):
            if len(route) < 2:
                return Assessment(False, 'A battle needs an approach space')
            approach = route[-2]
            key = _hash([formation, route[0], approach, target])
            if not enemy_sp and key not in self._forecast_cache:
                # 6.81: an ungarrisoned fort entered by land falls without a CRT battle.
                self._forecast_cache[key] = {'capture': 36, 'offense': 0, 'no_crt': True}
            if key not in self._forecast_cache:
                clone = state.clone()
                moving = deepcopy(formation)
                moving['space'] = route[0]
                try:
                    if approach != route[0]:
                        relocate_formation(clone, moving, route[0], approach)
                        _mark_transit(clone, moving, approach)   # mid-move at the approach
                    ctx = self.battle_context(clone)
                    commander = self.defender_commander(clone, enemy, target)
                    if commander is not None:
                        ctx['defender_commander'] = commander
                    prepared = prepare_land_battle(clone, moving, approach, target, ctx)
                    forecast = prepared.forecast()
                    value = {'capture': forecast['capture_pairs'], 'offense': prepared.inputs.attacker_drm}
                except UnsupportedEncounter as exc:
                    if '10:1' in str(exc):
                        # 5.72: the smaller force is eliminated without a battle.
                        # The engine executes the mover-larger case directly.
                        value = ({'capture': 36, 'offense': 0, 'no_crt': True} if moving_sp >= 10 * enemy_sp
                                 else {'illegal': 'Entry at 1:10 would eliminate the moving force (5.72)'})
                    else:
                        # Ungarrisoned fort entered by land (6.81): no CRT battle.
                        value = {'capture': 36, 'offense': 0, 'no_crt': True}
                except (ValueError, RulesBlocked) as exc:
                    value = {'error': str(exc)}
                self._forecast_cache[key] = value
            value = self._forecast_cache[key]
            if 'error' in value:
                return Assessment(None, 'Battle prospect: ' + value['error'], execution_supported=False)
            if 'illegal' in value:
                return Assessment(False, value['illegal'])
            if value.get('no_crt'):
                fields.update(meaningful=True, requires_battle=False)
                # No CRT battle (6.81 ungarrisoned fort, 5.72 overrun): the
                # offensive package plays no part, so all such forces tie at 0
                # in the failure-only rescue comparison.
                details['offensive_total'] = 0
            else:
                fields.update(requires_battle=True, favorable_pairs=value['capture'],
                              prospect_outcome='capture_and_survive', meaningful=True)
                details['offensive_total'] = value['offense']
                gate = union_attack_gate(side, moving_sp, enemy_sp, dispatch)
                if gate is not None:
                    fields['attack_gate'] = gate
        else:
            own_control = view_control(ts) == side
            support = ts['infantry'][side] > 0 and (ts['army'] is not None or
                                                    target == view.get('objectives', {}).get(side, {}).get('target'))
            tier = proposal.target_tier
            fields['meaningful'] = (not own_control) or support or tier <= 4 or \
                target in self._threats(view, side)
        return Assessment(True, 'Prepared route and public prospect; no future draw', fields, True, details)


    def _naval_prospect(self, state, plan, formation):
        """Running-the-guns faces and, for an opposed landing, the amphibious prospect."""
        from .battle import prepare_land_battle
        from src.combat import UnsupportedEncounter
        side, origin, target = plan.side, plan.origin, plan.destination
        enemy = _enemy(side)
        ts = state.spaces[target]
        torpedo = any(str(k).lower().replace('_', ' ') in {'torpedo', 'torpedoes'} and v == 'CSA'
                      for fort in plan.route.running_guns
                      for k, v in state.spaces[fort].naval_weapons.items())
        if plan.card_number == 59 and plan.use == 'EC':
            torpedo = False   # Farragut ignores the first torpedo
        faces = sum(1 for die in range(1, 7) if die + plan.guns_bonus - int(torpedo) >= 4) \
            if plan.route.running_guns else 6
        enemy_sp = ts.infantry[enemy] + sum(state.cavalry[c]['sp'] for c in ts.cavalry
                                            if state.cavalry[c]['side'] == enemy)
        hostile_fort = ts.fort == enemy or (ts.coastal_fort and ts.control == enemy)
        if not (enemy_sp or hostile_fort):
            return {'faces': faces, 'opposed': False}
        key = _hash(['naval', formation, origin, target, plan.assault_bonus, bool(plan.route.running_guns),
                     state.turn, state.strategy_round])
        if key not in self._forecast_cache:
            # The force attacks from its port without relocating, so the
            # read-only battle preparation can use the live position.
            clone = state
            try:
                ctx = self.battle_context(clone, {'naval': True, 'admiral_bonus': plan.assault_bonus,
                                                  'ran_guns': bool(plan.route.running_guns)})
                commander = self.defender_commander(clone, enemy, target)
                if commander is not None:
                    ctx['defender_commander'] = commander
                loc = ctx.get('loc', self.supply)

                def battle_loc(w, who, space, excluded_space=None, _loc=loc):
                    return _loc(w, who, origin if who == side else space, excluded_space=excluded_space)
                ctx['loc'] = battle_loc
                prepared = prepare_land_battle(clone, deepcopy(formation), origin, target, ctx)
                value = {'capture': prepared.forecast()['capture_pairs'], 'offense': prepared.inputs.attacker_drm}
            except (UnsupportedEncounter, ValueError, RulesBlocked, KeyError) as exc:
                value = {'error': str(exc)}
            self._forecast_cache[key] = value
        value = dict(self._forecast_cache[key], faces=faces, opposed=True)
        if 'capture' in value:
            value['favorable'] = value['capture'] * faces // 6
        return value

    def _assess_naval(self, view, dispatch, proposal):
        """A naval move: real preparation, F.4/F.5 screens and the amphibious prospect."""
        from .naval_actions import prepare_naval_move
        self._validate_view(view, proposal.side)
        side, p = proposal.side, proposal.payload
        enemy = _enemy(side)
        if proposal.card_number not in view['own_hand']:
            return Assessment(False, 'Real held payment required')
        state = self._state
        try:
            if '_planning_hash' not in self.__dict__:
                self._planning_hash = state.canonical_hash()
            _fast_prepare(state, True, self._planning_hash)
            plan = prepare_naval_move(state, self.graph, side, proposal.card_number, p['origin'],
                                      p['destination'], p['infantry'], general=p.get('general'),
                                      cavalry=p.get('cavalry'), use=proposal.use, path=p.get('path'))
        except (ValueError, KeyError, TypeError) as exc:
            return Assessment(False, str(exc))
        finally:
            _fast_prepare(state, False)
        formation = plan.formation()
        origin, target = plan.origin, plan.destination
        floor = _floor_violation(view, side, formation, origin, target)
        if floor:
            return Assessment(False, floor)
        if not self._endpoint_supplied(side, target):
            return Assessment(False, 'Endpoint has no LOC (Force Procedure F.4)')
        ts = view['spaces'][target]
        moving_sp = formation['infantry'] + len(formation['cavalry'])
        own_fort = ts['fort'] == side or (ts['coastal_fort'] and view_control(ts) == side)
        if not own_fort:
            for other, _edge in self.graph.structural_neighbors(target, mode='land', turn=view['turn']):
                if view_sp(view, enemy, other) >= 10 * moving_sp:
                    return Assessment(False, 'Endpoint exposed to a 10:1 overrun (Force Procedure F.5)')
        fields = {'minimum_ops': 3 if side == 'USA' and proposal.use == 'OC' else 1, 'meaningful': True}
        if proposal.use == 'EC':
            fields.update(event_legal=True, event_usefulness=1)
        value = self._naval_prospect(state, plan, formation)
        details = {'running_guns_faces': value['faces']}
        if 'error' in value:
            return Assessment(None, 'Amphibious prospect: ' + value['error'], execution_supported=False)
        if value.get('opposed'):
            fields.update(requires_battle=True, favorable_pairs=value['favorable'],
                          prospect_outcome='capture_and_survive')
            details['offensive_total'] = value['offense']
        intercept = self._interception_screen(dispatch, plan, formation, value['faces'])
        if intercept is not None:
            return Assessment(False, intercept)
        return Assessment(True, 'Prepared naval route and public prospect; no future draw', fields, True, details)

    def _interception_screen(self, dispatch, plan, formation, faces):
        """Force Procedure F.6: the largest legal interceptor must not sink the landing.

        Conditional on that interception succeeding, the battle at the landing
        space must still meet the Dispatch's prospect gate.
        """
        from .responses import interception_candidates, begin_move
        from .military import relocate_formation
        from .battle import prepare_land_battle
        from src.combat import UnsupportedEncounter
        state, side, target = self._state, plan.side, plan.destination
        enemy = _enemy(side)
        cache = self.__dict__.setdefault('_intercept_offers', {})
        if target not in cache:
            try:
                offers = interception_candidates(state, self.graph, enemy, target,
                                                 reaction_state=begin_move('screen', side),
                                                 naval_oracle=self.naval(state), connectivity_complete=True)
            except (RulesBlocked, ValueError):
                offers = ()
            cache[target] = offers
        offers = cache[target]
        if not offers:
            return None

        def size(offer):
            f = offer.formation
            return f['infantry'] + len(f['cavalry'])
        offer = min(offers, key=lambda o: (-size(o), -o.defense, o.origin.casefold()))
        key = _hash(['intercept', formation, plan.origin, target, offer.origin, repr(offer.formation),
                     plan.assault_bonus, state.turn, state.strategy_round])
        if key not in self._forecast_cache:
            clone = state.clone()
            try:
                relocate_formation(clone, deepcopy(offer.formation), offer.origin, target)
                ctx = self.battle_context(clone, {'naval': True, 'intercepted': True,
                                                  'admiral_bonus': plan.assault_bonus,
                                                  'ran_guns': bool(plan.route.running_guns)})
                commander = self.defender_commander(clone, enemy, target)
                if commander is not None:
                    ctx['defender_commander'] = commander
                loc = ctx.get('loc', self.supply)
                origin = plan.origin

                def battle_loc(w, who, space, excluded_space=None, _loc=loc):
                    return _loc(w, who, origin if who == side else space, excluded_space=excluded_space)
                ctx['loc'] = battle_loc
                capture = prepare_land_battle(clone, deepcopy(formation), plan.origin, target, ctx).forecast()['capture_pairs']
            except (UnsupportedEncounter, ValueError, RulesBlocked, KeyError):
                capture = 0
            self._forecast_cache[key] = capture
        capture = self._forecast_cache[key] * faces // 6
        if capture < dispatch['normal_attack_wins_required']:
            return f'A credible interception from {offer.origin} fails the prospect gate (Force Procedure F.6)'
        return None

    def _assess_campaign(self, view, dispatch, proposal):
        """Plan up to the card's activations on a private reserved clone."""
        self._validate_view(view, proposal.side)
        if proposal.card_number not in view['own_hand']:
            return Assessment(False, 'Real held payment required')
        clone = self._state.clone()
        try:
            clone.deck.reserve(proposal.side, proposal.card_number, 'EC', kind='normal')
        except ValueError as exc:
            return Assessment(False, str(exc))
        maximum = 3 if proposal.card_number in {83, 84} else 2
        planned = plan_campaign_activations(clone, self.graph, proposal.side, proposal.card_number,
                                            dispatch, used=set(), slots=maximum, mode=self.mode)
        if not planned:
            return Assessment(True, 'No useful legal Campaign activation', {'meaningful': False,
                              'event_legal': True}, True)
        moves = tuple(tuple(_components(p)) for p, _score in planned)
        naval = sum(p.get('movement_mode') == 'naval' for p, _score in planned)
        return Assessment(True, 'Planned Campaign activations on a reserved private clone',
                          {'meaningful': True, 'event_legal': True, 'event_usefulness': 1,
                           'campaign_moves': moves, 'naval_activations': naval}, True,
                          {'planned': [p for p, _ in planned]})



CAMPAIGN_FINAL_TURN = 13       # the 17.3 count follows Spring 1865
CLEARING_WINDOW = 3            # Union-first Border States are cleared in the last three turns


# Union resource war (autoplay 0.10 candidate). FTP_RESOURCE_WAR=0 turns it
# off for A/B comparison: no resource-seizure urgency, and the F.4 screen
# ignores the conversions a march makes on its way.
RESOURCE_WAR = os.environ.get('FTP_RESOURCE_WAR', '1') != '0'


def _resource_seizure(view, graph, proposal):
    """SW value a Union play takes at once from an undestroyed Confederate resource.

    A land or naval move whose infantry ends on such a space and converts it
    (or lands on a space the Union then holds), or a political placement on
    one. The Confederate capital counts as 12 (its flight costs 15 SW). Zero
    otherwise, and always for the Confederacy or outside the Campaign.
    """
    from .planner import _props, _control
    if not RESOURCE_WAR or proposal.side != 'USA' or not _sw_war(view, 'USA'):
        return 0

    def value(name):
        s = view['spaces'].get(name)
        if s is None or _control(s) == 'USA':
            return 0
        v = 0 if s['resource_destroyed'] else (_props(graph, name).get('resource_value') or 0)
        if name == view['capitals'].get('CSA'):
            v = max(v, 12)
        return v
    p = proposal.payload
    if proposal.kind == 'politics':
        return sum(value(n) for n in p.get('targets', ()))
    if proposal.kind not in {'move', 'naval'} or p.get('infantry', 0) <= 0:
        return 0
    target = proposal.target
    v = value(target)
    if not v:
        return 0
    if proposal.kind == 'move':
        steps = list(p.get('steps', ()))
        last = steps[-1] if steps else None
        action = last.get('action') if isinstance(last, dict) else getattr(last, 'action', None)
        # Ending there with infantry converts it at the Political Phase (11.1)
        # if not on the move itself; an unconverting pass-through does not count.
        if tuple(p.get('route', ()))[-1:] != (target,) and action != 'convert':
            return 0
    return v


# Union 0.11 candidate: FTP_ANACONDA=0 / FTP_EMANCIPATION_PUSH=0 turn them off.
ANACONDA = os.environ.get('FTP_ANACONDA', '1') != '0'
EMANCIPATION_PUSH = os.environ.get('FTP_EMANCIPATION_PUSH', '1') != '0'
# 0.12: Strategic Will plays (Anaconda, resource war) outrank other urgency-3
# plays, the larger SW benefit first (tier = -benefit). FTP_SW_FIRST=0: 0.11.
SW_FIRST = os.environ.get('FTP_SW_FIRST', '1') != '0'
from .planner import DRIVE_SW, CAPITAL_FLIGHT_SW   # 0.13: drives in the SW order
# 0.14: the Confederate SW defence (resource and capital guards, counterattacks on
# them and on closed blockade ports). FTP_CSA_GUARD=0 / FTP_CSA_ARRIVALS=0: 0.13.
CSA_GUARD = os.environ.get('FTP_CSA_GUARD', '1') != '0'
CSA_ARRIVALS = os.environ.get('FTP_CSA_ARRIVALS', '1') != '0'   # 0.14: arrivals guard first
CSA_PORTS = os.environ.get('FTP_CSA_PORTS', '0') != '0'   # 0.14 candidate: guard the last open ports
CSA_GUARD_WIDE = os.environ.get('FTP_CSA_GUARD_WIDE', '0') != '0'   # 0.15 candidate: a wider, firmer guard
CSA_PRESSURE = os.environ.get('FTP_CSA_PRESSURE', '0') != '0'   # 0.15 candidate: Union-state pressure in the SW order
CSA_FORTS = os.environ.get('FTP_CSA_FORTS', '0') != '0'   # 0.15 candidate: garrison the ports' guard forts
RACE_1861 = os.environ.get('FTP_RACE_1861', '0') != '0'   # 1861 candidate: the Border State race by the 13.2 score
RACE_1861_CSA = os.environ.get('FTP_RACE_1861_CSA', '0') != '0'   # 1861 candidate: the Confederacy races Missouri and Kentucky
SW_1861 = os.environ.get('FTP_SW_1861', '0')   # 1861 candidate: 'both', 'union' or 'csa' (any other: off)


def _sw_war(view, side):
    """Scenarios in which ``side``'s SW doctrine applies (the Union resource war
    and drives; the Confederate SW defence and arrival guard): the Campaign, and
    1861 with the candidate switch (13.2 gives the Union the game if
    Confederate SW ends below 80)."""
    if view.get('scenario') == 'campaign':
        return True
    return view.get('scenario') == '1861' and (SW_1861 in ('1', 'both') or SW_1861 == side.lower())
RACE_1861_CSA_MODE = 'finish' if os.environ.get('FTP_RACE_1861_CSA') == 'finish' else 'contest'


def _emancipation_push(view, proposal, fields):
    """#81 held, not yet qualified, and this gated attack has 6+ total SP."""
    if proposal.side != 'USA' or 81 not in view['own_hand'] or view.get('emancipation') \
            or view.get('own_special_eligibility', {}).get('81'):
        return False
    if not fields.get('requires_battle') or proposal.kind not in {'move', 'naval'}:
        return False
    p = proposal.payload
    cav = p.get('cavalry') or ()
    own = p.get('infantry', 0) + (len(cav) if isinstance(cav, (list, tuple)) else 1)
    enemy = view_sp(view, 'CSA', proposal.target)
    return own + enemy >= 6


def _beyond_interception(view, graph, proposal):
    """No enemy decision can stop the play: a political placement, or a land
    move none of whose spaces lies next to an enemy SP (no interception)."""
    if proposal.kind == 'politics':
        return True
    if proposal.kind != 'move':
        return False
    enemy = _enemy(proposal.side)
    for name in tuple(proposal.payload.get('route', ()))[1:]:
        for other, _edge in graph.structural_neighbors(name, mode='land', turn=view['turn']):
            if other in view['spaces'] and view_sp(view, enemy, other):
                return False
    return True


def _clearing_urgent(view, target):
    """A Confederate-held space the Union should clear now (Design Specification 3, item 4).

    In an original Union state, two Confederate PCs are one short of the 12.1.2
    penalty, charged every Political Phase. In a Union-first Border State they
    matter only at the 17.3 count, where three cancel a Union state, so the
    emergency there applies in the Campaign's last three turns.
    """
    if target not in view['spaces']:
        return False
    space = view['spaces'][target]
    state = space['state']
    if view_control(space) != 'CSA' or state not in cancellation_states(view):
        return False
    if union_state_pressure(view, state) < 2:
        return False
    if state in UNION_STATES:
        return True
    return view.get('scenario') == 'campaign' and view['turn'] > CAMPAIGN_FINAL_TURN - CLEARING_WINDOW


UNION_MASS_RATIO = 1.5          # Design Specification 5, ATTACK: Union attacks in mass
UNION_MASS_GATE = 18


def union_attack_gate(side, attacker_sp, defender_sp, dispatch):
    """The Union's mass-attack gate, or None for the Dispatch's own.

    The Union replaces its losses and the Confederacy largely cannot, so a
    Union attack with at least 1.5 times the defender's SP is taken at the
    press gate (18 of 36 capture-and-survive pairs) even under a steady or
    cautious Dispatch.
    """
    if side != 'USA' or not defender_sp or attacker_sp < UNION_MASS_RATIO * defender_sp:
        return None
    return min(dispatch['normal_attack_wins_required'], UNION_MASS_GATE)


def _border_race_state(view, side, proposal):
    """The Border State a play races for, if it can still be first controlled this turn.

    12.1.3 awards the first controller of Missouri or Kentucky 10 SW (West
    Virginia 5). A play counts when it adds the side's control there: a
    political placement, or infantry entering a space it does not control. The
    race is live while the state has no first controller and the side's
    controlled spaces plus the OPS of every held card reach the threshold.
    Both bots race (the Confederacy from 0.5).
    """
    from .planner import BORDERS
    if proposal.kind not in {'politics', 'move', 'naval'}:
        return None
    target = proposal.target
    if target not in view['spaces']:
        return None
    space = view['spaces'][target]
    state = space['state']
    if state not in BORDERS:
        return None
    first = view.get('border_first_control', {}).get(state)
    if first is not None:
        # 1861 race (candidate): the 13.2 score reads control at the end, and a
        # Union that reaches the threshold in a Confederate-first state takes it
        # back (12.1.3), so that race goes on for the Union.
        if not (RACE_1861 and view.get('scenario') == '1861' and side == 'USA' and first == 'CSA'
                and view.get('state_control', {}).get(state) == 'CSA'):
            return None
    if view_control(space) == side:
        return None
    if proposal.kind != 'politics' and (proposal.payload.get('infantry', 0) <= 0 or view_sp(view, _enemy(side), target)):
        return None
    if RACE_1861_CSA and view.get('scenario') == '1861' and side == 'CSA' and state == 'West Virginia' \
            and not _union_threatens_all_borders(view):
        # 1861 Confederate race (candidate): 13.2 gives the Confederacy the game
        # with Missouri and Kentucky; West Virginia only blocks a Union sweep,
        # so it is raced only while the Union could still take all three.
        return None
    own = sum(1 for x in view['spaces'].values() if x['state'] == state and view_control(x) == side)
    reach = own + sum(CARDS[c]['ops'] for c in view['own_hand'])
    return state if reach >= BORDERS[state] else None


def _union_threatens_all_borders(view):
    """The Union could still hold Missouri and Kentucky at the 13.2 score: it
    is first in each, or neither is decided and it is within 3 of the threshold."""
    from .planner import BORDERS
    first = view.get('border_first_control', {})
    for state in ('Missouri', 'Kentucky'):
        if first.get(state) == 'USA':
            continue
        if first.get(state) == 'CSA':
            return False
        held = sum(1 for x in view['spaces'].values() if x['state'] == state and view_control(x) == 'USA')
        if held + 3 < BORDERS[state]:
            return False
    return True


def _floor_violation(view, side, formation, origin, target):
    """The engine's 5.29/5.34 stationary floors, checked before execution.

    Origin after departure: an Army left behind keeps an SP and at most SP+3
    generals; otherwise generals left with no SP need a friendly fort (or any
    coastal fort). Endpoint (pre-battle count): an Army holds at most SP+3
    generals, any other stack at most SP+1.
    """
    spaces, cav, gens, armies = view['spaces'], view['cavalry'], view['generals'], view['armies']
    o, t = spaces[origin], spaces[target]
    moving_cav, moving_gen = set(formation['cavalry']), set(formation['generals'])

    def own_sp(space, skip=()):
        return space['infantry'][side] + sum(cav[c]['sp'] for c in space['cavalry']
                                             if cav[c]['side'] == side and c not in skip)

    def own_generals(space, skip=()):
        return [g for g in space['generals'] if gens[g]['side'] == side and g not in skip]

    army_moves = formation.get('army') is not None
    stay_sp = own_sp(o, moving_cav) - formation['infantry']
    stay_gen = own_generals(o, moving_gen)
    army_stays = bool(o['army']) and armies[o['army']]['side'] == side and not army_moves
    fort = o['fort'] == side or bool(o['coastal_fort'])
    if army_stays and (stay_sp <= 0 or len(stay_gen) > stay_sp + 3):
        return 'Departure would break the remaining Army (5.29)'
    if not army_stays and stay_gen and stay_sp <= 0 and not fort:
        return 'Departure strands generals (5.34)'
    end_sp = own_sp(t) + formation['infantry'] + sum(cav[c]['sp'] for c in moving_cav)
    end_gen = len(own_generals(t)) + len(moving_gen)
    end_army = army_moves or (bool(t['army']) and armies[t['army']]['side'] == side)
    if end_gen > end_sp + (3 if end_army else 1):
        return 'Endpoint exceeds its general limit (5.29/5.34)'
    return None

def _crossings_allowed(services, state, side, route, steps, formation):
    """True, False or None (unknown) for every river crossing on the route."""
    enemy = _enemy(side)
    edges = services.__dict__.setdefault('_edges', {e['source_record_id']: e for e in services.graph.edges})
    location = route[0]
    for step in steps:
        if step.action != 'move':
            continue
        edge = edges[step.edge_id]
        bars = edge.get('blue_bar_at_endpoints', {})
        dest = state.spaces[step.destination]
        if bars.get(step.destination) and (dest.fort == enemy or (dest.coastal_fort and dest.control == enemy)):
            return False
        if side == 'CSA' and any(bars.values()):
            allowed = services.crossing(state, side, location, step.destination, deepcopy(edge), deepcopy(formation))
            if not allowed:
                return allowed
        location = step.destination
    return True


def _components(payload):
    """Pieces an activation uses, named as the Campaign ledger names them."""
    if payload.get('movement_mode') == 'naval':
        names = [f"naval:{payload['origin']}"]
        return names + ([f"general:{payload['general']}"] if payload.get('general') else [])
    if payload['kind'] == 'DIVISION':
        return [f"division:{payload['origin']}:{payload['infantry']}"]
    names = [f'general:{g}' for g in (payload['commander'], *payload.get('companions', ())) if g]
    names += [f'cavalry:{c}' for c in payload.get('cavalry', ())]
    if payload.get('army'):
        names.append(f"army:{payload['army']}")
    return names


_THREE_OPS_CARD = min(n for n, c in CARDS.items() if c['ops'] == 3)


def plan_campaign_activations(work, graph, side, card_number, dispatch, *, used, slots, mode,
                              ledger=None):
    """Rank ordinary land activations for a Campaign already reserved in ``work``.

    Activations follow the Dispatch purpose order (ATTACK only at its prospect
    gate), then target tier, theatre and name, and never reuse a component.
    Returns up to ``slots`` (payload, score) rows from the current position.
    """
    from .planner import generate_proposals
    from .military import MilitaryStep, prepare_campaign_military_move, relocate_formation, _mark_transit
    from .division_live import prepare_campaign_division_move
    from .battle import prepare_land_battle
    from src.combat import UnsupportedEncounter
    view = work.public_view(side)
    view['own_hand'] = [_THREE_OPS_CARD]   # formation constructor: any general may activate
    services = AutoServices(work, graph, mode=mode)
    # The constructor's own hand is replaced by a 3-OPS stand-in, so the usual
    # "exact current own view" guard does not apply to these read-only queries.
    services._validate_view = lambda _view, _side: None
    services.skip_functions = True
    proposals = [p for p in generate_proposals(view, graph, dispatch, services)
                 if p.kind == 'move' and not p.payload.get('leaderless')]
    threats = services._threats(work.public_view(side), side)
    enemy = _enemy(side)
    gate = dispatch['normal_attack_wins_required']
    order = [x for x in dispatch['purposes']]
    available = {}
    if ledger is not None:
        for token, location in ledger['infantry_positions'].items():
            if location is not None and token not in ledger['used_components']:
                available[location] = available.get(location, 0) + 1
    scored = []
    seen = set()
    planning_hash = work.canonical_hash()
    # Paper workload bound: work through targets in priority order and stop
    # once a few targets have produced usable activations.
    proposals.sort(key=lambda p: (p.target not in threats, p.target_tier,
                                  dispatch['theatres'].index(_theatre_of(work, p.target)), p.target))
    targets_with_plans = set()
    for p in proposals:
        if len(targets_with_plans) >= 3 * slots and p.target not in targets_with_plans:
            continue
        payload = deepcopy(p.payload)
        if any(c in used for c in _components(payload)):
            continue
        if ledger is not None:
            free = available.get(payload['origin'], 0)
            if payload['infantry'] > free:
                payload['infantry'] = free
            if payload['kind'] == 'DIVISION' and payload['infantry'] < 1:
                continue
            if payload['kind'] == 'CORPS' and payload['infantry'] == 0 and not payload.get('cavalry'):
                continue
        key = _hash({k: v for k, v in payload.items() if k not in {'objective_target', 'expected_enemy_entry',
                                                                   'drive_goal', 'drive_value'}})
        if key in seen:
            continue
        seen.add(key)
        route = tuple(payload['route'])
        if len(route) - 1 > {'ARMY': 8, 'CORPS': 10, 'CAVALRY': 12, 'DIVISION': 7}[payload['kind']]:
            continue
        if any(view_sp(view, enemy, n) or view['spaces'][n]['fort'] == enemy for n in route[1:-1]):
            continue
        last = view['spaces'][route[-1]]['army']
        if payload['kind'] == 'ARMY' and len(route) > 1 and last not in (None, payload.get('army')) and \
                view['armies'].get(last, {}).get('side') == side:
            continue    # Force Procedure E.5 / 5.24: no voluntary Army merger, as in normal moves
        steps = tuple(MilitaryStep(**x) if isinstance(x, dict) else x for x in payload['steps'])
        try:
            _fast_prepare(work, True, planning_hash)
            if payload['kind'] == 'DIVISION':
                plan = prepare_campaign_division_move(work, graph, side, card_number, payload['origin'],
                                                      payload['infantry'], steps)
            else:
                choices = {k: payload[k] for k in ('commander', 'infantry', 'cavalry', 'companions',
                                                   'army', 'second_in_command') if k in payload}
                choices['cavalry'] = tuple(choices.get('cavalry', ()))
                choices['companions'] = tuple(choices.get('companions', ()))
                plan = prepare_campaign_military_move(work, graph, side, card_number, kind=payload['kind'],
                                                      steps=steps, **choices)
        except (ValueError, KeyError, TypeError, RulesBlocked):
            continue
        finally:
            _fast_prepare(work, False)
        if _crossings_allowed(services, work, side, route, steps, plan.formation()) is not True:
            continue
        if _floor_violation(view, side, plan.formation(), route[0], route[-1]):
            continue
        target = route[-1]
        ts = work.spaces[target]
        enemy_sp = ts.infantry[enemy] + sum(work.cavalry[c]['side'] == enemy for c in ts.cavalry)
        purpose = p.purpose
        capture = None
        if not enemy_sp and (ts.fort == enemy or (ts.coastal_fort and ts.control == enemy)):
            capture = 36        # 6.81: an ungarrisoned fort falls to land entry without a CRT battle
        elif enemy_sp:
            formation = plan.formation()
            moving = deepcopy(formation)
            moving['space'] = route[0]
            clone = work.clone()
            try:
                if len(route) > 2:
                    relocate_formation(clone, moving, route[0], route[-2])
                    _mark_transit(clone, moving, route[-2])
                ctx = services.battle_context(clone)
                commander = AutoServices.defender_commander(clone, enemy, target)
                if commander is not None:
                    ctx['defender_commander'] = commander
                capture = prepare_land_battle(clone, moving, route[-2], target, ctx).forecast()['capture_pairs']
            except UnsupportedEncounter as exc:
                capture = 36 if '10:1' not in str(exc) or formation['infantry'] + len(formation['cavalry']) >= 10 * enemy_sp else None
            except (ValueError, RulesBlocked, KeyError):
                capture = None
            doctrine = union_attack_gate(side, formation['infantry'] + len(formation['cavalry']), enemy_sp, dispatch)
            if capture is None or capture < (doctrine if doctrine is not None else gate):
                continue
        else:
            own = work.control_of(target) == side
            support = ts.infantry[side] > 0 and ts.army is not None
            if own and not support and target not in threats:
                continue
        urgency = 2 if threats.get(target) == 'capital' else 3 if target in threats else \
            3 if _resource_seizure(view, graph, replace(p, payload=payload)) else 5
        rank = order.index(purpose) if purpose in order else len(order)
        theatre = dispatch['theatres'].index(_theatre_of(work, target))
        score = (urgency, rank, p.target_tier, theatre, target if dispatch['tie_direction'] != 'descending' else
                 ''.join(chr(0x10FFFF - ord(ch)) for ch in target), -(capture or 0))
        scored.append((payload, score))
        targets_with_plans.add(target)
    naval_allowed = ledger is None or not ledger.get('naval_moves')
    if side == 'USA' and (ledger is None or not ledger.get('slots_used')):
        scored.extend(_campaign_special_candidates(work, graph, card_number, dispatch, services, threats,
                                                   used, planning_hash))
    if naval_allowed:
        scored.extend(_campaign_naval_candidates(work, graph, side, card_number, dispatch, services,
                                                 threats, used, available if ledger is not None else None,
                                                 planning_hash))
    scored.sort(key=lambda row: row[1])
    chosen, taken, naval = [], set(used), 0
    for payload, score in scored:
        parts = _components(payload)
        if any(c in taken for c in parts):
            continue
        if payload.get('movement_mode') in ('naval', 'special_army_naval'):
            if naval:
                continue
            naval += 1
        chosen.append((payload, score))
        if payload.get('movement_mode') == 'special_army_naval':
            break   # 6.15: it consumes the whole Campaign
        taken.update(parts)
        if len(chosen) == slots:
            break
    return chosen


def _campaign_naval_candidates(work, graph, side, card_number, dispatch, services, threats, used,
                               available, planning_hash):
    """One ordinary naval activation (4.32) scored like the land activations."""
    from .autoplay_functions import naval_specs
    from .naval_actions import prepare_campaign_naval_move
    view = work.public_view(side)
    view['own_hand'] = [_THREE_OPS_CARD] if side == 'USA' else [min(CARDS)]
    gate = dispatch['normal_attack_wins_required']
    order = list(dispatch['purposes'])
    rows, seen = [], set()
    for spec in naval_specs(services, view):
        p = deepcopy(spec['payload'])
        key = (spec['purpose'], p['origin'], p['destination'], p['infantry'], p['general'])
        if key in seen:
            continue
        seen.add(key)
        if available is not None:
            p['infantry'] = min(p['infantry'], available.get(p['origin'], 0))
            if p['infantry'] < 1:
                continue
        payload = {'kind': 'CORPS' if p['general'] else 'DIVISION', 'movement_mode': 'naval',
                   'origin': p['origin'], 'destination': p['destination'], 'infantry': p['infantry'],
                   'general': p['general'], 'path': None}
        if any(c in used for c in _components(payload)):
            continue
        try:
            _fast_prepare(work, True, planning_hash)
            plan = prepare_campaign_naval_move(work, graph, side, card_number, p['origin'], p['destination'],
                                               p['infantry'], general=p['general'])
        except (ValueError, KeyError, TypeError, RulesBlocked):
            continue
        finally:
            _fast_prepare(work, False)
        formation = plan.formation()
        target = plan.destination
        if _floor_violation(view, side, formation, plan.origin, target):
            continue
        if not services._endpoint_supplied(side, target):
            continue
        value = services._naval_prospect(work, plan, formation)
        if 'error' in value:
            continue
        capture = value.get('favorable')
        if value.get('opposed') and (capture is None or capture < gate):
            continue
        if services._interception_screen(dispatch, plan, formation, value['faces']) is not None:
            continue
        tier = _tier(view, graph, side, target) if target in view['spaces'] else 6
        urgency = 2 if threats.get(target) == 'capital' else 3 if target in threats else 5
        rank = order.index(spec['purpose']) if spec['purpose'] in order else len(order)
        theatre = dispatch['theatres'].index(_theatre_of(work, target))
        score = (urgency, rank, tier, theatre, target if dispatch['tie_direction'] != 'descending' else
                 ''.join(chr(0x10FFFF - ord(ch)) for ch in target), -(capture or 0))
        rows.append((payload, score))
    return rows


def _sw_causes(state):
    """Net SW change by printed cause over the game, places replaced by '*'.

    Read from the receipts in the state's logs; a transaction repeated in a
    nested receipt is counted once.
    """
    import re
    names = sorted(set(state.spaces) | set(state.state_control), key=len, reverse=True)
    pattern = re.compile('|'.join(re.escape(n) for n in names))
    seen, totals = set(), {'USA': {}, 'CSA': {}}

    def walk(x, side=None):
        if isinstance(x, dict):
            if {'before', 'after'} <= x.keys() and isinstance(x.get('before'), dict) and \
                    ('cause' in x or 'zone' in x):
                if 'cause' not in x:   # 10.5 blockade failure rows name only the zone
                    x = {**x, 'cause': 'blockade failure ' + str(x['zone'])}
                yield x.get('side', side) or ('CSA' if 'zone' in x else None), x
            for k, v in x.items():
                yield from walk(v, k if k in totals else side)
        elif isinstance(x, (list, tuple)):
            for v in x:
                yield from walk(v, side)
    for log in state.logs:
        for side, t in walk(log):
            if side not in totals:
                continue
            key = json.dumps([side, t['cause'], t['before'], t['after']], sort_keys=True, default=str)
            if key in seen:
                continue
            seen.add(key)
            cause = pattern.sub('*', str(t['cause']))
            delta = t['after']['value'] - t['before']['value']
            totals[side][cause] = totals[side].get(cause, 0) + delta
    return totals


def _wsp(work, side, name):
    sp = work.spaces[name]
    return sp.infantry[side] + sum(work.cavalry[c]['sp'] for c in sp.cavalry if work.cavalry[c]['side'] == side)


def _land_distances(work, graph, origin):
    from collections import deque
    dist, queue = {origin: 0}, deque([origin])
    while queue:
        name = queue.popleft()
        for other, edge in graph.structural_neighbors(name, mode='land', turn=work.turn):
            if other in work.spaces and other not in dist and edge.get('ordinary_strategy_movement') is not False:
                dist[other] = dist[name] + 1
                queue.append(other)
    return dist


def _campaign_special_candidates(work, graph, card_number, dispatch, services, threats, used, planning_hash):
    """6.15 Army-size naval moves (Union bot doctrine; each consumes the whole Campaign).

    (a) Peninsula: an Army of 6+ SP under McClellan, Grant or Sherman at
    Washington or Aquia Creek sails to Fort Monroe (Union, no Confederate SP)
    when it can leave Washington at least as strong as every Confederate SP
    within two spaces of it (and never fewer than 2 SP); Fort Monroe is three
    spaces nearer Richmond. (b) Riverine: a Grant/Sherman Army of at most 9 SP
    on a river port sails to the riverine port, free of Confederate SP and forts,
    nearest by land to the Union objective, when that gains 3+ spaces and the
    landing has a LOC.
    """
    from .naval_actions import (PENINSULA, PENINSULA_COMMANDERS, RIVERINE_COMMANDERS,
                                prepare_special_army_naval_move)
    from .naval import NavalResolver
    view = work.public_view('USA')
    rows = []
    capital = work.capitals.get('USA')
    objective = (work.objectives.get('USA') or {}).get('target')
    resolver = None
    for name, a in sorted(work.armies.items()):
        if a['side'] != 'USA' or a.get('commander') not in PENINSULA_COMMANDERS or a.get('transit_with'):
            continue
        if f'army:{name}' in used or f"general:{a['commander']}" in used:
            continue
        origin = a['space']
        s = work.spaces[origin]
        cav = sum(work.cavalry[c]['sp'] for c in s.cavalry if work.cavalry[c]['side'] == 'USA')
        options = []
        if origin in ('Washington, DC', 'Acquia Creek') and s.infantry['USA'] + cav >= 6:
            monroe = work.spaces['Fort Monroe']
            if monroe.control == 'USA' and not _wsp(work, 'CSA', 'Fort Monroe') and \
                    not (monroe.army and monroe.army != name):
                leave = 0
                if origin == capital:
                    near = _land_distances(work, graph, origin)
                    menace = sum(_wsp(work, 'CSA', n) for n, d in near.items() if 0 < d <= 2)
                    leave = max(2, menace)
                carried = min(s.infantry['USA'] - leave, 15 - cav)   # an Army moves at most 15 SP
                if carried + cav >= 6:
                    options.append(('Fort Monroe', carried, 4))
        if a['commander'] in RIVERINE_COMMANDERS and objective in work.spaces:
            resolver = resolver or NavalResolver(work, graph)
            here = any(st in resolver.station_rivers for st in resolver.port_stations.get(origin, ()))
            carried = min(s.infantry['USA'], 9 - cav)
            if here and carried >= 1:
                to_goal = _land_distances(work, graph, objective)
                best = None
                for port, stations in sorted(resolver.port_stations.items()):
                    if port == origin or port not in work.spaces or not any(st in resolver.station_rivers for st in stations):
                        continue
                    t = work.spaces[port]
                    if _wsp(work, 'CSA', port) or t.fort == 'CSA' or (t.coastal_fort and t.control == 'CSA'):
                        continue
                    if t.army and t.army != name:
                        continue
                    gain = to_goal.get(origin, 99) - to_goal.get(port, 99)
                    if gain >= 3 and (best is None or to_goal[port] < to_goal[best]):
                        best = port
                if best is not None:
                    options.append((best, carried, 4))
        for destination, carried, urgency in options:
            payload = {'movement_mode': 'special_army_naval', 'kind': 'ARMY', 'army': name,
                       'commander': a['commander'], 'origin': origin, 'destination': destination,
                       'infantry': carried, 'companions': (), 'cavalry': ()}
            try:
                _fast_prepare(work, True, planning_hash)
                plan = prepare_special_army_naval_move(work, graph, card_number, name, destination, carried)
            except (ValueError, KeyError, TypeError, RulesBlocked):
                continue
            finally:
                _fast_prepare(work, False)
            if plan.route.running_guns:
                continue   # bot doctrine: no Army risks running the guns
            if _floor_violation(view, 'USA', plan.formation(), origin, destination):
                continue
            if not services._endpoint_supplied('USA', destination):
                continue
            payload['companions'] = tuple(g for g in plan.generals if g != plan.commander
                                          and not work.generals[g]['cavalry'])
            payload['cavalry'] = tuple(plan.cavalry_units)
            theatre = dispatch['theatres'].index(_theatre_of(work, destination))
            rows.append((payload, (urgency, 0, 0, theatre, destination, 0)))
    return rows


def _theatre_of(work, name):
    from .planner import EAST, CENTER
    state = work.spaces[name].state
    return 'EAST' if state in EAST else 'CENTER' if state in CENTER else 'WEST'


class AutoCampaignSelector:
    """Choose each Campaign activation from the live position after the last one."""

    def __init__(self, graph, dispatch, mode):
        self.graph, self.dispatch, self.mode = graph, dispatch, mode
        self.records = []

    def __call__(self, view, ledger):
        import inspect
        # play_campaign_land passes only views; its live work clone sits in the
        # calling frame. The engine re-hashes that state after selection, so a
        # selector that changed it would be rejected.
        frame = inspect.currentframe().f_back
        work = frame.f_locals.get('work')
        if not isinstance(work, WorldState):
            raise RulesBlocked('Campaign selector could not reach the live position', subsystem='autoplay_campaign')
        used = set(ledger['used_components'])
        planned = plan_campaign_activations(work, self.graph, ledger['side'], ledger['card_number'],
                                            self.dispatch, used=used, slots=1, mode=self.mode, ledger=ledger)
        if not planned:
            self.records.append({'stop': True})
            return {'stop': True, 'reason': 'No further useful legal activation for this Dispatch'}
        payload = planned[0][0]
        if payload.get('movement_mode') == 'special_army_naval':
            self.records.append({'payload_kind': 'SPECIAL_ARMY_NAVAL', 'target': payload['destination']})
            return {k: deepcopy(payload[k]) for k in ('movement_mode', 'kind', 'army', 'origin',
                                                      'destination', 'infantry')}
        if payload.get('movement_mode') == 'naval':
            self.records.append({'payload_kind': 'NAVAL', 'target': payload['destination']})
            return {k: deepcopy(payload[k]) for k in ('kind', 'movement_mode', 'origin', 'destination',
                                                      'infantry', 'general', 'path')}
        self.records.append({'payload_kind': payload['kind'], 'target': payload['route'][-1]})
        allowed = {'kind', 'commander', 'infantry', 'steps', 'cavalry', 'companions', 'army',
                   'second_in_command', 'origin'}
        out = {k: deepcopy(v) for k, v in payload.items() if k in allowed}
        if out['kind'] == 'DIVISION':
            out = {k: out[k] for k in ('kind', 'origin', 'infantry', 'steps')}
        out['steps'] = [asdict(x) if not isinstance(x, dict) else x for x in out['steps']]
        return out


class _ShadowDeck:
    """Read-through deck whose reserve() only checks payment (no copy, no change)."""

    def __init__(self, deck):
        self._deck = deck

    def reserve(self, side, number, use, *, kind='normal'):
        if use not in {'OC', 'EC', 'DISCARD'}:
            raise ValueError('Unknown card use')
        if number not in self._deck.hands[side]:
            raise ValueError("Payment must come from that faction's actual held cards")
        if use == 'DISCARD' and (number in {81, 82} or (side == 'USA' and number == 14)):
            raise ValueError('Official restrictions forbid this voluntary discard')

    def __getattr__(self, name):
        return getattr(self._deck, name)


class _ReservedShadow:
    """Stand-in for the clone prepare_* builds only to hash a reserved deck."""

    def __init__(self, state):
        self.deck = _ShadowDeck(state.deck)

    def canonical_hash(self):
        return ''


def _fast_prepare(state, enable, cached=None):
    """Assessment only: skip the full-state clone/hash that prepare_* records.

    The prepared plan is discarded after assessment; execution prepares again
    against the real state, with real hashes.
    """
    if enable:
        state.__dict__['clone'] = lambda: _ReservedShadow(state)
        state.__dict__['canonical_hash'] = lambda: cached
        # The live state was validated when the round began and assessment
        # never changes it, so the prepare_* entry checks need not repeat it.
        state.__dict__['validate'] = lambda *a, **k: None
    else:
        state.__dict__.pop('clone', None)
        state.__dict__.pop('canonical_hash', None)
        state.__dict__.pop('validate', None)


class AutoCapitalChoices:
    """11.23 replacement site: the first legal site in a fixed public order."""

    def __init__(self, services):
        self.services = services

    def __call__(self, work):
        from .administration import legal_capital_sites
        choices = {}
        for side in ('USA', 'CSA'):
            if work.capitals[side] is not None:
                continue
            legal, unknown, _checks = legal_capital_sites(work, side, self.services.supply)
            if not legal:
                continue
            if side == 'USA':
                ordered = [n for n in UNION_REPLACEMENT_ORDER if n in legal] + sorted(n for n in legal if n not in UNION_REPLACEMENT_ORDER)
            else:
                ordered = sorted(legal, key=lambda n: (-(work.spaces[n].resource_value or 0), n.casefold()))
            choices[side] = ordered[0]
        return choices


class _ApproximateNorthEdge:
    """10.31 northern rail proof: in approximate mode no positive path = blocked."""

    def __init__(self, deviations):
        self.deviations = deviations
        self.original = None

    def __enter__(self):
        from . import reinforcements
        self.original = reinforcements.north_edge_connection
        original, deviations = self.original, self.deviations

        def patched(state, graph, origin, *, rail_only=False):
            proof = original(state, graph, origin, rail_only=rail_only)
            if proof.status == 'unknown':
                deviations.add('north_edge_unproved_assumed_blocked', turn=state.turn, space=origin,
                               reason=proof.reason)
                return reinforcements.RouteProof('blocked', reason='approximate: ' + proof.reason)
            return proof
        reinforcements.north_edge_connection = patched
        return self

    def __exit__(self, *exc):
        from . import reinforcements
        reinforcements.north_edge_connection = self.original
        return False


class _ApproximateOwnerChoices:
    """Owning-side choices the engine leaves open, with fixed conventions.

    * A defending Corps with tied commanders: highest political rating, then
      the owner's face-up Dispatch name order.
    * A loss larger than the stack's infantry: the engine's own casualty
      default (surviving cavalry are lost only after all infantry).
    * An Army's undeclared second-in-command among tied highest-political
      generals (5.36): the owner's face-up Dispatch name order, as the
      planner's own `_second` chooses.
    """

    def __init__(self, deviations):
        self.deviations = deviations

    def __enter__(self):
        from . import battle
        self.original_defending = battle.defending_formation
        self.original_loss = battle.apply_force_loss
        self.original_density = battle._repair_density
        original_defending, original_loss = self.original_defending, self.original_loss
        original_density = self.original_density

        def density(state, space_name, side, context):
            space = state.spaces[space_name]
            army = state.armies.get(space.army)
            bound = (context or {}).get('second_in_command', {})
            if army and army['side'] == side and space.army not in bound and army.get('second_in_command') is None:
                others = [g for g in space.generals if g != army.get('commander')
                          and state.generals[g]['side'] == side and not state.generals[g]['cavalry']]
                if others:
                    top = max(state.generals[g]['political'] or 0 for g in others)
                    tied = [g for g in others if (state.generals[g]['political'] or 0) == top]
                    if len(tied) > 1:
                        current = state.dispatch_state.get(side, {}).get('deck', {}).get('current')
                        descending = DISPATCHES.get(current, {}).get('tie_direction') == 'descending'
                        chosen = sorted(tied, key=lambda g: g.casefold(), reverse=descending)[0]
                        context = {**(context or {}), 'second_in_command': {**bound, space.army: chosen}}
            if not (context or {}).get('choose_excess_generals'):
                from .phase_actions import choose_excess_generals
                context = {**(context or {}), 'choose_excess_generals': choose_excess_generals}
            return original_density(state, space_name, side, context)
        battle._repair_density = density

        def defending(state, side, space, *, commander=None, elite=0):
            if commander is None:
                commander = AutoServices.defender_commander(state, side, space)
            return original_defending(state, side, space, commander=commander, elite=elite)

        def loss(state, side, space, count, *, cavalry_losses=(), cause='event', context=None):
            stack = state.spaces[space]
            if not cavalry_losses and count > stack.infantry[side]:
                cavalry = [c for c in stack.cavalry if state.cavalry[c]['side'] == side]
                cavalry_losses = tuple(cavalry[:count - stack.infantry[side]])
            return original_loss(state, side, space, count, cavalry_losses=cavalry_losses,
                                 cause=cause, context=context)
        battle.defending_formation = defending
        battle.apply_force_loss = loss
        return self

    def __exit__(self, *exc):
        from . import battle
        battle.defending_formation = self.original_defending
        battle.apply_force_loss = self.original_loss
        battle._repair_density = self.original_density
        return False


class _ApproximateBlockadePorts:
    """10.52 blockade-runner ports with no proved LOC count as closed (convention 7).

    The 12.1.1 predicate already reads "no positive path to another resource"
    as no LOC. The Confederate blockade-runner reinforcement (10.42) stopped on
    the same unknown when no port in a zone was proved open; it now reads it
    the same way. Logged as blockade_port_without_proved_loc_counted_closed.
    """

    def __init__(self, deviations):
        self.deviations = deviations

    def __enter__(self):
        from . import reinforcements
        self.original = reinforcements.blockade_port_open
        original, deviations = self.original, self.deviations
        logged = set()

        def patched(state, graph, name, naval=None):
            answer = original(state, graph, name, naval)
            if answer is None:
                if (state.turn, name) not in logged:
                    logged.add((state.turn, name))
                    deviations.add('blockade_port_without_proved_loc_counted_closed', turn=state.turn, port=name)
                return False
            return answer
        reinforcements.blockade_port_open = patched
        return self

    def __exit__(self, *exc):
        from . import reinforcements
        reinforcements.blockade_port_open = self.original
        return False


class _Approximations:
    """All approximate-mode engine conventions, active for a whole game."""

    def __init__(self, deviations, enabled):
        # Owner choices (convention 6) are the bots' own decisions where the
        # engine asks the owning player; they apply in strict mode as well.
        self.parts = [_ApproximateOwnerChoices(deviations)]
        if enabled:
            self.parts = [_ApproximateNorthEdge(deviations)] + self.parts + [_ApproximateBlockadePorts(deviations)]

    def __enter__(self):
        for part in self.parts:
            part.__enter__()
        return self

    def __exit__(self, *exc):
        for part in reversed(self.parts):
            part.__exit__(*exc)
        return False


def _returned_cavalry_sp_sites(work, graph, loc, side, used_states):
    """Legal sites for a 5.54 returned Cavalry Brigade SP.

    Confederate: 10.42/10.43 and the 10.43 exception — a CSA-controlled space
    with a LOC in a CSA-controlled original state, staying one SP per state
    when possible, otherwise any Confederate-controlled space with a LOC.
    Union: 10.3 states no placement for this SP, so the convention is an
    ordinary Union arrival site (any region, or Washington when its northern
    rail LOC is proved), picked by the engine's arrival order.
    """
    from . import reinforcements as R
    if side == 'CSA':
        legal = [n for n, s in work.spaces.items()
                 if s.state in R.CONFEDERATE_STATES and work.state_control.get(s.state) == 'CSA'
                 and R._arrival_legal(work, graph, 'CSA', n, loc) is True]
        fresh = [n for n in legal if work.spaces[n].state not in used_states]
        if fresh or legal:
            return fresh or legal
        return [n for n in work.spaces if R._arrival_legal(work, graph, 'CSA', n, loc) is True]
    sites = []
    if R._arrival_legal(work, graph, 'USA', 'Washington, DC', loc, needs_north=True, rail_north=True) is True:
        sites.append('Washington, DC')
    for region in ('EAST', 'CENTRAL', 'WEST'):
        legal, _unknown = R._region_eligible(work, graph, region, loc, False)
        sites.extend(n for n in legal if n not in sites)
    return sites


def _place_returned_cavalry_sp(work, graph, loc, deviations, sides, details):
    """Place every due 5.54 returned SP for `sides`; the engine blocks on it."""
    from . import reinforcements as R
    due = [r for r in work.cavalry_sp_return_track if r['side'] in sides and r['return_turn'] <= work.turn]
    if not due:
        return
    used_states = {work.spaces[p['space']].state for p in details.get('placements', ())
                   if isinstance(p, dict) and p.get('space') in work.spaces}
    rows = []
    for entry in due:
        side = entry['side']
        sites = _returned_cavalry_sp_sites(work, graph, loc, side, used_states)
        space = R._pick(work, side, sites) if sites else None
        if space is not None:
            work.spaces[space].infantry[side] += entry.get('sp', 1)
            used_states.add(work.spaces[space].state)
        rows.append({'side': side, 'general': entry.get('general'), 'space': space,
                     'ruling': '10.43 exception' if side == 'CSA' else 'ordinary Union arrival site'})
        if space is None:
            deviations.add('returned_cavalry_sp_without_legal_site', turn=work.turn, side=side,
                           general=entry.get('general'))
        work.cavalry_sp_return_track.remove(entry)
    details['returned_cavalry_sp'] = rows


def _register_returned_cavalry_sp(services, driver, deviations):
    """Resolve 5.54 returned SPs at Step A (or before the reveal); settled ruling 1."""
    for side in SIDES:
        key = f'reinforcement_A_{side}'
        original = driver.phase_handlers.get(key)
        if original is None:
            continue

        def step_a(work, side=side, original=original):
            due = [r for r in work.cavalry_sp_return_track if r['side'] == side and r['return_turn'] <= work.turn]
            work.cavalry_sp_return_track = [r for r in work.cavalry_sp_return_track if r not in due]
            receipt = original(work)
            work.cavalry_sp_return_track.extend(due)
            if not work.game_over:
                _place_returned_cavalry_sp(work, services.graph, services.supply, deviations, {side}, receipt.details)
            else:
                work.cavalry_sp_return_track = [r for r in work.cavalry_sp_return_track if r not in due]
            return receipt
        driver.register_phase(key, step_a)
    reveal = driver.phase_handlers.get('general_reveal')
    if reveal is not None:
        def general_reveal(work, reveal=reveal):
            extra = {}
            _place_returned_cavalry_sp(work, services.graph, services.supply, deviations, set(SIDES), extra)
            receipt = reveal(work)
            if extra:
                receipt.details['returned_cavalry_sp'] = extra['returned_cavalry_sp']
            return receipt
        driver.register_phase('general_reveal', general_reveal)


def _csa_stake(view, graph, name):
    """Confederate SW at stake if the Union takes ``name``: an undestroyed
    resource's value, the capital's (at least 12) and its government's flight
    (15). Zero for a space the Union already controls."""
    from .planner import _props, _control
    s = view['spaces'].get(name)
    if s is None or _control(s) == 'USA':
        return 0
    value = 0 if s['resource_destroyed'] else (_props(graph, name).get('resource_value') or 0)
    if name == view['capitals'].get('CSA'):
        value = max(value, 12) + CAPITAL_FLIGHT_SW
    return value


def _csa_need(view, graph, name):
    """Confederate SP a guarded space needs: two at a port (a Union landing
    carries at most 3), and two thirds of the largest Union stack within two
    land steps (the Union drive and mass-attack ratio is 1.5); four steps for
    the capital, one Army move away."""
    from .planner import _enemy_near, _props
    if CSA_GUARD_WIDE:
        # 0.15 candidate: watch three spaces around a resource (four around the
        # capital) and hold one SP more than two thirds, so the Union never
        # reaches its 1.5 to 1 mass-attack ratio there.
        near = _enemy_near(view, graph, 'CSA', name, 4 if name == view['capitals'].get('CSA') else 3)
        need = -(-2 * near // 3) + 1 if near else 0
    else:
        near = _enemy_near(view, graph, 'CSA', name, 4 if name == view['capitals'].get('CSA') else 2)
        need = -(-2 * near // 3) if near else 0
    if _props(graph, name).get('port'):
        need = max(need, 2)
    return need


def _csa_pressure_value(view, proposal):
    """Confederate SW a play earns by Union-state pressure (12.1.2), else 0.

    A political placement, or a move whose infantry ends unopposed, on a space
    of an original Union state the Confederacy does not control. Reaching
    three Confederate-controlled spaces there is worth 5 SW at each Political
    Phase, counted for at most three (the Union clears them); the second is
    worth 2, as the step towards it.
    """
    p = proposal.payload
    if proposal.kind == 'politics':
        targets = [n for n in p.get('targets', ()) if n in view['spaces']]
    elif proposal.kind in {'move', 'naval'} and p.get('infantry', 0) > 0 and \
            proposal.target in view['spaces'] and not view_sp(view, 'USA', proposal.target):
        route = tuple(p.get('route', ()))
        targets = [proposal.target] if (not route or route[-1] == proposal.target) else []
    else:
        return 0
    best = 0
    for state in {view['spaces'][n]['state'] for n in targets}:
        if state not in UNION_STATES:
            continue
        held = union_state_pressure(view, state)
        added = sum(1 for n in targets if view['spaces'][n]['state'] == state and view_control(view['spaces'][n]) != 'CSA')
        if held >= 3 or not added:
            continue
        if held + added >= 3:
            best = max(best, 5 * min(3, max(1, 13 - view['turn'])))
        elif held + added == 2:
            best = max(best, 2)
    return best


def _csa_arrival_order(graph):
    """Confederate arrival preference (0.14; FTP_CSA_ARRIVALS=0 turns it off): the
    exposed undestroyed resources and capital first, the larger stake first;
    10.43 still places one SP per original state."""
    def provider(view, side):
        if side != 'CSA' or not _sw_war(view, 'CSA'):
            return None
        rows = []
        for name in view['spaces']:
            stake = _csa_stake(view, graph, name)
            if stake and not view_sp(view, 'USA', name) and view_sp(view, 'CSA', name) < _csa_need(view, graph, name):
                rows.append((-stake, name))
        if CSA_FORTS:
            # Fort garrisons (0.15 candidate): an empty Confederate guard fort
            # of a port the Confederacy still holds, one SP each (6.83).
            from .supply import COASTAL_GUARDS
            for port, fort in COASTAL_GUARDS.items():
                f, q = view['spaces'].get(fort), view['spaces'].get(port)
                if f and q and view_control(f) == 'CSA' and view_control(q) == 'CSA' and \
                        not view_sp(view, 'CSA', fort) and not view_sp(view, 'USA', fort) and not view_sp(view, 'USA', port):
                    rows.append((-max(1, 13 - view['turn']), fort))
        return {'destination_order': tuple(name for _stake, name in sorted(rows))}
    return provider


def _register_phases(services, driver, deviations=None):
    from .administration import resolve_capital_relocation
    if CSA_ARRIVALS:
        services.register_phases(driver, arrival_choices=_csa_arrival_order(services.graph))
    else:
        services.register_phases(driver)
    chooser = AutoCapitalChoices(services)
    driver.register_phase('capital_relocation',
                          lambda work: resolve_capital_relocation(work, services.supply, chooser(work)))
    if deviations is not None:
        # Settled ruling 1 (5.54 returned Cavalry Brigade SP): both modes.
        _register_returned_cavalry_sp(services, driver, deviations)
    _register_strategic_movement(services, driver, deviations)
    _register_state_conditions(services, driver, deviations)
    from .phase_actions import resolve_attrition_with_choices
    # Settled ruling 24: the 8.3 coastal immunity from being out of supply also
    # spares a force in a coastal fort space the 9.2 forage loss.
    driver.register_phase('attrition', lambda work: resolve_attrition_with_choices(
        work, services.supply, valley_loc=services.valley_loc, valley_space=_valley_force(services, work),
        coastal_forage_exempt=True))


def _valley_force(services, work):
    """8.42: the Confederate bot's one Valley-supplied force at Attrition.

    Among Confederate Armies or Corps (a regular general) whose forage would
    cost SP because they have no ordinary LOC but do have a LOC to the
    Valley, the one that would lose the most SP (ties: space name). None
    when no force needs it or the Valley is not available.
    """
    from .phases import VALLEY, _loc_status
    from ..phase_math import compute_attrition
    if not all(work.control_of(n) == 'CSA' for n in VALLEY) or work.event_flags.get('shenandoah_devastated'):
        return None
    best = None
    for name in sorted(work.spaces):
        space = work.spaces[name]
        total = _wsp(work, 'CSA', name)
        if total <= 2:
            continue
        regular = any(not work.generals[g]['cavalry'] and work.generals[g]['side'] == 'CSA' for g in space.generals)
        if not (space.army or regular):
            continue
        remaining = total - compute_attrition(total, True).normal_loss
        forage = compute_attrition(remaining, True).normal_loss
        if not forage:
            continue
        if _loc_status(services.supply(work, 'CSA', name)) is not False:
            continue   # supplied (or unknown: the engine then decides)
        if _loc_status(services.valley_loc(work, 'CSA', name)) is not True:
            continue
        if best is None or forage > best[0]:
            best = (forage, name)
    return best[1] if best else None


def _register_state_conditions(services, driver, deviations):
    """12.1.1 facts for a Confederate state the Union has reached the threshold in.

    No undestroyed resource space and no open blockade-runner port (10.52: an
    open port is Confederate-controlled, its coastal fort too, with a LOC to
    another resource). The engine registers the step without these facts.
    """
    from .state_control import resolve_state_control
    from .reinforcements import blockade_port_open
    from .supply import BR_PORTS
    graph = services.graph

    def resources_clear(work, state_name):
        answer = True
        for name, space in work.spaces.items():
            if space.state != state_name:
                continue
            value = space.resource_value if space.resource_value is not None else \
                graph.nodes.get(name, {}).get('properties', {}).get('resource_value')
            if value is None:
                answer = None
            elif value > 0 and not space.resource_destroyed and name not in work.destroyed_resources:
                return False
        return answer

    def ports_closed(work, state_name):
        naval = services.naval(work)
        answer = True
        for name in sorted(BR_PORTS):
            if name not in work.spaces or work.spaces[name].state != state_name:
                continue
            is_open = blockade_port_open(work, graph, name, naval)
            if is_open is True:
                return False
            if is_open is None:
                if services.mode == 'strict':
                    answer = None
                elif deviations is not None:
                    # Same convention as LOC: no positive path to another
                    # resource through the transcribed map counts as none.
                    deviations.add('blockade_port_without_proved_loc_counted_closed', turn=work.turn,
                                   state=state_name, port=name)
        return answer

    driver.register_phase('political_state', lambda work: resolve_state_control(
        work, resources_clear=resources_clear, ports_closed=ports_closed,
        mississippi_control=lambda w: services.naval(w).mississippi_control()))


def _register_strategic_movement(services, driver, deviations):
    """Reinforcement Step B with the Force Procedure I transfers (10.21-10.23)."""
    from .reinforcements import resolve_strategic_movement
    from .autoplay_functions import strategic_transfers
    for side in SIDES:
        key = f'reinforcement_B_{side}'
        original = driver.phase_handlers.get(key)
        if original is None:
            continue

        def step_b(work, side=side, original=original):
            if work.turn == 1:
                return original(work)
            current = work.dispatch_state.get(side, {}).get('deck', {}).get('current')
            transfers = strategic_transfers(work, services.graph, side, services.supply, services.naval(work),
                                            dispatch=DISPATCHES.get(current))
            if not transfers:
                return original(work)
            try:
                return resolve_strategic_movement(work, services.graph, side, transfers, services.supply,
                                                  naval=services.naval(work))
            except (RulesBlocked, ValueError) as exc:
                if services.mode == 'strict':
                    raise
                if deviations is not None:
                    deviations.add('strategic_movement_rejected', turn=work.turn, side=side,
                                   reason=str(exc)[:200])
                return original(work)
        driver.register_phase(key, step_b)


def _choose_initiative(state, deviations, graph=None, mode='approximate'):
    """3.31 Confederate bot initiative (Design Specification 1).

    The Confederacy goes first only by committing a held Campaign event that
    can immediately win, answers a public capital or Army threat (crisis), or
    secures an expiring high-tier objective the Union's first play could block.
    No Confederate victory under 17.2 is instant (only the Union's are), so the
    win branch never applies. The objective branch: the Confederate objective
    is live with one play left, is tier 3 or better, a planned activation ends
    on it, and a Union force stands within two spaces of it.
    """
    from .planner import _tier
    held = sorted(CAMPAIGNS.intersection(state.hands['CSA']))
    if held and graph is not None:
        current = state.dispatch_state['CSA']['deck']['current']
        dispatch = DISPATCHES[current]
        services = AutoServices(state, graph, mode=mode)
        view = state.public_view('CSA')
        threats = services._threats(view, 'CSA')
        objective = state.objectives.get('CSA', {})
        target = objective.get('target') if objective.get('plays_remaining', 0) == 1 else None
        if target is not None and target in state.spaces:
            near = {target} | {n for n, _e in graph.structural_neighbors(target, mode='land', turn=state.turn)}
            near |= {m for n in list(near) for m, _e in graph.structural_neighbors(n, mode='land', turn=state.turn)}
            contested = any(view_sp(view, 'USA', n) for n in near if n in state.spaces)
            if not contested or _tier(view, graph, 'CSA', target) > 3:
                target = None
        if threats or target is not None:
            for card in held:
                clone = state.clone()
                clone.phase, clone.current_side = 'strategy', 'CSA'
                clone.deck.reserve('CSA', card, 'EC', kind='normal')
                planned = plan_campaign_activations(clone, graph, 'CSA', card, dispatch, used=set(),
                                                    slots=3 if card in {83, 84} else 2, mode=mode)
                ends = {p['route'][-1] if 'route' in p else p['destination'] for p, _score in planned}
                if ends & set(threats) or (target is not None and target in ends):
                    TurnDriver(state).choose_first('CSA', campaign_card=card)
                    return
    TurnDriver(state).choose_first('USA')


def _objective_before(state, side, proposal, candidate):
    objective = state.objectives[side]
    if objective.get('target') and objective.get('plays_remaining', 0) > 0:
        return
    if proposal.use == 'DISCARD' or not proposal.target or proposal.target not in state.spaces:
        return
    if candidate is not None and candidate.tier <= 5:
        state.objectives[side] = {'target': proposal.target, 'plays_remaining': 2}


def _objective_after(state, side):
    objective = state.objectives[side]
    target = objective.get('target')
    if target and target in state.spaces and state.control_of(target) == side and \
            not any(state.spaces[target].infantry[_enemy(side)] for _ in [0]):
        state.objectives[side] = {'target': None, 'plays_remaining': 0}


GRAND_ECORE = 'Grand Ecore'


def _action_key(proposal):
    """The same action paid by a different card (excluded together after a rejection)."""
    return 'action:' + _hash({'kind': proposal.kind, 'use': proposal.use, 'payload': proposal.payload})


def _formation_key(proposal):
    """One moving force, whatever its route or payment (0.5.1 retry convention)."""
    p = proposal.payload
    return 'formation:' + _hash({'kind': p.get('kind'), 'origin': p.get('origin'), 'commander': p.get('commander'),
                                 'companions': list(p.get('companions', ())), 'cavalry': list(p.get('cavalry', ()))})


# An execution rejection for one of these reasons belongs to the force itself
# (its generals, its Army), not to the route: every other move of the same
# force is excluded for the rest of the round.
_FORCE_REJECTIONS = ('5.29', '5.34', 'strands', 'Stationary', 'general density')


def play_red_river_oc(state, graph, deviations):
    """Union #14 as its required OC when no executable OC plan exists.

    The OC is spent without an operation; the turn driver then applies the
    printed end-of-movement test (-5 Union SW unless a Union SP is on or
    adjacent to Grand Ecore).
    """
    from .turns import CardAuthorization, EffectReceipt

    def effect(work):
        return EffectReceipt('red-river-oc-no-operation', ('Strategy card 14', '4.23'),
                             details={'approximation': 'OC spent without an operation'})
    receipt = TurnDriver(state).play_normal('USA', 14, 'OC', effect,
                                            authorization=CardAuthorization(minimum_ops=1))
    deviations.add('red_river_oc_without_operation', turn=state.turn)
    return receipt


def _idle_oc_card(state, side):
    """The held special card (#81/#82) a bot may play as an OC with no operation.

    Neither card may be discarded. When the hand holds nothing else, and the
    card's late-hand OC window is open, its OPS may simply go unused (settled
    ruling 23), as the alternative is an action the Dispatch forbids.
    """
    hand = state.hands[side]
    if not hand or any(n not in (81, 82) for n in hand):
        return None
    driver = TurnDriver(state)
    if 82 in hand and not driver._special_eligible(82) and \
            (len(hand) == 1 or (len(hand) == 2 and 81 in hand)):
        return 82
    if hand == [81] and not driver._special_eligible(81):
        return 81
    return None


def play_oc_without_operation(state, side, card):
    from .turns import CardAuthorization, EffectReceipt

    def effect(work):
        return EffectReceipt('oc-no-operation', ('4.1', f'Strategy card {card}'),
                             details={'ruling': 'settled ruling 23: OPS left unused'})
    return TurnDriver(state).play_normal(side, card, 'OC', effect, authorization=CardAuthorization(minimum_ops=1))


def play_normal_round(state, graph, *, mode, deviations, max_retries=12):
    """Plan and execute the bot's next normal Strategy round."""
    side = state.current_side
    current = prepare_normal_dispatch(state)
    dispatch = DISPATCHES[current]
    excluded = set()
    for attempt in range(max_retries + 1):
        # Approximate mode's last resort: when the retry budget is spent, only a
        # discard (or the Red River fallback) remains, rather than a halt.
        last_resort = attempt == max_retries
        if last_resort and mode != 'approximate':
            break
        services = AutoServices(state, graph, mode=mode, deviations=deviations,
                                campaign_selector=AutoCampaignSelector(graph, dispatch, mode))
        services.enable_responses()
        view = policy_view(state, side)
        original_assess = services.assess

        committed = state.initiative_campaign if side == 'CSA' else None
        forced_richmond = side == 'USA' and bool(state.event_flags.get('forward_to_richmond_due'))

        def assess(v, d, p, _orig=original_assess):
            if p.id in excluded or _action_key(p) in excluded or \
                    (p.kind == 'move' and _formation_key(p) in excluded):
                return Assessment(False, 'execution rejected earlier this round')
            if last_resort and p.kind != 'discard':
                return Assessment(False, 'retry budget spent: discard only')
            if committed is not None and not (p.card_number == committed and p.use == 'EC'):
                return Assessment(False, '3.31: the committed Campaign must be played first')
            if forced_richmond and not (p.kind == 'event' and p.card_number == 3 and p.use == 'EC'):
                return Assessment(False, '4.26: the Union plays Forward to Richmond this round')
            return _orig(v, d, p)
        services.assess = assess
        decision = plan_normal(view, graph, services, dispatch, approximate=(mode == 'approximate'))
        threatening = decision.diagnostics.get('unresolved_precedence', [])
        if decision.blocked and mode == 'approximate' and side == 'USA' and 14 in state.hands['USA'] \
                and decision.reason.startswith('No certified legal action'):
            play_red_river_oc(state, graph, deviations)
            return {'side': side, 'turn': state.turn, 'dispatch': current, 'kind': 'red_river_oc',
                    'purpose': 'FALLBACK', 'card': 14, 'use': 'OC', 'target': GRAND_ECORE,
                    'attempts': attempt + 1, 'urgency': None, 'favorable_pairs': None, 'formation': None}
        idle = _idle_oc_card(state, side) if decision.blocked and not threatening and \
            decision.reason.startswith('No certified legal action') else None
        if idle is not None:
            play_oc_without_operation(state, side, idle)
            return {'side': side, 'turn': state.turn, 'dispatch': current, 'kind': 'oc_no_operation',
                    'purpose': 'FALLBACK', 'card': idle, 'use': 'OC', 'target': '',
                    'attempts': attempt + 1, 'urgency': None, 'favorable_pairs': None, 'formation': None}
        if decision.blocked:
            raise RulesBlocked('Planner blocked: ' + decision.reason, subsystem='autoplay_planner',
                               details={'side': side, 'turn': state.turn, 'threatening': threatening[:10]})
        proposal, candidate = decision.proposal, decision.candidate
        if threatening:
            deviations.add('unsupported_option_could_outrank', turn=state.turn, side=side,
                           chosen=proposal.kind, purpose=proposal.purpose, card=proposal.card_number,
                           options=sorted({(t['kind'], t['purpose']) for t in threatening})[:8],
                           reasons=sorted({(t['kind'], t.get('card') if t['kind'] in ('event', 'campaign') else None,
                                           str(t.get('reason', ''))[:140]) for t in threatening}, key=str)[:16])
        snapshot = state.to_dict()
        try:
            _objective_before(state, side, proposal, candidate)
            receipt = services.execute(proposal)
        except (RulesBlocked, ValueError, KeyError, TypeError) as exc:
            if _DEBUG:
                import traceback
                traceback.print_exc()
                print('PROPOSAL', proposal.kind, proposal.target, json.dumps(proposal.payload, default=str)[:600])
            state.replace_with(WorldState.from_dict(snapshot))
            if mode == 'strict':
                raise
            excluded.add(proposal.id)
            excluded.add(_action_key(proposal))
            if proposal.kind == 'move' and any(x in str(exc) for x in _FORCE_REJECTIONS):
                excluded.add(_formation_key(proposal))
            deviations.add('execution_rejected', turn=state.turn, side=side, action=proposal.kind,
                           card=proposal.card_number, reason=str(exc)[:200])
            continue
        _objective_after(state, side)
        if last_resort:
            deviations.add('retry_budget_discard', turn=state.turn, side=side, card=proposal.card_number)
        return {'side': side, 'turn': state.turn, 'dispatch': current, 'kind': proposal.kind,
                'purpose': proposal.purpose, 'card': proposal.card_number, 'use': proposal.use,
                'target': proposal.target, 'attempts': attempt + 1,
                'urgency': getattr(candidate, 'urgency', None),
                'favorable_pairs': getattr(candidate, 'favorable_pairs', None),
                # The option an event took (branch and targets), for audits.
                'event_choices': (json.loads(json.dumps(proposal.payload.get('choices', {}), default=str))
                                  if proposal.kind == 'event' else None),
                'formation': ({'kind': proposal.payload.get('kind'), 'origin': proposal.payload.get('origin'),
                               'commander': proposal.payload.get('commander'),
                               'infantry': proposal.payload.get('infantry'),
                               'route': list(proposal.payload.get('route', ()))}
                              if proposal.kind == 'move' else None)}
    raise RulesBlocked('No executable play found within the retry budget', subsystem='autoplay_execution',
                       details={'side': side, 'turn': state.turn})


def _state_progress(state, graph):
    """Per-state 12.1.1/17.3 facts at the end of the game, for analysis."""
    from .state_control import STATE_PARAMETERS, BORDERS as BORDER_STATES
    from .supply import BR_PORTS, COASTAL_GUARDS
    out = {}
    for name, p in STATE_PARAMETERS.items():
        spaces = [n for n, x in state.spaces.items() if x.state == name]
        row = {'threshold': p['threshold'], 'union': sum(state.spaces[n].control == 'USA' for n in spaces),
               'confederate_pcs': sum(state.spaces[n].pc == 'CSA' for n in spaces)}
        if name not in BORDER_STATES:
            row['resources_left'] = sorted(n for n in spaces
                                           if (graph.nodes.get(n, {}).get('properties', {}).get('resource_value') or 0) > 0
                                           and not state.spaces[n].resource_destroyed)
            row['ports_held'] = sorted(n for n in spaces if n in BR_PORTS and (
                state.spaces[n].control == 'CSA' or (COASTAL_GUARDS.get(n) in state.spaces
                                                     and state.spaces[COASTAL_GUARDS[n]].control == 'CSA')))
        out[name] = row
    return out


def _step(state, driver, graph, mode, deviations, plays, snapshot_dir, scenario, seed):
    """Advance one deal, initiative, normal round or phase."""
    if state.phase == 'deal':
        TurnDriver(state).deal()
    elif state.phase == 'initiative':
        _choose_initiative(state, deviations, graph, mode)
    elif state.phase == 'strategy':
        if snapshot_dir is not None and not state.deck.resolving:
            path = os.path.join(snapshot_dir, f'{scenario}_seed_{seed}_t{state.turn:02d}_'
                                f'r{state.strategy_round:02d}_{state.current_side}.json')
            if not os.path.exists(path):
                with open(path, 'w') as fh:
                    json.dump(state.to_dict(), fh)
        if state.deck.resolving:
            raise RulesBlocked('A normal round left an unresolved card', subsystem='autoplay_loop')
        plays.append(play_normal_round(state, graph, mode=mode, deviations=deviations))
    else:
        services = AutoServices(state, graph, mode=mode, deviations=deviations)
        phase_driver = TurnDriver(state)
        _register_phases(services, phase_driver, deviations)
        phase_driver.advance_phase()


def run_game(seed, *, scenario='1861', mode='approximate', graph=None, max_steps=2000, snapshot_dir=None,
             start_state=None):
    """Play one complete unattended bot-versus-bot game, or halt with a reason."""
    from .runner import attach_known_map_properties, input_hashes
    started = time.time()
    graph = graph or MapGraph.load()
    if start_state is None:
        state = new_1861_state(seed, scenario)
        attach_known_map_properties(state, graph)
        initialize_dispatches(state)
    else:
        state = start_state     # resume a saved position (diagnostics only; not a counted game)
    deviations = Deviations()
    plays = []
    halt = None
    classification = 'completed_game'
    driver = TurnDriver(state)
    approximations = _Approximations(deviations, mode == 'approximate')
    approximations.__enter__()
    sw_steps = []
    try:
        for _ in range(max_steps):
            if state.game_over:
                break
            before = (state.turn, state.phase, state.sw['USA']['value'], state.sw['CSA']['value'], len(plays))
            _step(state, driver, graph, mode, deviations, plays, snapshot_dir, scenario, seed)
            after = (state.sw['USA']['value'], state.sw['CSA']['value'])
            if after != before[2:4]:
                step = before[1] if len(plays) == before[4] else \
                    f"{plays[-1]['side']}:{plays[-1]['kind']}:{plays[-1]['purpose']}"
                sw_steps.append({'turn': before[0], 'step': step, 'USA': after[0] - before[2],
                                 'CSA': after[1] - before[3]})
        else:
            classification, halt = 'truncated', {'message': 'step budget exhausted'}
    except RulesBlocked as exc:
        import traceback
        classification, halt = ('unsupported_rule', {**exc.to_dict(), 'traceback': traceback.format_exc()[-2500:]})
    except ScoringAmbiguity as exc:
        # Both 13.2 conditions hold: no precedence ruling. Not an engine
        # failure; the paper packet's declared convention is a draw (Q7).
        classification, halt = ('unscored_simultaneous_13_2',
                                {'message': f'{type(exc).__name__}: {exc}',
                                 'paper_convention': 'draw (docs/WORKING_ASSUMPTIONS.md Q7)'})
    except ValueError as exc:
        import traceback
        classification, halt = ('illegal_transition', {'message': str(exc),
                                                       'traceback': traceback.format_exc()[-2500:]})
    except Exception as exc:  # noqa: BLE001 - every failure is reported, never hidden
        import traceback
        classification, halt = ('engine_error', {'message': f'{type(exc).__name__}: {exc}',
                                                 'traceback': traceback.format_exc()[-2500:]})
    finally:
        approximations.__exit__(None, None, None)
    completed = classification == 'completed_game' and state.game_over
    if classification == 'completed_game' and not completed:
        classification = 'truncated'
    result = state.result or {}
    return {
        'schema': 1, 'autoplay_version': AUTOPLAY_VERSION, 'mode': mode, 'scenario': scenario, 'seed': seed,
        'flags': {k: v for k, v in sorted(os.environ.items()) if k.startswith('FTP_')},
        'classification': classification, 'completed': completed,
        'winner': (result.get('winner') if completed else None),
        'result': result if completed else None,
        'turn_reached': state.turn, 'phase_reached': state.phase,
        'normal_plays': len(plays), 'halt': halt,
        'deviations': deviations.summary(), 'deviation_rows': deviations.rows,
        'final': {'sw': {s: state.sw[s]['value'] for s in ('USA', 'CSA')},
                  'state_control': deepcopy(state.state_control),
                  'state_progress': _state_progress(state, graph),
                  'infantry': {s: state.total_infantry(s) for s in ('USA', 'CSA')}},
        'plays': plays, 'sw_steps': sw_steps, 'sw_causes': _sw_causes(state),
        # Response-window card plays (interrupts, interceptions, battle cards).
        'responses': [{'turn': x.get('turn'), 'side': x.get('side'), 'card': x.get('card'),
                       'action': x.get('action_id')} for x in state.logs if x.get('kind') == 'response'],
        'seconds': round(time.time() - started, 2),
        'final_state_hash': state.canonical_hash(),
        'source_hashes': input_hashes(),
    }
