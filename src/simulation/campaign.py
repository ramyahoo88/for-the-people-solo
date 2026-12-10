"""Actual Campaign-card payment, separate activation slots and component ledger.

GMT2024 4.25/4.31-4.32: a cancelled activation still uses its components and
slot. Each following activation starts a new interception opportunity. Ordinary
infantry are aggregate counts on WorldState; this adapter assigns private audit
tokens to the real existing SPs, never additional SPs. The operation executor
must report every relocation/loss, so merging cannot make used SPs fresh again.

This is orchestration and conservation, not a legal military-action generator.
An absent operation or token-consequence handler blocks atomically.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from copy import deepcopy
from dataclasses import dataclass, field, asdict

from .state import WorldState, RulesBlocked
from .turns import TurnDriver, CardAuthorization, EffectReceipt, CAMPAIGNS, CARDS
from .responses import begin_move


#All eight supplied actual faces were visually read: 'Conduct up to'2/3.
#Do not silently extend this card-face authority to an uninspected new card.
CAMPAIGN_STOP_CARDS = frozenset({83, 84, 85, 86, 87, 88, 99, 121})


@dataclass(frozen=True)
class CampaignStop:
    """An explicit selected optional stop, distinct from absent instructions."""
    reason: str

    def validate(self, card_number):
        if card_number not in CAMPAIGN_STOP_CARDS:
            raise RulesBlocked('Optional Campaign stop needs its actual verified up-to card face',
                               subsystem='campaign_optional_stop')
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError('An explicit Campaign stop requires its actual stated reason')


@dataclass(frozen=True)
class CampaignActivation:
    id: str
    formation: dict
    infantry_tokens: tuple[str, ...]
    movement_mode: str = 'land'
    special_army_naval: bool = False
    payload: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CampaignActivationResult:
    receipt: EffectReceipt
    cancelled: bool = False
    # Explicit token location consequences, including losses (None). Omitted
    # identities stay at their real current location; they do not become unused.
    infantry_updates: tuple[tuple[str, str | None], ...] = ()


class CampaignLedger:
    def __init__(self, state: WorldState, side: str, card_number: int):
        if side not in {'USA', 'CSA'} or card_number not in CAMPAIGNS:
            raise ValueError('An actual Major/Minor Campaign and faction are required')
        if CARDS[card_number]['event_side'] not in {side, 'BOTH'}:
            raise ValueError('Wrong faction for Campaign event')
        present = card_number in state.hands[side] or any(x['card'] == card_number and x['side'] == side and x['use'] == 'EC' for x in state.deck.resolving)
        if not present:
            raise ValueError('Campaign must be the real held/resolving card')
        self.side = side
        self.card_number = card_number
        self.maximum = 3 if card_number in {83, 84} else 2
        self.slots_used = 0
        self.naval_moves = 0
        self.special_army_naval = False
        self.used_components = set()
        self.activations = []
        self.infantry_positions = {}
        for name, space in sorted(state.spaces.items()):
            for ordinal in range(space.infantry[side]):
                self.infantry_positions[f'infantry:{name}:{ordinal + 1}'] = name
        self.initial_infantry = len(self.infantry_positions)
        self.minted = 0
        self._track_seen = len(state.army_return_track)
        self.losses = set()
        self._pending = None

    def absorb_conversions(self, state):
        """Give identities to infantry SP created by a 5.24 merger (ruling 5).

        A merger during this Campaign turns the removed Army's Cavalry Brigades
        into infantry SP in the merger space. Each gets an audit token there,
        counted as used and as part of the current activation. Returns them.
        """
        track = state.army_return_track
        if len(track) < self._track_seen:
            self._track_seen = len(track)
        minted = []
        for entry in track[self._track_seen:]:
            count = entry.get('brigade_sp_to_infantry') or 0
            if entry.get('side') != self.side or not count:
                continue
            place = entry.get('space')
            if place not in state.spaces:
                raise ValueError('A 5.24 conversion needs its actual merger space')
            for _ in range(count):
                self.minted += 1
                token = f'infantry:5.24:{place}:{self.minted}'
                self.infantry_positions[token] = place
                self.used_components.add(token)
                minted.append(token)
        self._track_seen = len(track)
        if minted and self._pending is not None:
            self._pending['infantry_tokens'] = tuple(self._pending['infantry_tokens']) + tuple(minted)
            self._pending['components'] = tuple(sorted(set(self._pending['components']) | set(minted)))
        return tuple(minted)

    @property
    def slots_remaining(self):
        return self.maximum - self.slots_used

    def available_infantry(self, space):
        return tuple(sorted(t for t, location in self.infantry_positions.items()
                            if location == space and t not in self.used_components))

    def assert_infantry_positions(self, state):
        actual = Counter({n: s.infantry[self.side] for n, s in state.spaces.items() if s.infantry[self.side]})
        tracked = Counter(location for location in self.infantry_positions.values() if location is not None)
        if actual != tracked:
            raise RulesBlocked('Campaign infantry token consequences do not match actual board counts',
                               subsystem='campaign_infantry_ledger', details={'actual': dict(actual), 'tracked': dict(tracked)})
        if len(self.infantry_positions) != self.initial_infantry + self.minted:
            raise ValueError('Campaign cannot create infantry audit identities except for 5.24 conversions')

    def reserve_activation(self, state, activation: CampaignActivation):
        """Consume the slot/components before the enemy can cancel the move."""
        if self._pending is not None:
            raise ValueError('Finish the preceding Campaign activation first')
        if not isinstance(activation, CampaignActivation) or not activation.id or any(x['id'] == activation.id for x in self.activations):
            raise ValueError('Each Campaign activation needs its own identity')
        if self.slots_remaining == 0:
            raise ValueError('Campaign has no remaining activation slot')
        if activation.movement_mode not in {'land', 'naval', 'special_army_naval'}:
            raise ValueError('Unknown Campaign movement type')
        self.assert_infantry_positions(state)
        formation = activation.formation
        if formation.get('side') != self.side or formation.get('kind') not in {'ARMY', 'CORPS', 'DIVISION', 'CAVALRY'}:
            raise ValueError('Campaign activation needs a real same-side formation')
        origin = formation.get('origin')
        if origin not in state.spaces:
            raise ValueError('Formation needs its actual origin')
        tokens = activation.infantry_tokens
        if not isinstance(tokens, tuple) or len(tokens) != len(set(tokens)) or len(tokens) != formation.get('infantry'):
            raise ValueError('One exact audit token is required per activated actual infantry SP')
        if any(t not in self.infantry_positions or self.infantry_positions[t] != origin for t in tokens):
            raise ValueError('Activated infantry token is not at this actual origin')
        if not tokens and not formation.get('cavalry'):
            raise ValueError('A Campaign force requires at least one actual SP')
        space = state.spaces[origin]
        generals = tuple(formation.get('generals', ()))
        cavalry = tuple(formation.get('cavalry', ()))
        if len(generals) != len(set(generals)) or len(cavalry) != len(set(cavalry)):
            raise ValueError('A formation cannot duplicate physical pieces')
        if any(g not in space.generals or state.generals[g]['side'] != self.side for g in generals):
            raise ValueError('Activated general is not physically present for this side')
        if any(c not in space.cavalry or state.cavalry[c]['side'] != self.side for c in cavalry):
            raise ValueError('Activated cavalry is not physically present for this side')
        if any(state.cavalry[c].get('general', c) not in generals for c in cavalry):
            raise ValueError('Cavalry brigade must activate its linked general')
        components = set(tokens)
        components.update('general:' + g for g in generals)
        components.update('cavalry:' + c for c in cavalry)
        army = formation.get('army')
        if formation['kind'] == 'ARMY':
            if army is None or space.army != army or state.armies[army]['side'] != self.side:
                raise ValueError('Activated Army marker is not at its actual origin')
            components.add('army:' + army)
        elif army is not None:
            raise ValueError('A non-Army activation does not activate its source Army marker')
        overlap = components.intersection(self.used_components)
        if overlap:
            raise ValueError('A Campaign cannot reactivate used components: ' + ', '.join(sorted(overlap)))
        naval = activation.movement_mode != 'land'
        special = activation.special_army_naval or activation.movement_mode == 'special_army_naval'
        if special and (formation['kind'] != 'ARMY' or not naval or self.slots_used or self.naval_moves):
            raise ValueError('A special Army naval move consumes a whole unused Campaign')
        if special and (self.side != 'USA' or formation.get('commander') not in {'McClellan', 'Grant', 'Sherman'}
                        or (activation.payload.get('branch') == 'riverine'
                            and (formation.get('commander') not in {'Grant', 'Sherman'}
                                 or formation['infantry'] + len(cavalry) > 9))):
            raise ValueError('Special Army naval movement requires its actual 6.15 commander (and at most 9 SP on rivers)')
        if naval and self.naval_moves:
            raise ValueError('Only one Campaign activation may be naval')
        self.slots_used += self.maximum if special else 1
        self.naval_moves += int(naval)
        self.special_army_naval = special
        self.used_components.update(components)
        self._pending = {'id': activation.id, 'origin': origin, 'components': tuple(sorted(components)),
                         'infantry_tokens': tokens, 'movement_mode': activation.movement_mode,
                         'slots_consumed': self.maximum if special else 1}
        return begin_move(activation.id, self.side)

    def claim_pickup(self, state, activation_id, origin, *, infantry_tokens=(), generals=(), cavalry=()):
        """Reserve fresh actual components at the instant of a legal pickup.

        Call before their next displacement, after any earlier interrupt has
        resolved. Planning a future pickup does not activate those pieces when
        the current move is cancelled before reaching them. The military handler
        separately validates capacity/command and the zero-MP transfer itself.
        """
        if self._pending is None or self._pending['id'] != activation_id:
            raise ValueError('Pickup must belong to the current Campaign activation')
        if origin not in state.spaces:
            raise ValueError('Pickup needs an actual physical source')
        space = state.spaces[origin]
        tokens = tuple(infantry_tokens)
        if len(tokens) != len(set(tokens)) or len(tokens) > space.infantry[self.side]:
            raise ValueError('Pickup must identify distinct actual infantry')
        if any(t not in self.infantry_positions or self.infantry_positions[t] != origin for t in tokens):
            raise ValueError('Pickup infantry token is not at its actual source')
        if any(g not in space.generals or state.generals[g]['side'] != self.side for g in generals):
            raise ValueError('Pickup general not physically present for this side')
        if any(c not in space.cavalry or state.cavalry[c]['side'] != self.side for c in cavalry):
            raise ValueError('Pickup cavalry not physically present for this side')
        components = set(tokens) | {'general:' + g for g in generals} | {'cavalry:' + c for c in cavalry}
        if components.intersection(self.used_components):
            raise ValueError('Campaign pickup cannot reactivate a previously used component')
        self.used_components.update(components)
        self._pending['components'] = tuple(sorted(set(self._pending['components']) | components))
        self._pending['infantry_tokens'] = tuple(self._pending['infantry_tokens']) + tokens

    def finish_activation(self, state, activation, result: CampaignActivationResult):
        if self._pending is None or self._pending['id'] != activation.id:
            raise ValueError('No matching pending Campaign activation')
        if not isinstance(result, CampaignActivationResult) or not isinstance(result.receipt, EffectReceipt):
            raise RulesBlocked('Campaign activation has no implemented effect receipt', subsystem='campaign_operation')
        result.receipt.validate()
        self.absorb_conversions(state)
        updates = result.infantry_updates
        if not isinstance(updates, tuple) or len({t for t, _ in updates}) != len(updates):
            raise ValueError('Campaign SP consequences need distinct ordered token updates')
        if result.cancelled and updates:
            raise ValueError('A cancelled activation cannot relocate or lose its SPs')
        for token, destination in updates:
            if token not in self.infantry_positions or self.infantry_positions[token] is None:
                raise ValueError('Campaign update references an absent/eliminated actual SP')
            # A battle/response can inflict losses on any own SP in a space, but
            # movement itself can only displace the active components.
            if destination is not None and token not in self._pending['infantry_tokens']:
                raise ValueError('An activation cannot move an unactivated infantry component')
            if destination is not None and destination not in state.spaces:
                raise ValueError('Campaign destination is not an actual map space')
            self.infantry_positions[token] = destination
            if destination is None:
                self.losses.add(token)
        self.assert_infantry_positions(state)
        record = deepcopy(self._pending)
        record.update(cancelled=result.cancelled, receipt=result.receipt.action_id,
                      infantry_updates=updates)
        self.activations.append(record)
        self._pending = None

    def to_dict(self):
        return {'side': self.side, 'card_number': self.card_number, 'maximum': self.maximum,
                'slots_used': self.slots_used, 'naval_moves': self.naval_moves,
                'special_army_naval': self.special_army_naval,
                'used_components': sorted(self.used_components),
                'infantry_positions': deepcopy(self.infantry_positions),
                'losses': sorted(self.losses), 'activations': deepcopy(self.activations)}


def play_campaign(driver: TurnDriver, side: str, card_number: int,
                  select_activation: Callable, execute_activation: Callable) -> EffectReceipt:
    """Pay one actual normal CampaignEC and run distinct complete activations.

    select_activation(public_view, ledger_dict) chooses again after each actual
    activation. execute_activation(work, activation, reaction_state, ledger) must perform
    the full legal move/response/battle consequences and return exact token
    updates. Neither function receives the opponent's private hand for policy.
    Rule executors may inspect/pay the defender's own hand through its own view.
    """
    if card_number not in CAMPAIGNS:
        raise ValueError('Actual Major/Minor Campaign required')
    if not callable(select_activation) or not callable(execute_activation):
        raise RulesBlocked('Campaign requires actual selection and military handlers', subsystem='campaign_operation')
    def effect(work):
        ledger = CampaignLedger(work, side, card_number)
        optional_stop = None
        while ledger.slots_remaining and not work.game_over:
            activation = select_activation(work.public_view(side), ledger.to_dict())
            if isinstance(activation, CampaignStop):
                activation.validate(card_number)
                optional_stop = {'reason': activation.reason, 'slots_unused': ledger.slots_remaining,
                                 'completed_activations': len(ledger.activations),
                                 'authority': 'actual Campaign card face: conduct up to'}
                break
            if activation is None:
                raise RulesBlocked('Unused Campaign activation requires a verified legal no-move decision', subsystem='campaign_policy')
            reaction = ledger.reserve_activation(work, activation)
            result = execute_activation(work, activation, reaction, ledger)
            ledger.finish_activation(work, activation, result)
        details = {'campaign_ledger': ledger.to_dict(),
                   'scope': 'Real outer-card and distinct-component orchestration; supplied military/response handlers remain responsible for legality'}
        if optional_stop is not None:
            details['optional_stop'] = optional_stop
        return EffectReceipt(f'campaign-{card_number}', ('4.25', '4.31', '4.32'), details=details)
    return driver.play_normal(side, card_number, 'EC', effect,
        authorization=CardAuthorization(event_legal=True, source_sections=('4.31', '4.32')))
