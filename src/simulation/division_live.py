"""Actual paid land Division moves with the shared response/battle services.

This adapter extends the earlier explicitly unopposed Division kernel. It
never substitutes a quiet-passage certificate for the real response windows.
An ordinary Division carries only its initially selected1-3 infantry, may drop
but never pick up SP, and stops after any actual battle (5.41-5.44).
"""
from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass

from .state import RulesBlocked, WorldState, copy_context
from .turns import CAMPAIGNS, CARDS, CardAuthorization, EffectReceipt, TurnDriver
from .graph import MapGraph
from .division_move import _state_controller
from .military import (MilitaryStep, _as_step, _capture_entry, _checkpoint,
    _crossing, _displace_enemy_generals, _edge, _empty_fort, _enemy,
    _final_membership, _graph_hash, _normal_card_gate,
    _remove_defeated_counterfort, _sp, relocate_formation)


@dataclass(frozen=True)
class DivisionPlan:
    side: str
    card_number: int
    origin: str
    infantry: int
    steps: tuple[MilitaryStep, ...]
    movement_allowance: int
    rail_bonus: bool
    pre_state_hash: str
    reserved_state_hash: str
    graph_hash: str
    activation_use: str = 'OC'
    kind: str = 'DIVISION'

    def formation(self):
        return {'kind': 'DIVISION', 'side': self.side, 'space': self.origin,
                'infantry': self.infantry, 'generals': (), 'cavalry': (),
                'army': None, 'commander': None, 'elite': 0}


def _source_support(state, side, location, infantry):
    """Check the stationary force after this exact Division departs.

    A last-SP Army is a legal5.44 detachment with actual elimination effects.
    Temporary5.34 repair loops are explicit missing scope, not declared illegal.
    """
    space = state.spaces[location]
    if infantry > space.infantry[side]:
        raise ValueError('Division infantry must exist at its current physical space')
    remaining = _sp(state, location, side) - infantry
    generals = [g for g in space.generals if state.generals[g]['side'] == side]
    if space.army is not None:
        army = state.armies[space.army]
        if army['side'] != side:
            raise ValueError('Unresolved enemy Army is present at Division source')
        if remaining == 0:
            return 'eliminate_army'
        invalid = len(generals) > remaining + 3
    else:
        invalid = len(generals) > remaining + 1 or (
            generals and remaining == 0 and not (space.fort == side or space.coastal_fort))
    if invalid:
        raise RulesBlocked('Temporary Division organizational repair requires validation across its full repair loop',
                           subsystem='division_organizational_repair')
    return 'supported'


def _entry_legal(state, side, target):
    space = state.spaces[target]
    if space.control == _enemy(side) and _state_controller(state, space) != side:
        raise ValueError('5.42 forbids Division entry into enemy-controlled space in an enemy or neutral state')


def _division_force(state, formation, location, *, allow_zero=False):
    if (formation.get('kind') != 'DIVISION' or formation.get('side') not in {'USA', 'CSA'}
            or formation.get('generals') or formation.get('cavalry')
            or formation.get('army') is not None or formation.get('commander') is not None
            or formation.get('elite', 0)):
        raise ValueError('A land Division consists only of its actual infantry, without leaders, cavalry or Army')
    count = formation.get('infantry')
    if type(count) is not int or not (0 if allow_zero else 1) <= count <= 3:
        raise ValueError('Moving Division carries1-3 actual infantry')
    if location not in state.spaces or count > state.spaces[location].infantry[formation['side']]:
        raise ValueError('Division force no longer exists at its recorded physical space')
    formation['space'] = location


def prepare_division_move(state: WorldState, graph: MapGraph, side: str,
                          card_number: int, origin: str, infantry: int, steps,
                          *, use: str = 'OC', _campaign=False) -> DivisionPlan:
    """Bind one actual ordinary land Division and exact ordered instructions.

    Instructions are shared MilitaryStep('move',...) and explicit infantry
    drops MilitaryStep('transfer',drop_infantry=N). No pickups, leaders, PC
    conversion, naval movement or additional action is inferred. The separate
    public Campaign adapter requires the actual already-reserved outer EC.
    """
    if use != 'OC':
        raise RulesBlocked('Campaign Division activation needs its actual outer slot/component adapter',
                           subsystem='division_campaign')
    if _campaign:
        state.validate()
        if (side not in {'USA', 'CSA'} or card_number not in CAMPAIGNS
                or state.game_over or state.phase != 'strategy' or state.current_side != side):
            raise ValueError('Campaign Division needs its actual acting faction, phase and Campaign')
        paid = [x for x in state.deck.resolving if x['card'] == card_number
                and x['side'] == side and x['use'] == 'EC' and x['kind'] == 'normal']
        if len(paid) != 1 or len(state.deck.resolving) != 1:
            raise ValueError('Campaign Division needs exactly its actual already-reserved normal outer EC')
    else:
        _normal_card_gate(state, side, card_number)
    if type(infantry) is not int or not 1 <= infantry <= 3:
        raise ValueError('Ordinary land Division moves1-3 infantry')
    if not _campaign and CARDS[card_number]['ops'] < infantry:
        raise ValueError('Actual OC value must cover the initially activated Division SP')
    if origin not in state.spaces or infantry > state.spaces[origin].infantry[side]:
        raise ValueError('Actual source must contain the selected Division infantry')
    if not isinstance(steps, Sequence) or isinstance(steps, (str, bytes)) or not steps:
        raise ValueError('Division needs ordered actual movement/drop instructions')
    steps = tuple(_as_step(s) for s in steps)
    location, count, cost = origin, infantry, 0
    rail_bonus, moved, source_checked = True, False, False
    for step in steps:
        if step.action == 'transfer':
            if (step.pickup_infantry or step.pickup_cavalry or step.drop_cavalry
                    or step.pickup_generals or step.drop_generals or step.drop_infantry < 1):
                raise ValueError('A Division may only drop actual infantry; it cannot pick up SP or carry leaders/cavalry')
            if step.drop_infantry > count:
                raise ValueError('Division cannot drop more infantry than it currently carries')
            count -= step.drop_infantry
            continue
        if step.action != 'move':
            raise ValueError('Division movement cannot place or remove PC markers')
        if count < 1:
            raise ValueError('A Division cannot move after dropping all its SP')
        if step.destination not in state.spaces or step.destination == location:
            raise ValueError('Actual different adjacent Division destination required')
        _edge(graph, state, location, step, side, card_number, 'DIVISION', campaign=_campaign)
        _entry_legal(state, side, step.destination)
        if not source_checked:
            _source_support(state, side, origin, count)
            source_checked = True
        rail_bonus = rail_bonus and step.mode == 'rail' and all(
            state.control_of(p) == side for p in (location, step.destination)) and not _sp(state, step.destination, _enemy(side))
        moved, location, cost = True, step.destination, cost + 1
    if not moved:
        raise ValueError('A Division activation needs actual displacement')
    rail_bonus = bool(rail_bonus)
    allowance = 7 if rail_bonus else 5
    if cost > allowance:
        raise ValueError('Division exceeds5MP, or7 only for an entirely friendly rail move')
    reserved = state.clone()
    if not _campaign:
        reserved.deck.reserve(side, card_number, 'OC', kind='normal')
    return DivisionPlan(side, card_number, origin, infantry, steps, allowance,
                        rail_bonus, state.canonical_hash(), reserved.canonical_hash(), _graph_hash(graph),
                        'EC' if _campaign else 'OC')


def prepare_campaign_division_move(state: WorldState, graph: MapGraph, side: str,
                                   card_number: int, origin: str, infantry: int,
                                   steps) -> DivisionPlan:
    """Bind one Division activation inside its actual reserved Campaign EC.

    The outer Campaign ledger must reserve its activation slot and distinct
    unused infantry components. This preparation grants no card, resource,
    component identity or extra activation and never permits more than3 SP.
    """
    return prepare_division_move(state, graph, side, card_number, origin,
                                 infantry, steps, _campaign=True)


def play_prepared_division_move(driver: TurnDriver, graph: MapGraph,
                               plan: DivisionPlan, loc=None, *, crossing=None,
                               response=None, battle=None, context=None,
                               _effect_only=False) -> EffectReceipt:
    """Execute one paid Division through actual land response/battle windows.

    Dependencies have military.py's exact callback signatures. Missing material
    services block atomically, including card payment and tentative response dice.
    """
    state = driver.state
    if not isinstance(plan, DivisionPlan):
        raise TypeError('Use an actual prepared live DivisionPlan')
    if (plan.activation_use not in {'OC', 'EC'}
            or (plan.activation_use == 'EC') != bool(_effect_only)):
        raise ValueError('Normal Division OC and already-paid Campaign activation use separate adapters')
    if state.canonical_hash() != plan.pre_state_hash or _graph_hash(graph) != plan.graph_hash:
        raise RulesBlocked('Prepared Division plan or map is stale', subsystem='stale_division_action')
    rebuilt = prepare_division_move(state, graph, plan.side, plan.card_number,
                plan.origin, plan.infantry, plan.steps, _campaign=plan.activation_use == 'EC')
    if rebuilt != plan:
        raise RulesBlocked('Division plan/source binding changed', subsystem='stale_division_action')

    def effect(work):
        if work.canonical_hash() != plan.reserved_state_hash:
            raise RulesBlocked('Actual Division reserved payment differs', subsystem='stale_division_action')
        force = plan.formation()
        location, spent, allowance = plan.origin, 0, plan.movement_allowance
        entries, transactions, checks, executed = [], [], [], []
        stopped = None
        reaction = deepcopy((context or {}).get('reaction_state'))

        def window(name, index, destination=None, edge=None, inherited=None):
            nonlocal force, allowance, stopped
            if response is None:
                raise RulesBlocked('Division needs its actual interrupt/interception/retreat response service',
                                   subsystem='division_responses')
            current = {**copy_context(context), **(inherited or {}),
                       'plan': asdict(plan), 'step_index': index, 'window': name,
                       'movement_mode': 'land', 'activation_card': plan.card_number,
                       'activation_use': plan.activation_use, 'movement_spent': spent,
                       'movement_remaining': max(0, allowance - spent),
                       'announced_action': 'activation' if index < 0 else plan.steps[index].action,
                       'move_id': getattr(reaction, 'move_id', None) or (context or {}).get('move_id') or
                                  f'{plan.side}:{work.turn}:{work.normal_round[plan.side]}:{plan.card_number}'}
            if reaction is not None:
                current['reaction_state'] = reaction
            if loc is not None and 'loc' not in current:
                current['loc'] = loc
            target = location if destination is None else destination
            result = response(work, deepcopy(force), location, target, deepcopy(edge), current)
            if not isinstance(result, dict) or result.get('implemented') is not True or not result.get('source_sections'):
                raise RulesBlocked('Division response window lacks an actual implemented source receipt', subsystem='division_responses')
            entries.append({'kind': 'response', 'window': name, 'from': location,
                            'to': target, 'details': deepcopy(result)})
            if result.get('cancelled') or result.get('stop'):
                stopped = 'response_cancelled' if result.get('cancelled') else 'response_stop'
            limit = result.get('movement_limit')
            if limit is not None:
                if type(limit) is not int or limit < 0:
                    raise ValueError('Actual Division movement limit must be nonnegative MP')
                allowance = min(allowance, limit)
                if name != 'activation' and spent >= allowance:
                    stopped = 'response_movement_limit'
            if result.get('formation') is not None:
                replacement = deepcopy(result['formation'])
                _division_force(work, replacement, location)
                if replacement['infantry'] > force['infantry']:
                    raise ValueError('A response cannot give a Division pickups or extra SP')
                force = replacement
            additions = result.get('battle_context', {})
            if not isinstance(additions, dict):
                raise TypeError('Division response battle context must be a mapping')
            for key, value in additions.items():
                if key == 'responses':
                    current[key] = tuple(current.get(key, ())) + tuple(value)
                else:
                    current[key] = value
            return current

        def detach_source():
            support = _source_support(work, plan.side, location, force['infantry'])
            if support == 'eliminate_army':
                from .battle import _remove_army, _track_general
                marker = work.spaces[location].army
                names = tuple(g for g in work.spaces[location].generals if work.generals[g]['side'] == plan.side)
                _remove_army(work, marker, transactions, '5.44 last-SP Division detachment')
                for general in names:
                    _track_general(work, general)
                entries.append({'kind': 'last_sp_army_detachment', 'space': location,
                                'army': marker, 'generals_returning': names})
                _checkpoint(work)

        window('activation', -1)
        for index, step in enumerate(plan.steps):
            if stopped or work.game_over:
                stopped = stopped or 'game_over'
                break
            if step.action == 'transfer':
                if step.drop_infantry > force['infantry']:
                    raise ValueError('Live Division cannot drop absent infantry')
                force['infantry'] -= step.drop_infantry
                executed.append({'index': index, 'action': 'drop', 'space': location,
                                 'infantry_dropped': step.drop_infantry,
                                 'infantry_moving': force['infantry'], 'movement_spent': spent})
                if force['infantry'] == 0:
                    stopped = 'all_sp_dropped'
                continue
            if spent >= allowance:
                stopped = 'movement_limit'
                break
            _division_force(work, force, location)
            edge = _edge(graph, work, location, step, plan.side, plan.card_number,
                         'DIVISION', campaign=plan.activation_use == 'EC')
            target, enemy = step.destination, _enemy(plan.side)
            _entry_legal(work, plan.side, target)
            _crossing(work, graph, force, location, target, edge, crossing, checks)
            if plan.rail_bonus and (step.mode != 'rail' or work.control_of(location) != plan.side
                    or work.control_of(target) != plan.side or _sp(work, target, enemy)):
                raise RulesBlocked('The live position no longer supports this wholly friendly rail Division plan',
                                   subsystem='division_rail_changed')
            window('before_expenditure', index, target, edge)
            if stopped:
                break
            current = window('entry', index, target, edge)
            if stopped:
                break
            _entry_legal(work, plan.side, target)
            _crossing(work, graph, force, location, target, edge, crossing, checks)
            detach_source()
            if work.game_over:
                stopped = 'game_over'
                break
            defending_sp = _sp(work, target, enemy)
            if defending_sp:
                if battle is None:
                    raise RulesBlocked('Actual Division encounter needs the shared complete battle resolver',
                                       subsystem='division_battle')
                current = window('battle_start', index, target, edge, inherited=current)
                if stopped:
                    break
                result = battle(work, deepcopy(force), location, target, current)
                required = {'location', 'surviving_formation', 'continue_allowed', 'entry_consumed', 'details'}
                if not isinstance(result, dict) or not required <= result.keys():
                    raise RulesBlocked('Division battle omitted actual casualties/retreat/occupation consequences',
                                       subsystem='division_battle')
                entries.append({'kind': 'battle', 'details': deepcopy(result['details'])})
                hook = (context or {}).get('after_battle') or getattr(response, 'after_battle', None)
                if hook is not None:
                    hook(work, deepcopy(result), current)
                if reaction is not None:
                    reaction.battle_finished()
                spent += int(bool(result['entry_consumed']))
                location = result['location']
                force = deepcopy(result['surviving_formation'])
                if force is not None:
                    _division_force(work, force, location)
                    if location == target:
                        _remove_defeated_counterfort(work, plan.side, location, transactions, entries)
                        _checkpoint(work)
                        winner = result['details'].get('winner')
                        if work.capitals[enemy] == location and winner not in {'USA', 'CSA'}:
                            raise RulesBlocked('Division capital battle needs its actual formal winner', subsystem='capital_capture')
                        if not work.game_over:
                            _capture_entry(work, force, location, transactions, entries,
                                           formal_battle_winner=winner, battle_occurred=True)
                #5.41 is unconditional: a Division stops after its actual battle,
                #even if a generic battle callback reports continuation possible.
                stopped = 'battle_stop' if force is not None else 'formation_eliminated'
            else:
                _empty_fort(work, force, target, transactions, entries)
                _checkpoint(work)
                _displace_enemy_generals(work, plan.side, target, entries)
                relocate_formation(work, force, location, target)
                location = target
                spent += 1
                if not work.game_over:
                    _capture_entry(work, force, location, transactions, entries)
            _checkpoint(work)
            executed.append({'index': index, 'action': 'move', 'space': location,
                             'movement_spent': spent})
        if force is not None:
            _division_force(work, force, location, allow_zero=True)
            _final_membership(work, force, location, transactions)
        work.validate()
        return EffectReceipt(f'land-division-{plan.origin}-{location}',
            ('4.1A', '4.25') + (('4.31',) if plan.activation_use == 'EC' else ()) +
            ('5.11-5.15', '5.29', '5.34', '5.41-5.44',
             '5.7-5.9', '6.24-6.26', '6.81', '11.22', '12.7'),
            details={'plan': asdict(plan), 'endpoint': location, 'formation': deepcopy(force),
                     'movement_spent': spent, 'movement_allowance': allowance,
                     'stopped': stopped, 'steps_executed': executed, 'entries': entries,
                     'sw_transactions': transactions, 'crossing_checks': checks,
                     'scope': ('Actual already-paid Campaign land Division' if plan.activation_use == 'EC'
                               else 'Actual ordinary land Division') +
                              ' with shared responses and battle; not a complete game'})

    if _effect_only:
        return effect(state)
    return driver.play_normal(plan.side, plan.card_number, 'OC', effect,
        authorization=CardAuthorization(minimum_ops=plan.infantry, source_sections=('4.1A', '5.41')))


def execute_prepared_division_activation(state: WorldState, graph: MapGraph,
                                         plan: DivisionPlan, loc=None, *,
                                         crossing=None, response=None,
                                         battle=None, context=None) -> EffectReceipt:
    """Atomically execute a prepared Campaign Division without another payment.

    The caller owns the real reserved Campaign ledger slot/components and must
    report exact infantry relocation/loss/drop token consequences. The receipt
    retains ordered original step indices for that tracking. Unknown services
    roll back this entire activation, including response cards and dice.
    """
    if not isinstance(plan, DivisionPlan) or plan.activation_use != 'EC':
        raise ValueError('Use an actual prepared Campaign Division activation')
    work = state.clone()
    receipt = play_prepared_division_move(TurnDriver(work), graph, plan, loc,
        crossing=crossing, response=response, battle=battle, context=context,
        _effect_only=True)
    work.validate()
    state.replace_with(work)
    return receipt
