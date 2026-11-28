"""Live selected land Campaigns using actual military effects and component IDs.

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

from .campaign import CampaignActivation, CampaignActivationResult, CampaignLedger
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
    mode = raw.get('movement_mode', 'land')
    kind = raw.get('kind')
    if raw.get('special_army_naval') or mode == 'special_army_naval':
        _blocked('Special Army naval Campaign execution is not supplied by this land facade',
                 'campaign_special_army_naval')
    if mode == 'naval' or kind in {'NAVAL', 'naval'}:
        _blocked('Naval Campaign execution needs its real slot/payload/route adapter',
                 'campaign_naval')
    if mode != 'land':
        _blocked('Unknown Campaign movement branch', 'campaign_movement_branch', movement_mode=mode)
    if kind == 'DIVISION':
        _blocked('Division Campaign execution needs its outer-slot/component adapter',
                 'campaign_division')
    if kind not in {'ARMY', 'CORPS', 'CAVALRY'}:
        _blocked('Unsupported selected Campaign formation', 'campaign_formation', kind=kind)
    for field, expected in (('side', side), ('card_number', card_number), ('use', 'EC')):
        if field in raw and raw[field] != expected:
            raise ValueError('Campaign payload cannot change its actual outer ' + field)
    required = {'kind', 'commander', 'infantry', 'steps'}
    if not required <= raw.keys():
        _blocked('Campaign selection lacks actual military instructions',
                 'campaign_selection_payload', missing=sorted(required - raw.keys()))
    if kind == 'CORPS' and raw['infantry'] == 0 and not raw.get('cavalry'):
        _blocked('A general-only Campaign start needs its separately verified component/organization procedure',
                 'campaign_general_only')
    choices = {key: raw[key] for key in (
        'kind', 'commander', 'infantry', 'steps', 'cavalry', 'companions',
        'army', 'second_in_command', 'elite') if key in raw}
    plan = prepare_campaign_military_move(work, graph, side, card_number, **choices)
    if 'origin' in raw and raw['origin'] != plan.origin:
        raise ValueError('Campaign origin annotation differs from its actual commander')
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
        tuple(available[:plan.infantry]), payload={})
    return activation, plan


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

    def _residual(self, work):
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

    def result(self, work, plan: MilitaryPlan, receipt: EffectReceipt):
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
        if endpoint not in work.spaces:
            _blocked('Campaign military endpoint is not an actual space',
                     'campaign_infantry_consequences')
        force = details['formation']
        carried = 0 if force is None else force.get('infantry')
        if type(carried) is not int or carried < 0:
            _blocked('Campaign receipt has no actual surviving infantry count',
                     'campaign_infantry_consequences')
        drops = Counter()
        for row in details['steps_executed']:
            if row.get('action') != 'transfer':
                continue
            index, place = row.get('index'), row.get('space')
            if type(index) is not int or not 0 <= index < len(plan.steps) or place not in work.spaces:
                _blocked('Actual transfer receipt lacks its source-bound instruction',
                         'campaign_infantry_consequences')
            step = plan.steps[index]
            if step.action != 'transfer':
                _blocked('Actual transfer receipt differs from its selected instruction',
                         'campaign_infantry_consequences')
            drops[place] += step.drop_infantry
        for place in set(residual) | {endpoint}:
            count = residual.get(place, 0)
            minimum = carried if place == endpoint else 0
            maximum = minimum + drops[place]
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
    """Execute selected actual land activations on one paid Major/Minor EC.

    select_activation(fresh_own_policy_view, ledger_dict) returns a plain normal
    military payload, not a precomputed second plan. Views include the actual
    current face-up Dispatch when initialized, never its future order, opposing
    Strategy identities or RNG. No extra Dispatch/Strategy card is drawn here.

    Dependencies match military.py. Division/naval/special/general-only/unknown
    selections remain named stops. None is not an invented voluntary pass.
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
        while ledger.slots_remaining and not work.game_over:
            view = policy_view(work, side)
            before_selection = work.canonical_hash()
            raw = select_activation(deepcopy(view), deepcopy(ledger.to_dict()))
            if work.canonical_hash() != before_selection:
                _blocked('Campaign selector changed live state instead of returning its public choice',
                         'campaign_selector_mutation')
            activation, plan = _prepare_choice(work, graph, side, card_number, raw, ledger)
            reaction = ledger.reserve_activation(work, activation)
            tracker = _InfantryConsequences(ledger, activation)
            runtime = dict(context or {})
            runtime.update(reaction_state=reaction, campaign_pickup=tracker.pickup)
            receipt = execute_prepared_military_activation(work, graph, plan, loc,
                crossing=crossing, response=response, battle=battle, context=runtime)
            result = tracker.result(work, plan, receipt)
            ledger.finish_activation(work, activation, result)
            selections.append({'activation_id': activation.id,
                               'own_public_view_hash': public_hash(view),
                               'plan': asdict(plan)})
            resolved.append({'activation_id': activation.id,
                             'receipt': asdict(receipt), 'pickups': deepcopy(tracker.pickups)})
        work.validate()
        return EffectReceipt(f'campaign-land-{card_number}', ('4.25', '4.31', '4.32', '5.14'),
            details={'campaign_ledger': ledger.to_dict(), 'selections': selections,
                     'activations': resolved,
                     'scope': 'Selected adaptive actual land Campaign; not complete Campaign policy or a game'})
    return driver.play_normal(side, card_number, 'EC', effect,
        authorization=CardAuthorization(event_legal=True, source_sections=('4.31', '4.32')))
