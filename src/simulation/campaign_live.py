"""Live selected Campaigns using actual effects and component identities.

This facade is selected-action orchestration, not the full paper policy or a
Campaign action enumerator. It grants one real outer EC, then asks again from
the actual own-public position after each completed/cancelled activation.
Infantry tokens label existing indistinguishable SPs for audit only.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict

from .campaign import CampaignActivation, CampaignActivationResult, CampaignLedger, CampaignStop
from .controller import policy_view
from .military import (
    MilitaryPlan, MilitaryStep, prepare_campaign_military_move,
    execute_prepared_military_activation,
)
from .responses import public_hash
from .state import RulesBlocked, WorldState
from .turns import CAMPAIGNS, CardAuthorization, EffectReceipt, TurnDriver


PAYLOAD_FIELDS = frozenset({
    'kind', 'commander', 'infantry', 'steps', 'cavalry', 'companions',
    'army', 'second_in_command', 'elite', 'origin', 'activation_id',
    'movement_mode', 'special_army_naval', 'side', 'card_number', 'use',
    'destination', 'general', 'path',
})


def _blocked(message, subsystem, **details):
    raise RulesBlocked(message, subsystem=subsystem, details=details)


def _prepare_choice(work, graph, side, card_number, raw, ledger):
    if raw is None:
        _blocked('An unused Campaign slot needs an actual selected move or a verified no-move procedure',
                 'campaign_policy', slots_remaining=ledger.slots_remaining)
    if not isinstance(raw, Mapping):
        _blocked('Campaign selector must return an actual military payload',
                 'campaign_selection_payload')
    raw = deepcopy(dict(raw))
    unknown = set(raw) - PAYLOAD_FIELDS
    if unknown:
        _blocked('Campaign selection contains an unhandled branch or field',
                 'campaign_selection_payload', fields=sorted(unknown))
    kind = raw.get('kind')
    kind = kind.upper() if isinstance(kind, str) else kind
    mode = raw.get('movement_mode', 'naval' if kind == 'NAVAL' else 'land')
    special = bool(raw.get('special_army_naval')) or mode == 'special_army_naval'
    if not special and mode == 'naval' and (kind == 'ARMY' or raw.get('army')):
        raise ValueError('An Army moves by sea only as a 6.15 special Army naval move')
    if special:
        if side != 'USA' or kind not in {None, 'ARMY'} or not {'army', 'destination'} <= raw.keys():
            raise ValueError('A 6.15 move names the Union Army and its destination port')
        if raw.get('steps') or raw.get('companions') or raw.get('second_in_command'):
            raise ValueError('A 6.15 Army naval move carries no land instructions')
        from .naval_actions import prepare_special_army_naval_move
        plan = prepare_special_army_naval_move(work, graph, card_number, raw['army'], raw['destination'],
                                               raw.get('infantry'), path=raw.get('path'))
        if 'origin' in raw and raw['origin'] != plan.origin:
            raise ValueError('Campaign origin annotation differs from its actual force')
        available = ledger.available_infantry(plan.origin)
        if len(available) < plan.infantry:
            _blocked('Selected Campaign force would reuse infantry already moved or cancelled',
                     'campaign_used_components', origin=plan.origin,
                     requested=plan.infantry, unused_available=len(available))
        activation_id = raw.get('activation_id',
            f'campaign-{card_number}:{work.turn}:{work.strategy_round}:slot-{ledger.slots_used + 1}')
        formation = {**plan.formation(), 'origin': plan.origin}
        activation = CampaignActivation(activation_id, formation, tuple(available[:plan.infantry]),
                                        movement_mode='special_army_naval', special_army_naval=True,
                                        payload={'adapter': 'NAVAL', 'branch': plan.branch})
        return activation, plan, 'NAVAL'
    if mode not in {'land', 'naval'}:
        _blocked('Unknown Campaign movement branch', 'campaign_movement_branch', movement_mode=mode)
    for field, expected in (('side', side), ('card_number', card_number), ('use', 'EC')):
        if field in raw and raw[field] != expected:
            raise ValueError('Campaign payload cannot change its actual outer ' + field)
    if kind == 'NAVAL' and mode != 'naval':
        raise ValueError('NAVAL selection cannot name land movement')
    if mode == 'naval':
        required = {'origin', 'destination', 'infantry'}
        if not required <= raw.keys():
            _blocked('Naval Campaign selection lacks its actual route/payload',
                     'campaign_naval', missing=sorted(required - raw.keys()))
        if raw.get('steps') or raw.get('companions') or raw.get('second_in_command') or raw.get('elite', 0):
            raise ValueError('Ordinary naval Campaign cannot silently carry land instructions or Army components')
        general = raw.get('general', raw.get('commander'))
        if raw.get('general') is not None and raw.get('commander') not in {None, general}:
            raise ValueError('Naval general and commander annotations differ')
        cav = raw.get('cavalry')
        if isinstance(cav, (tuple, list)):
            if len(cav) > 1:
                _blocked('Ordinary naval Campaign payload needs its supported single-general/brigade branch',
                         'campaign_naval')
            cav = cav[0] if cav else None
        if kind == 'CORPS' and general is None:
            raise ValueError('A named naval Corps must carry its actual general')
        if kind == 'CAVALRY' and (cav is None or raw['infantry'] != 0):
            raise ValueError('Named naval cavalry must carry its actual indivisible Brigade')
        from . import naval_actions
        prepare = getattr(naval_actions, 'prepare_campaign_naval_move', None)
        if not callable(prepare):
            _blocked('Selected naval Campaign has no current actual adapter', 'campaign_naval')
        plan = prepare(work, graph, side, card_number, raw['origin'], raw['destination'],
            raw['infantry'], general=general, cavalry=cav, path=raw.get('path'))
        adapter = 'NAVAL'
    elif kind == 'DIVISION':
        required = {'origin', 'infantry', 'steps'}
        if not required <= raw.keys():
            _blocked('Division Campaign selection lacks its actual instructions',
                     'campaign_division', missing=sorted(required - raw.keys()))
        if any(raw.get(key) for key in ('commander','general','cavalry','companions',
                                       'army','second_in_command','elite','path','destination')):
            raise ValueError('Land Division cannot silently carry leaders/cavalry/Army or naval instructions')
        from . import division_live
        prepare = getattr(division_live, 'prepare_campaign_division_move', None)
        if not callable(prepare):
            _blocked('Selected Division Campaign has no current actual adapter', 'campaign_division')
        plan = prepare(work, graph, side, card_number, raw['origin'], raw['infantry'], raw['steps'])
        adapter = 'DIVISION'
    elif kind in {'ARMY', 'CORPS', 'CAVALRY'}:
        required = {'commander', 'infantry', 'steps'}
        if not required <= raw.keys():
            _blocked('Campaign selection lacks actual military instructions',
                     'campaign_selection_payload', missing=sorted(required - raw.keys()))
        if any(raw.get(key) is not None for key in ('general','path','destination')):
            raise ValueError('Land formation uses exact ordered steps, not ignored naval instructions')
        if kind == 'CORPS' and raw['infantry'] == 0 and not raw.get('cavalry'):
            _blocked('A general-only Campaign start needs its separately verified component/organization procedure',
                     'campaign_general_only')
        choices = {key: raw[key] for key in (
            'commander', 'infantry', 'steps', 'cavalry', 'companions',
            'army', 'second_in_command', 'elite') if key in raw}
        plan = prepare_campaign_military_move(work, graph, side, card_number, kind=kind, **choices)
        adapter = 'MILITARY'
    else:
        _blocked('Unsupported selected Campaign formation', 'campaign_formation', kind=kind)
    if 'origin' in raw and raw['origin'] != plan.origin:
        raise ValueError('Campaign origin annotation differs from its actual force')
    available = ledger.available_infantry(plan.origin)
    if len(available) < plan.infantry:
        _blocked('Selected Campaign force would reuse infantry already moved or cancelled',
                 'campaign_used_components', origin=plan.origin,
                 requested=plan.infantry, unused_available=len(available))
    activation_id = raw.get('activation_id',
        f'campaign-{card_number}:{work.turn}:{work.strategy_round}:slot-{ledger.slots_used + 1}')
    if not isinstance(activation_id, str) or not activation_id:
        raise ValueError('Campaign activation_id must be a nonempty actual move identity')
    formation = {**plan.formation(), 'origin': plan.origin}
    activation = CampaignActivation(activation_id, formation,
        tuple(available[:plan.infantry]), movement_mode=mode, payload={'adapter': adapter})
    return activation, plan, adapter


class _InfantryConsequences:
    """Protect every nonactive token while assigning active indistinguishable SPs.

    Nonactive means both unused pieces and pieces used by an earlier slot.
    Their locations cannot be changed to repair this activation's accounting.
    Active tokens are all already used, so deterministic relabelling among
    actual active survivors/drops cannot grant an extra usable infantry SP.
    """

    def __init__(self, ledger, activation):
        self.ledger = ledger
        self.activation = activation
        self.tokens = list(activation.infantry_tokens)
        self.pickups = []
        self.converted = Counter()

    def _residual(self, work):
        # 5.24 (ruling 5): Brigade SP converted to infantry by a merger in
        # this activation are active SP at the merger space.
        for token in self.ledger.absorb_conversions(work):
            self.tokens.append(token)
            self.converted[self.ledger.infantry_positions[token]] += 1
        active = set(self.tokens)
        background = Counter(location for token, location in self.ledger.infantry_positions.items()
                             if token not in active and location is not None)
        residual = {}
        for place, space in work.spaces.items():
            count = space.infantry[self.ledger.side] - background[place]
            if count < 0:
                _blocked('Actual operation has lost or moved a nonactive Campaign infantry component',
                         'campaign_infantry_consequences', space=place,
                         actual=space.infantry[self.ledger.side],
                         protected_nonactive=background[place])
            if count:
                residual[place] = count
        if sum(residual.values()) > len(self.tokens):
            _blocked('Actual operation has more active infantry than its real activated/picked components',
                     'campaign_infantry_consequences',
                     active_tokens=len(self.tokens), actual_active=sum(residual.values()))
        return residual

    def pickup(self, work, formation, location, step):
        self._residual(work)
        fresh = self.ledger.available_infantry(location)
        if step.pickup_infantry > len(fresh):
            _blocked('Campaign pickup would reuse a previously activated infantry component',
                     'campaign_used_components', space=location,
                     requested=step.pickup_infantry, unused_available=len(fresh))
        tokens = tuple(fresh[:step.pickup_infantry])
        linked_generals = tuple(work.cavalry[c]['general'] for c in step.pickup_cavalry
                                if c in work.cavalry)
        generals = tuple(dict.fromkeys(tuple(step.pickup_generals) + linked_generals))
        self.ledger.claim_pickup(work, self.activation.id, location,
            infantry_tokens=tokens, generals=generals, cavalry=step.pickup_cavalry)
        self.tokens.extend(tokens)
        self.pickups.append({'space': location, 'infantry_tokens': tokens,
                             'generals': generals, 'cavalry': tuple(step.pickup_cavalry)})

    def result(self, work, plan, receipt: EffectReceipt):
        details = receipt.details
        if not all(key in details for key in ('endpoint', 'formation', 'stopped', 'steps_executed')):
            _blocked('Campaign military receipt omits actual force/route consequences',
                     'campaign_infantry_consequences')
        cancelled = details['stopped'] == 'response_cancelled'
        if cancelled:
            if self.pickups:
                _blocked('A cancelled activation unexpectedly reached and claimed a pickup',
                         'campaign_cancelled_consequences')
            self.ledger.assert_infantry_positions(work)
            return CampaignActivationResult(receipt, cancelled=True)
        residual = self._residual(work)
        endpoint = details['endpoint']
        force = details['formation']
        if (force is not None and endpoint not in work.spaces) or (force is None and endpoint is not None):
            _blocked('Campaign endpoint does not match its actual surviving or eliminated force',
                     'campaign_infantry_consequences')
        carried = 0 if force is None else force.get('infantry')
        if type(carried) is not int or carried < 0:
            _blocked('Campaign receipt has no actual surviving infantry count',
                     'campaign_infantry_consequences')
        drops = Counter()
        for row in details['steps_executed']:
            if row.get('action') not in {'transfer', 'drop'}:
                continue
            index, place = row.get('index'), row.get('space')
            instructions = getattr(plan, 'steps', ())
            if type(index) is not int or not 0 <= index < len(instructions) or place not in work.spaces:
                _blocked('Actual transfer receipt lacks its source-bound instruction',
                         'campaign_infantry_consequences')
            step = instructions[index]
            if step.action != 'transfer':
                _blocked('Actual transfer receipt differs from its selected instruction',
                         'campaign_infantry_consequences')
            if row['action'] == 'drop' and row.get('infantry_dropped') != step.drop_infantry:
                _blocked('Actual Division drop differs from its selected infantry quantity',
                         'campaign_infantry_consequences')
            drops[place] += step.drop_infantry
        for place in set(residual) | ({endpoint} if endpoint is not None else set()):
            count = residual.get(place, 0)
            minimum = carried if place == endpoint else 0
            maximum = minimum + drops[place] + self.converted[place]
            if not minimum <= count <= maximum:
                _blocked('Active infantry positions are not explained by the actual carried force and executed drops',
                         'campaign_infantry_consequences', space=place, actual_active=count,
                         minimum=minimum, maximum=maximum)
        survivors = [place for place in sorted(residual)
                     for _ in range(residual[place])]
        tokens = sorted(self.tokens)
        updates = tuple((token, survivors[index] if index < len(survivors) else None)
                        for index, token in enumerate(tokens))
        return CampaignActivationResult(receipt, infantry_updates=updates)


def play_campaign_land(driver: TurnDriver, graph, side: str, card_number: int,
                       select_activation, loc=None, *, crossing=None,
                       response=None, battle=None, context=None) -> EffectReceipt:
    """Execute selected actual land/ordinary naval activations on one Campaign EC.

    select_activation(fresh_own_policy_view, ledger_dict) returns a plain normal
    military payload, not a precomputed second plan. Views include the actual
    current face-up Dispatch when initialized, never its future order, opposing
    Strategy identities or RNG. No extra Dispatch/Strategy card is drawn here.

    The historical callable name is retained for root integration. Dependencies
    match the actual military/Division/naval adapters. Special Army naval,
    general-only/unknown selections remain named stops. None is no invented pass.
    """
    if card_number not in CAMPAIGNS:
        raise ValueError('Use an actual Major or Minor Campaign card')
    if not callable(select_activation):
        _blocked('Campaign needs an actual adaptive activation selector', 'campaign_policy')
    if context is not None and not isinstance(context, Mapping):
        raise TypeError('Campaign context must be a mapping')
    if 'campaign_pickup' in (context or {}) or 'reaction_state' in (context or {}):
        raise ValueError('Campaign facade owns its exact pickup and per-activation reaction ledgers')

    def effect(work: WorldState):
        ledger = CampaignLedger(work, side, card_number)
        resolved, selections = [], []
        optional_stop = None
        while ledger.slots_remaining and not work.game_over:
            view = policy_view(work, side)
            before_selection = work.canonical_hash()
            raw = select_activation(deepcopy(view), deepcopy(ledger.to_dict()))
            if work.canonical_hash() != before_selection:
                _blocked('Campaign selector changed live state instead of returning its public choice',
                         'campaign_selector_mutation')
            stop = raw if isinstance(raw, CampaignStop) else None
            if isinstance(raw, Mapping) and 'stop' in raw:
                if raw.get('stop') is not True or set(raw) != {'stop', 'reason'}:
                    _blocked('Optional stop needs an explicit stop:true and reason, without another action',
                             'campaign_selection_payload')
                stop = CampaignStop(raw['reason'])
            if stop is not None:
                stop.validate(card_number)
                optional_stop = {'reason': stop.reason, 'slots_unused': ledger.slots_remaining,
                    'completed_activations': len(ledger.activations),
                    'own_public_view_hash': public_hash(view),
                    'authority': 'actual Campaign card face: conduct up to'}
                break
            activation, plan, adapter = _prepare_choice(work, graph, side, card_number, raw, ledger)
            reaction = ledger.reserve_activation(work, activation)
            tracker = _InfantryConsequences(ledger, activation)
            runtime = dict(context or {})
            runtime.update(reaction_state=reaction, campaign_pickup=tracker.pickup)
            if adapter == 'MILITARY':
                receipt = execute_prepared_military_activation(work, graph, plan, loc,
                    crossing=crossing, response=response, battle=battle, context=runtime)
            elif adapter == 'DIVISION':
                from .division_live import execute_prepared_division_activation
                receipt = execute_prepared_division_activation(work, graph, plan, loc,
                    crossing=crossing, response=response, battle=battle, context=runtime)
            else:
                from .naval_actions import execute_prepared_naval_activation
                receipt = execute_prepared_naval_activation(work, graph, plan, loc,
                    response=response, battle=battle, context=runtime,
                    campaign_ledger=ledger, campaign_activation=activation)
            result = tracker.result(work, plan, receipt)
            ledger.finish_activation(work, activation, result)
            selections.append({'activation_id': activation.id,
                               'own_public_view_hash': public_hash(view),
                               'plan': asdict(plan)})
            resolved.append({'activation_id': activation.id, 'adapter': adapter,
                             'receipt': asdict(receipt), 'pickups': deepcopy(tracker.pickups)})
        work.validate()
        details = {'campaign_ledger': ledger.to_dict(), 'selections': selections,
                   'activations': resolved,
                   'scope': 'Selected adaptive actual Campaign; not complete Campaign policy or a game'}
        if optional_stop is not None:
            details['optional_stop'] = optional_stop
        return EffectReceipt(f'campaign-land-{card_number}', ('4.25', '4.31', '4.32', '5.14'), details=details)
    return driver.play_normal(side, card_number, 'EC', effect,
        authorization=CardAuthorization(event_legal=True, source_sections=('4.31', '4.32')))
