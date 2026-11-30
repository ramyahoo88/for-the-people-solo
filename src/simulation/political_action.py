"""Atomic normal OC political placements, a bounded simulation action adapter.

Only explicit targets are converted. This is not the all-board11.1 phase, an EC
executor, a candidate generator or a complete-game runner. The initial scope
requires exactly the card's OC count: using fewer is left RulesBlocked pending
source confirmation, rather than declared illegal. Actual supplied-infantry or
neutral-Border eligibility is checked sequentially on the uncommitted live clone.
"""
from __future__ import annotations

from copy import deepcopy
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Callable

from .state import WorldState, RulesBlocked, SIDES
from .turns import CARDS, CardAuthorization, EffectReceipt, TurnDriver
from .supply import SupplyResult
from .phases import COASTAL_PORTS, _capture_coastal, _checkpoint, _resource_value, _sw

BORDER_STATES = frozenset({'Missouri', 'Kentucky', 'West Virginia'})
KNOWN_WEAPONS = frozenset({'ironclad', 'virginia', 'tennessee', 'arkansas',
                           'torpedo', 'torpedoes', 'hunley', 'submarine'})


@dataclass(frozen=True)
class PoliticalOCPlan:
    side: str
    card_number: int
    targets: tuple[str, ...]
    ops: int
    pre_state_hash: str
    reserved_state_hash: str
    card_face_sha256: str


def _capital_gate(state: WorldState, side: str):
    # In a legal normal Strategy sequence a displaced government remains in its
    # holding box until the Political Control Phase; there is no early relocation.
    name = state.capitals[side]
    if name is None:
        raise ValueError('11.3B forbids OC political placement after capital capture this turn')
    if name not in state.spaces:
        raise RulesBlocked('Actual capital location is missing', subsystem='capital_state')
    space = state.spaces[name]
    enemy = 'CSA' if side == 'USA' else 'USA'
    if space.control != side or space.infantry[enemy] or any(
            state.cavalry[c]['side'] == enemy for c in space.cavalry):
        raise RulesBlocked('Previous capital capture/flight is unresolved', subsystem='capital_state')


def prepare_political_oc(state: WorldState, side: str, card_number: int,
                         targets) -> PoliticalOCPlan:
    """Bind an explicit target sequence to the actual pre-payment state.

    Do not cache LOC here: earlier placements may make the next target supplied.
    This plan contains private engine hashes, not opposing identities for policy.
    """
    state.validate()
    if side not in SIDES:
        raise ValueError('Actual faction must be USA or CSA')
    if state.game_over or state.phase != 'strategy' or state.current_side != side or state.deck.resolving:
        raise ValueError('OC political placement needs its actual normal Strategy round')
    if card_number not in CARDS or card_number not in state.hands[side]:
        raise ValueError('Actual OC payment must be in the acting faction hand')
    if side == 'USA' and card_number == 14:
        raise RulesBlocked('Union Red River OC needs its printed consequence handler', subsystem='red_river')
    if isinstance(targets, (str, bytes)) or not isinstance(targets, Sequence):
        raise ValueError('Targets must be an ordered sequence of actual space names; sets and mappings are unsupported')
    targets = tuple(targets)
    if not targets or any(not isinstance(n, str) or n not in state.spaces for n in targets):
        raise ValueError('At least one named actual target is required')
    if len(targets) != len(set(targets)):
        raise ValueError('A space cannot receive multiple PC placements from the same OC')
    ops = CARDS[card_number]['ops']
    if len(targets) > ops:
        raise ValueError('Too many political placements for the actual OC')
    if len(targets) < ops:
        raise RulesBlocked('Fewer-than-OC-value political spending awaits source confirmation',
                           subsystem='partial_pc_spending', details={'ops': ops, 'targets': len(targets)})
    _capital_gate(state, side)
    reserved = state.clone()
    reserved.deck.reserve(side, card_number, 'OC', kind='normal')
    return PoliticalOCPlan(side, card_number, targets, ops, state.canonical_hash(),
                           reserved.canonical_hash(), CARDS[card_number]['image_sha256'])


def _pure(provider, state, *args, subsystem):
    before = state.canonical_hash()
    result = provider(state, *args)
    if state.canonical_hash() != before:
        raise RulesBlocked('A rules query mutated the uncommitted game state', subsystem=subsystem)
    return result


def _supplied(loc, state, side, name, checks):
    if loc is None:
        raise RulesBlocked('Infantry PC eligibility needs an actual LOC query', subsystem='supply')
    result = _pure(loc, state, side, name, subsystem='supply_query')
    if not isinstance(result, SupplyResult):
        raise RulesBlocked('LOC callback must return an explicit SupplyResult, not assume all forces supplied',
                           subsystem='supply', details={'space': name})
    checks.append({'side': side, 'space': name, 'result': result.to_dict()})
    if result.status == 'unknown':
        raise RulesBlocked('Target infantry LOC remains unknown', subsystem='supply', details={'space': name})
    if result.status == 'out_of_supply':
        raise ValueError('11.3A infantry at the target is out of supply')
    if result.status != 'supplied':
        raise ValueError('Unknown SupplyResult status')
    if not result.path or result.path[0] != name or result.source != result.path[-1] or any(
            n not in state.spaces for n in result.path):
        raise RulesBlocked('Positive LOC result has no matching actual path/source witness', subsystem='supply')


def _enemy_components(state, space, enemy):
    if space.infantry[enemy] or any(state.cavalry[c]['side'] == enemy for c in space.cavalry):
        return True
    return False


def _remove_weapons(state, name, removals):
    space = state.spaces[name]
    for kind, owner in list(space.naval_weapons.items()):
        normalized = str(kind).lower().replace('_', ' ').replace('css ', '')
        if normalized not in KNOWN_WEAPONS or owner != 'CSA':
            raise RulesBlocked('Naval weapon identity/owner needs its actual capture consequence',
                               subsystem='naval_weapon_capture', details={'space': name, 'weapon': kind, 'owner': owner})
        removals.append({'space': name, 'weapon': kind, 'side': owner, 'rule': '6.7'})
        del space.naval_weapons[kind]


def play_prepared_political_oc(driver: TurnDriver, plan: PoliticalOCPlan, loc: Callable | None,
                               *, resource_values=None, resource_victory_status=None) -> EffectReceipt:
    """Spend one real normal OC and atomically apply only the ordered targets.

    LOC callbacks receive the currently changed clone, never the previous board.
    Unknown source facts/consequences block the whole OC without spending a card.
    """
    state = driver.state
    state.validate()
    if not isinstance(plan, PoliticalOCPlan):
        raise TypeError('Use an actual prepared PoliticalOCPlan')
    if state.canonical_hash() != plan.pre_state_hash:
        raise RulesBlocked('Prepared political action is stale', subsystem='stale_political_action')
    # Rebuild to reject manually altered cardinality/card/source bindings too.
    rebound = prepare_political_oc(state, plan.side, plan.card_number, plan.targets)
    if rebound != plan:
        raise RulesBlocked('Prepared political action no longer matches its source/payment', subsystem='stale_political_action')
    if state.scenario == 'campaign' and state.sw['CSA']['value'] <= 0:
        raise RulesBlocked('An existing instant Campaign ending must be adjudicated first', subsystem='victory_checkpoint')

    def effect(work):
        if work.canonical_hash() != plan.reserved_state_hash:
            raise RulesBlocked('Political action reservation state changed', subsystem='stale_political_action')
        _capital_gate(work, plan.side)
        side, enemy = plan.side, 'CSA' if plan.side == 'USA' else 'USA'
        checks, conversions, resources, captures, transactions, weapons = [], [], [], [], [], []
        for target_index, name in enumerate(plan.targets):
            space = work.spaces[name]
            before_control = space.control
            if _enemy_components(work, space, enemy):
                raise ValueError('11.3A target contains enemy SPs')
            if space.pc == side or space.control == side:
                raise RulesBlocked('Redundant already-controlled target is outside this useful-placement adapter',
                                   subsystem='redundant_pc_target', details={'space': name})
            if work.capitals.get(enemy) == name:
                raise RulesBlocked('Prior occupied-capital flight has unresolved effects', subsystem='capital_capture')
            if space.coastal_fort and side != 'USA' and name != 'Fort Monroe':
                # 6.82: once lost, a coastal fort can be regained by the
                # Confederacy only at Fort Monroe or with Galveston (#115).
                raise ValueError('6.82: the Confederacy cannot regain this coastal fort by political placement')
            if any(work.generals[g]['side'] == enemy for g in space.generals):
                raise RulesBlocked('Prior enemy-general retreat/removal remains unresolved', subsystem='general_capture')
            if space.fort is not None and space.fort != side:
                raise RulesBlocked('Prior counter-fort capture/removal/SW is unresolved', subsystem='fort_capture')
            neutral_border = (space.state in BORDER_STATES and space.pc is None and
                              space.control is None and space.fort is None and not space.coastal_fort)
            if neutral_border:
                eligibility = 'neutral_border_11.3A'
            elif space.infantry[side] > 0:
                _supplied(loc, work, side, name, checks)
                eligibility = 'own_supplied_infantry_11.3A'
            else:
                raise ValueError('11.3A requires supplied infantry or a genuinely neutral Border space; cavalry is not infantry')
            provider = None
            if resource_values is not None:
                provider = lambda current, target: _pure(resource_values, current, target, subsystem='resource_query')
            value = _resource_value(work, name, provider) if side == 'USA' else 0
            if space.coastal_fort:
                _capture_coastal(work, name, side, transactions, captures)
            else:
                space.pc = None if space.home_side == side else side
            conversions.append({'space': name, 'side': side, 'eligibility': eligibility,
                                'before_control': before_control, 'after_control': space.control})
            if side == 'USA':
                _remove_weapons(work, name, weapons)
                if value and not space.resource_destroyed:
                    space.resource_value = value
                    space.resource_destroyed = True
                    if name not in work.destroyed_resources:
                        work.destroyed_resources.append(name)
                    resources.append({'space': name, 'value': value})
                    _sw(work, 'USA', value, 'destroy ' + name, transactions)
                    _sw(work, 'CSA', -value, 'destroy ' + name, transactions)
                for fort, port in COASTAL_PORTS.items():
                    if port != name:
                        continue
                    if fort not in work.spaces:
                        raise RulesBlocked('Associated coastal-fort state is missing', subsystem='coastal_capture')
                    f = work.spaces[fort]
                    total = sum(f.infantry.values()) + sum(work.cavalry[c]['sp'] for c in f.cavalry)
                    if f.control == 'CSA' and total == 0:
                        if work.scenario == 'campaign' and work.sw['CSA']['value'] <= 0:
                            raise RulesBlocked('Instant17.21 precedes unresolved associated-fort capture effects', subsystem='mid_operation_victory')
                        if f.generals:
                            raise RulesBlocked('Associated empty fort has unhandled generals', subsystem='coastal_capture')
                        _capture_coastal(work, fort, 'USA', transactions, captures)
                        _remove_weapons(work, fort, weapons)
            if work.scenario == 'campaign' and work.sw['CSA']['value'] <= 0 and target_index + 1 < len(plan.targets):
                raise RulesBlocked('Instant17.21 precedes later selected PC placements', subsystem='mid_operation_victory')
        victory_provider = None
        if resource_victory_status is not None:
            victory_provider = lambda current: _pure(resource_victory_status, current, subsystem='victory_query')
        _checkpoint(work, 'after_effect', resource_victory_status=victory_provider)
        if work.game_over and work.result and work.result.get('rule') == '17.21':
            work.result['reason'] = 'Confederate SW is at or below zero after the completed normal OC political operation'
        return EffectReceipt('normal-oc-political-placement',
            ('4.1F', '11.3A-C', '8.1', '6.7', '6.84', '12.2', '12.4', '12.11', '17.21'),
            details={'adapter': 'explicit_normal_oc_pc_v1', 'targets': list(plan.targets),
                     'ops': plan.ops, 'conversions': conversions, 'resources_destroyed': resources,
                     'coastal_captures': captures, 'weapons_removed': weapons,
                     'sw_transactions': transactions, 'supply_checks': checks,
                     'terminal_result': deepcopy(work.result) if work.game_over else None,
                     'scope': 'One paid exact-OPS normal political operation; no EC, movement, full legal-menu or complete-game claim'})

    return driver.play_normal(plan.side, plan.card_number, 'OC', effect,
        authorization=CardAuthorization(minimum_ops=plan.ops, source_sections=('4.1F', '11.3')))


def play_political_oc(driver: TurnDriver, side: str, card_number: int, targets,
                      loc: Callable | None = None, *, resource_values=None,
                      resource_victory_status=None) -> EffectReceipt:
    plan = prepare_political_oc(driver.state, side, card_number, targets)
    return play_prepared_political_oc(driver, plan, loc,
        resource_values=resource_values, resource_victory_status=resource_victory_status)
