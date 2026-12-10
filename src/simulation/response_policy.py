"""Executable public-position response policy for actual military callbacks.

This policy declares one numeric interpretation of the paper's qualitative
"acceptable defense": the enemy's conditional capture-and-survival tally must
not exceed36 minus this defender Dispatch's normal attack threshold. It does
not claim that this interpretation has measured strength or exact equivalence
to every discretionary tabletop judgment.

Only public counters, the responding faction's own hand/current Dispatch and
prior public reactions are used. Future route instructions in context['plan']
are never read. Potential land threats use the publicly activated force without
hypothetical pickups, over legal unopposed approach paths. Missing material
rules facts block; no default no-response certificate is fabricated.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
from collections import deque

from .state import RulesBlocked
from .turns import TurnDriver, CARDS
from .controller import policy_view
from .responses import (MoveWindow, ResponseNeed, MoveReactionState, begin_move,
    response_options, choose_response, apply_response, public_hash,
    interception_candidates, attempt_interception, resolve_retreat_choices,
    choose_retreat, attempt_prebattle_retreat, opponent)
from .battle import prepare_land_battle, defending_formation


def _sp(state, side, place):
    s = state.spaces[place]
    return s.infantry[side] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == side)


def _fort(state, side, place):
    s = state.spaces[place]
    return s.fort == side or (s.coastal_fort and s.control == side)


def _status(raw):
    if type(raw) is bool:
        return raw
    raw = raw.to_dict() if hasattr(raw, 'to_dict') else raw
    if isinstance(raw, dict):
        return {'supplied': True, 'out_of_supply': False, 'unknown': None}.get(raw.get('status'))
    return None


def _view_name_key(name, dispatch):
    key = tuple(ord(c) for c in name.casefold()) + (0,)
    return tuple(-x for x in key) if dispatch.get('tie_direction') == 'descending' else key


class ResponsePolicy:
    """Shared land/naval callback; all mutable move facts stay in work.logs.

    loc(work,side,space,excluded_space=None) supplies actual battle/retreat LOC.
    crossing(work,side,origin,destination,edge,formation) returns legal bool or
    unknown. naval_oracle may be an actual bound resolver or factory(work).
    naval_retreat_provider follows responses.resolve_retreat_choices' protocol.
    An after_battle hook must be called after a resolved battle; military.py
    recognizes this bound object's hook. Other adapters can call it explicitly.
    """
    def __init__(self, graph, loc, *, crossing=None, naval_oracle=None,
                 naval_retreat_provider=None, local_connectivity_complete=False,
                 dispatch_provider=None, retreat_terminal_assessment=None,
                 naval_retreat_executor=None):
        self.graph = graph
        self.loc = loc
        self.crossing = crossing
        self.naval_oracle = naval_oracle
        self.naval_retreat_provider = naval_retreat_provider
        self.naval_retreat_executor = naval_retreat_executor
        self.local_connectivity_complete = local_connectivity_complete
        self.dispatch_provider = dispatch_provider
        self.retreat_terminal_assessment = retreat_terminal_assessment

    def _dispatch(self, work, side):
        if self.dispatch_provider is not None:
            dispatch = self.dispatch_provider(work.public_view(side), side)
        else:
            dispatch = policy_view(work, side).get('face_up_dispatch')
        if not isinstance(dispatch, dict) or dispatch.get('side') != side or type(dispatch.get('normal_attack_wins_required')) is not int:
            raise RulesBlocked('Response requires the actual current faction Dispatch', subsystem='response_dispatch')
        return dispatch

    def _naval(self, work):
        source = self.naval_oracle
        if source is None:
            return None
        return source(work) if callable(source) and not hasattr(source, 'naval_control') else source

    def _move_context(self, work, formation, origin, destination, context):
        # Read only public activation facts; never plan.steps or future route.
        plan = context.get('plan') or {}
        card = context.get('activation_card', plan.get('card_number'))
        use = context.get('activation_use', plan.get('activation_use', plan.get('use')))
        if card is None or use is None:
            active = [x for x in work.deck.resolving if x['side'] == formation['side'] and x.get('kind') == 'normal']
            if len(active) != 1:
                raise RulesBlocked('Response callback has no unique actual public activation card', subsystem='response_window')
            card, use = active[0]['card'], active[0]['use']
        matching = [x for x in work.deck.resolving if x['card'] == card and x['side'] == formation['side'] and x['use'] == use]
        if len(matching) != 1:
            raise ValueError('Response callback is not inside its actual resolving card')
        stage = context.get('window', context.get('stage'))
        move_id = context.get('move_id')
        if not move_id:
            raise RulesBlocked('Every response needs its actual activation identity', subsystem='response_window')
        mode = context.get('movement_mode', 'land')
        # The caller's public6.15 type is preserved, not inferred from an Army.
        if plan.get('special_army_naval'):
            mode = 'special_army_naval'
        w = MoveWindow(move_id, formation['side'], stage, mode, card, use,
            formation.get('commander'), context.get('movement_spent', 0), origin, destination,
            deepcopy(formation), None, _fort(work, 'CSA', destination))
        w.validate()
        return w

    def _ledger_key(self, work, window):
        return (work.turn, work.strategy_round, window.actor, window.activation_card, window.move_id)

    def _ledger(self, work, window):
        key = self._ledger_key(work, window)
        for row in reversed(work.logs):
            if row.get('kind') == 'response_move_state' and tuple(row.get('key', ())) == key:
                return MoveReactionState(**deepcopy(row['reaction']))
        return begin_move(window.move_id, window.actor)

    def _save(self, work, window, reaction, decisions):
        work.logs.append({'kind': 'response_move_state', 'key': list(self._ledger_key(work, window)),
                          'reaction': asdict(reaction), 'decisions': deepcopy(decisions)})

    def _complete(self, place):
        value = self.local_connectivity_complete
        return value(place) if callable(value) else value

    def _cross(self, work, side, origin, destination, edge, formation):
        bars = edge.get('blue_bar_at_endpoints', {})
        if any(type(bars.get(p)) is not bool for p in (origin, destination)):
            raise RulesBlocked('Potential response threat crossing is unknown', subsystem='response_crossing')
        if bars[destination] and _fort(work, opponent(side), destination):
            return False
        if side == 'CSA' and any(bars.values()):
            method = self.crossing
            if method is None:
                naval = self._naval(work)
                method = (lambda s, who, a, b, e, f: naval.crossing_allowed(who, a, b, e, f)) if naval is not None and hasattr(naval, 'crossing_allowed') else None
            if method is None:
                raise RulesBlocked('Potential Confederate threat needs actual crossed-bar control', subsystem='response_crossing')
            value = method(work, side, origin, destination, edge, formation)
            if value is None:
                raise RulesBlocked('Potential Confederate crossing remains unknown', subsystem='response_crossing')
            if type(value) is not bool:
                raise TypeError('Crossing provider returns legal bool/unknown')
            return value
        return True

    def _potential_targets(self, work, formation, origin, destination, window, context):
        """Reachable public threats without following the actor's hidden plan."""
        if formation['infantry'] + len(formation['cavalry']) == 0:
            return ()
        if window.movement_mode != 'land':
            # A naval activation publicly names its destination; there are no
            # additional land steps on this activation.
            return ((origin, destination),)
        if window.window in {'entry', 'battle_start'}:
            return ((origin, destination),)
        if not self._complete(origin):
            raise RulesBlocked('Response threat search needs certified local connectivity', subsystem='response_graph')
        maximum = {'ARMY': 6, 'CORPS': 8, 'DIVISION': 5, 'CAVALRY': 10}.get(formation['kind'])
        if maximum is None:
            raise ValueError('Unknown actual active formation')
        remaining = max(0, maximum - window.spent)
        if window.window == 'before_expenditure' and destination != origin:
            # Current next entry is a real announced public step. A stop card
            # acts before it; future unannounced steps are still not examined.
            roots = [(origin, 0)]
        else:
            roots = [(origin, 0)]
        seen = {origin: 0}; queue = deque(roots)
        result = [(origin, origin)] if window.window == 'before_expenditure' and context.get('announced_action') == 'convert' else []
        enemy = opponent(formation['side'])
        while queue:
            place, distance = queue.popleft()
            if distance >= remaining:
                continue
            if not self._complete(place):
                raise RulesBlocked('Potential threat path contains unverified local adjacency', subsystem='response_graph')
            for dest, edge in self.graph.structural_neighbors(place, mode='land', turn=work.turn):
                if edge.get('restrictions') or edge.get('ordinary_strategy_movement') is False:
                    continue
                if not self._cross(work, formation['side'], place, dest, edge, formation):
                    continue
                result.append((place, dest))
                # A battle/fort/capital is a terminal possible encounter in this
                # public search. It never assumes success or postbattle MP.
                blocked = _sp(work, enemy, dest) or _fort(work, enemy, dest) or work.capitals.get(enemy) == dest
                if not blocked and (dest not in seen or seen[dest] > distance + 1):
                    seen[dest] = distance + 1; queue.append((dest, distance + 1))
        return tuple(dict.fromkeys(result))

    def _defender(self, work, side, destination, dispatch):
        generals = [g for g in work.spaces[destination].generals if work.generals[g]['side'] == side and not work.generals[g]['cavalry']]
        commander = None
        if generals:
            rating = max(work.generals[g]['political'] for g in generals)
            commander = min((g for g in generals if work.generals[g]['political'] == rating), key=lambda g: _view_name_key(g, dispatch))
        return defending_formation(work, side, destination, commander=commander)

    def _forecast(self, work, formation, origin, destination, dispatch, *, intercepted=False,
                  responses=(), naval=False, operation_context=None):
        defender_side = opponent(formation['side'])
        defender = self._defender(work, defender_side, destination, dispatch)
        a_sp = formation['infantry'] + len(formation['cavalry'])
        d_sp = defender['infantry'] + len(defender['cavalry'])
        fort = _fort(work, defender_side, destination)
        if not d_sp and (not fort or not naval):
            return {'capture_pairs': 36, 'battle_win_pairs': 36, 'defender_alive_pairs': 0,
                    'rolls': (), 'scope': 'unoccupied target or automatic ungarrisoned land fort capture'}
        if not naval and d_sp and a_sp >= 10 * d_sp and not fort:
            return {'capture_pairs': 36, 'battle_win_pairs': 36, 'defender_alive_pairs': 0,
                    'rolls': (), 'scope': 'actual 10:1 no-fort overrun'}
        # A potential unopposed approach does not move the real board. Supply
        # depends on the approach just reached, so place exactly the public
        # active force in a clone for this mechanical conditional forecast.
        simulation = work
        physical_origin = formation.get('space')
        if physical_origin is None:
            physical_origin = next((n for n, s in work.spaces.items()
                if formation.get('commander') in s.generals), origin)
        force = deepcopy(formation)
        if physical_origin != origin:
            simulation = work.clone()
            from .military import relocate_formation, _mark_transit
            relocate_formation(simulation, force, physical_origin, origin)
            # The force is mid-move at the approach: the generals already
            # there are not its own (5.24), as on the real move.
            _mark_transit(simulation, force, origin)
        force['space'] = origin
        context = {'loc': self.loc, 'intercepted': intercepted, 'responses': tuple(responses),
                   'naval': naval, 'defender': self._defender(simulation, defender_side, destination, dispatch)}
        if naval:
            public = operation_context or {}
            # The played admiral event is public. Its current activation bonus
            # belongs in the conditional forecast just as in actual resolution.
            active = [r for r in work.deck.resolving if r['side'] == formation['side'] and r.get('kind') == 'normal']
            printed_bonus = 2 if any(r['card'] in {57, 58} and r['use'] == 'EC' for r in active) else 0
            declared = public.get('admiral_bonus', (public.get('plan') or {}).get('assault_bonus', printed_bonus))
            if declared != printed_bonus:
                raise RulesBlocked('Current naval response forecast bonus contradicts its actual played card', subsystem='response_admiral_bonus')
            context['admiral_bonus'] = printed_bonus
        from src.combat import UnsupportedEncounter
        try:
            return prepare_land_battle(simulation, force, origin, destination, context).forecast()
        except UnsupportedEncounter as exc:
            if '10:1' not in str(exc):
                raise
            # 5.72: no CRT battle at 10:1 without a fort; the smaller force is
            # eliminated. The forecast reports that outcome with certainty.
            mover = force['infantry'] + len(force['cavalry'])
            defender = _sp(simulation, defender_side, destination)
            mover_wins = mover >= 10 * defender
            return {'overrun': True, 'die_pairs': 36,
                    'capture_pairs': 36 if mover_wins else 0,
                    'battle_win_pairs': 36 if mover_wins else 0,
                    'attacker_alive_pairs': 36 if mover_wins else 0,
                    'defender_alive_pairs': 0 if mover_wins else 36}

    def _need(self, work, formation, origin, destination, window, context, responder, dispatch):
        view = work.public_view(responder)
        flags = {'protects_capital': False, 'saves_army': False, 'protects_objective': False,
                 'prevents_unfavorable_battle': False, 'cuts_army_loc': False}
        own_objective = work.objectives[responder].get('target')
        permitted_enemy_capture = 36 - dispatch['normal_attack_wins_required']
        targets = self._potential_targets(work, formation, origin, destination, window, context)
        targets = sorted(targets, key=lambda p: (p[1] != work.capitals.get(responder),
            work.spaces[p[1]].army is None, p[1] != own_objective, p))
        for approach, target in targets:
            cap = work.capitals.get(responder) == target
            army = work.spaces[target].army
            army = army is not None and work.armies[army]['side'] == responder
            objective = own_objective == target
            occupied = _sp(work, responder, target) > 0
            if cap or army or objective or occupied:
                outcome = self._forecast(work, formation, approach, target, dispatch,
                    naval=window.movement_mode != 'land', operation_context=context)
                can_capture = outcome['capture_pairs'] > 0
                flags['protects_capital'] |= cap and can_capture
                flags['saves_army'] |= army and (can_capture or outcome['defender_alive_pairs'] < 36)
                flags['protects_objective'] |= objective and can_capture
                flags['prevents_unfavorable_battle'] |= occupied and outcome['capture_pairs'] > permitted_enemy_capture
                if any(flags.values()):
                    # Every currently considered option at these windows has
                    # the same cancellation/one-MP effect. A verified material
                    # reason is sufficient; unrelated lower-priority unknowns
                    # must not invent an extra requirement to use that card.
                    break
            # A public unopposed occupation can sever another Army's actual
            # witnessed LOC. No unseen reinforcements or future PC conversion
            # are assumed. Missing negative proof is a material unknown.
            if not occupied and not _fort(work, responder, target):
                for a in work.armies.values():
                    if a['side'] != responder or a['space'] == target:
                        continue
                    before = self.loc(work, responder, a['space'])
                    if _status(before) is not True:
                        continue
                    evidence = before.to_dict() if hasattr(before, 'to_dict') else before
                    if isinstance(evidence, dict) and evidence.get('path') and target not in evidence['path']:
                        continue  # The unchanged positive witness still works.
                    simulation = work.clone(); moved = deepcopy(formation)
                    real_origin = formation.get('space') or origin
                    self._relocate(simulation, moved, real_origin, target)
                    after = _status(self.loc(simulation, responder, a['space']))
                    if after is None:
                        raise RulesBlocked('A possible Army LOC cut needs a complete supply assessment', subsystem='response_loc_threat')
                    flags['cuts_army_loc'] |= after is False
        return ResponseNeed(public_hash(view), **flags,
            source='Declared public-force reachable-threat/conditional-capture convention; no future route or opponent identities')

    def _relocate(self, work, formation, origin, destination):
        from .military import relocate_formation, _final_membership
        from . import battle
        force = deepcopy(formation)
        relocate_formation(work, force, origin, destination)
        transactions = []
        # A retreat into a friendly stack can put it over the 5.29/5.34
        # general limit; the owner sheds the excess as after a battle.
        battle._repair_density(work, destination, force['side'], {})
        force['generals'] = tuple(g for g in force['generals'] if work.generals[g].get('space') == destination)
        if force.get('commander') not in force['generals']:
            force['commander'] = None
        _final_membership(work, force, destination, transactions)
        work.validate()
        return force, transactions

    def _entry(self, work, formation, origin, destination, window, context, reaction, decisions):
        side = opponent(formation['side']); dispatch = self._dispatch(work, side)
        if formation['infantry'] + len(formation['cavalry']) == 0:
            return {'intercepted': False, 'general_alone_not_interceptible': True}
        # All ordinary legal interceptors are evaluated, including at a naval
        # arrival; response cards retain their own printed land windows.
        cards = [None]
        if window.movement_mode == 'land' and not reaction.ordinary_interception_used:
            cards += [o.card_number for o in response_options(work.public_view(side), side, window)
                      if o.action == 'automatic_interception']
        choices = []
        for number in cards:
            offers = interception_candidates(work, self.graph, side, destination,
                reaction_state=reaction, naval_oracle=self._naval(work),
                connectivity_complete=self._complete(destination), card_number=number)
            for offer in offers:
                simulation = work.clone()
                self._relocate(simulation, offer.formation, offer.origin, destination)
                result = self._forecast(simulation, formation, origin, destination, dispatch,
                    intercepted=True, naval=window.movement_mode != 'land', operation_context=context)
                if result.get('overrun'):
                    # An interception that would create a 10:1 encounter has no
                    # CRT battle to resolve (5.72 covers a moving force only).
                    continue
                acceptable = result['capture_pairs'] <= 36 - dispatch['normal_attack_wins_required']
                emergency = work.capitals.get(side) == destination or work.objectives[side].get('target') == destination
                if acceptable or emergency:
                    choices.append((offer, result, acceptable))
        if choices:
            def key(row):
                offer, result, acceptable = row
                # Actual interception probability uses only public defense/cav.
                success = 6 if offer.card_number is not None else max(0, min(6, offer.defense - offer.cavalry_modifier))
                return (not acceptable, result['capture_pairs'], -success,
                        0 if offer.card_number is None else CARDS[offer.card_number]['ops'],
                        _view_name_key(offer.origin, dispatch), repr(offer.formation))
            offer, prospect, acceptable = min(choices, key=key)
            paid = None
            if offer.card_number is not None:
                option = next(o for o in response_options(work.public_view(side), side, window) if o.card_number == offer.card_number)
                paid = apply_response(TurnDriver(work), side, option, window, interception_offer=offer)
            result = attempt_interception(work, offer, reaction, automatic=offer.card_number is not None, paid_response=paid)
            decisions.append({'action': 'interception', 'origin': offer.origin, 'card': offer.card_number,
                'die': result.die, 'success': result.success, 'enemy_capture_pairs': prospect['capture_pairs']})
            if result.success:
                self._relocate(work, offer.formation, offer.origin, destination)
                return {'intercepted': True}
        # An unsuccessful ordinary interception does not preclude evasion.
        if _sp(work, side, destination) and not reaction.successful_interception and not reaction.failed_prebattle_retreat:
            defender = self._defender(work, side, destination, dispatch)
            result = self._forecast(work, formation, origin, destination, dispatch,
                                    naval=window.movement_mode != 'land', operation_context=context)
            if result['capture_pairs'] > 36 - dispatch['normal_attack_wins_required']:
                choices = resolve_retreat_choices(work, self.graph, side, destination, origin,
                    loc=self.loc, naval_oracle=self._naval(work), naval_provider=self.naval_retreat_provider,
                    before_battle=True, connectivity_complete=self._complete(destination))
                selected = choose_retreat(work.public_view(side), choices, dispatch,
                                         terminal_assessment=self.retreat_terminal_assessment)
                retreat = attempt_prebattle_retreat(work, defender, choices, selected, reaction,
                                                    force_key=side + ':' + destination)
                decisions.append({'action': 'retreat_before_battle', 'destination': selected.destination if selected else None,
                                  'success': retreat.success, 'automatic': retreat.automatic, 'die': retreat.die})
                if retreat.success:
                    old_key = side + ':' + destination
                    value = reaction.battles_lost.pop(old_key, None)
                    if selected.naval:
                        executor = self.naval_retreat_executor
                        if executor is None:
                            raise RulesBlocked('Prebattle naval retreat needs its actual displacement service', subsystem='naval_retreat')
                        before_deck = work.deck.to_dict()
                        before_rounds = deepcopy(work.normal_round)
                        before_dice = work.dice_rng_state
                        before_infantry = work.total_infantry(side)
                        before_cavalry = tuple(sorted(c for c, unit in work.cavalry.items() if unit['side'] == side))
                        naval = executor(work, defender, destination, origin, selected)
                        if not isinstance(naval, dict) or naval.get('destination') != selected.destination or defender.get('space') != selected.destination:
                            raise RulesBlocked('Prebattle naval retreat did not displace the actual whole force', subsystem='naval_retreat')
                        if (work.deck.to_dict() != before_deck or work.normal_round != before_rounds
                            or work.dice_rng_state != before_dice or work.total_infantry(side) != before_infantry
                            or tuple(sorted(c for c, unit in work.cavalry.items() if unit['side'] == side)) != before_cavalry
                            or naval.get('card_payments') != 0 or naval.get('normal_plays_added') != 0):
                            raise RulesBlocked('Prebattle naval retreat altered normal resources or rolled an extra die', subsystem='naval_retreat')
                        decisions[-1]['naval_execution'] = deepcopy(naval)
                    else:
                        self._relocate(work, defender, destination, selected.destination)
                    if value is not None:
                        reaction.battles_lost[side + ':' + selected.destination] = value
        return {'intercepted': reaction.successful_interception}

    @staticmethod
    def _roll_signature(forecast):
        return tuple((r['raw_crt_against_attacker'], r['raw_crt_against_defender'],
                      r['battle_winner'], r['occupation'], r['attacker_sp_before_retreat'], r['defender_sp_before_retreat'])
                     for r in forecast['rolls'])

    def _battle_cards(self, work, formation, origin, destination, window, context, decisions):
        effects = list(context.get('responses', ()))
        defender_dispatch = self._dispatch(work, opponent(window.actor))
        # Each faction observes only its own hand; the acting faction announces
        # first, then the defender observes that public play. Repeat while a
        # useful actual card remains. This order is a declared policy convention.
        for side in (window.actor, opponent(window.actor)):
            dispatch = self._dispatch(work, side)
            while True:
                defender = self._defender(work, opponent(window.actor), destination,
                                          self._dispatch(work, opponent(window.actor)))
                w = MoveWindow(window.move_id, window.actor, 'battle_start', window.movement_mode,
                    window.activation_card, window.activation_use, window.commander, window.spent,
                    origin, destination, deepcopy(formation), defender, _fort(work, 'CSA', destination))
                options = response_options(work.public_view(side), side, w)
                if not options:
                    break
                before = self._forecast(work, formation, origin, destination, defender_dispatch,
                    intercepted=context.get('intercepted', False), responses=effects, naval=window.movement_mode != 'land', operation_context=context)
                useful = []
                for option in options:
                    if option.action != 'battle_modifier':
                        continue
                    after = self._forecast(work, formation, origin, destination, defender_dispatch,
                        intercepted=context.get('intercepted', False), responses=effects + [option.effects], naval=window.movement_mode != 'land', operation_context=context)
                    if self._roll_signature(before) != self._roll_signature(after):
                        useful.append(option)
                if not useful:
                    break
                option = min(useful, key=lambda o: (CARDS[o.card_number]['ops'],
                    _view_name_key(CARDS[o.card_number]['title'], dispatch), o.card_number))
                outcome = apply_response(TurnDriver(work), side, option, w)
                effects.append(outcome.battle_effects)
                decisions.append({'action': 'battle_card', 'side': side, 'card': option.card_number})
        return tuple(effects)

    def __call__(self, work, formation, origin, destination, edge, context):
        # A single response window can pay several battle cards. If a later
        # material rule remains unknown, none of those tentative payments or
        # response dice is committed, even before the outer action rolls back.
        pending = work.clone()
        result = self._resolve_window(pending, formation, origin, destination, edge, context)
        pending.validate()
        work.replace_with(pending)
        return result

    def _resolve_window(self, work, formation, origin, destination, edge, context):
        window = self._move_context(work, formation, origin, destination, context)
        reaction = self._ledger(work, window)
        decisions = []
        result = {'implemented': True, 'source_sections': ('4.25', '5.81-5.83', '7.2', '7.6'),
                  'policy_convention': 'Public reachable unopposed threats; acceptable defense enemycapture<=36-ownDispatchthreshold'}
        if window.window in {'activation', 'before_expenditure'}:
            side = opponent(window.actor); dispatch = self._dispatch(work, side)
            options = response_options(work.public_view(side), side, window)
            if window.window == 'before_expenditure' and window.spent == 0:
                # #7 may limit an enemy to one MP, so it does not prevent its
                # first expenditure. The paper policy watches the next window.
                options = tuple(o for o in options if o.card_number != 7)
            if options:
                need = self._need(work, formation, origin, destination, window, context, side, dispatch)
                option = choose_response(work.public_view(side), side, window, dispatch, need)
                if option is not None:
                    outcome = apply_response(TurnDriver(work), side, option, window)
                    result.update(cancelled=outcome.cancelled, movement_limit=outcome.movement_limit)
                    decisions.append({'action': outcome.action, 'side': side, 'card': option.card_number, 'need': asdict(need)})
        elif window.window == 'entry':
            result['battle_context'] = self._entry(work, formation, origin, destination, window, context, reaction, decisions)
        elif window.window == 'battle_start':
            defender = self._defender(work, opponent(window.actor), destination,
                                      self._dispatch(work, opponent(window.actor)))
            ceiling = {f['side']: max((work.generals[g].get('political') or 0 for g in f['generals']), default=0)
                       for f in (formation, defender)}
            work.logs.append({'kind': 'response_battle_commit', 'key': list(self._ledger_key(work, window)),
                              'political_ceiling': ceiling})
            additions = self._battle_cards(work, formation, origin, destination, window, context, decisions)
            existing = tuple(context.get('responses', ()))
            result['battle_context'] = {'intercepted': reaction.successful_interception,
                'responses': additions[len(existing):]}
        self._save(work, window, reaction, decisions)
        result['decisions'] = decisions
        return result

    def after_battle(self, work, result, context):
        rows = [r for r in reversed(work.logs) if r.get('kind') == 'response_move_state']
        if not rows:
            raise RulesBlocked('Resolved battle has no matching reaction ledger', subsystem='response_battle_history')
        row = rows[0]; key = tuple(row['key']); reaction = MoveReactionState(**deepcopy(row['reaction']))
        detail = result.get('details', {})
        winner = detail.get('winner')
        if winner not in {'USA', 'CSA'}:
            raise RulesBlocked('Actual battle result must identify its real winner', subsystem='response_battle_history')
        loser = opponent(winner)
        retreat = detail.get('retreats', {}).get(loser, {})
        destination = retreat.get('destination')
        if destination:
            force = self._defender(work, loser, destination, self._dispatch(work, loser))
            if force['kind'] in {'ARMY', 'CORPS'}:
                commits = [r for r in reversed(work.logs) if r.get('kind') == 'response_battle_commit' and tuple(r.get('key', ())) == key]
                if not commits:
                    raise RulesBlocked('Defeated force lacks its actual prebattle political history', subsystem='response_battle_history')
                p = commits[0]['political_ceiling'][loser]
                reaction.mark_lost_battle(loser + ':' + destination, p)
        reaction.battle_finished()
        work.logs.append({'kind': 'response_move_state', 'key': list(key), 'reaction': asdict(reaction),
                          'decisions': [{'action': 'battle_finished', 'winner': winner}]})
