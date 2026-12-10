"""Concentration events: rail transfers to a general, who then must attack (2006 card list).

#100 Shiloh and #101 Chickamauga (Confederate, 3 OPS) and #75's second
branch: move 5 SP by strategic movement, rail connections only, to the space
of a Confederate general, who is then activated and must attempt to enter a
space with one or more Union SP or a fort.
#102 First Manassas (Confederate) and #103 Seven Days / Chattanooga (either
side), first branch: 2 SP from one space, rail only, at most 5 (#102) or 10
(#103) spaces, to a general, then the same compulsory activation.
In a battle caused by these cards the commanding general is eligible for a
general casualty (an exception to the usual rule).
"""
from __future__ import annotations

from copy import deepcopy

from .reinforcements import _rail_route, _source_support
from .state import RulesBlocked
from .turns import CARDS, CardAuthorization, EffectReceipt

# card: (maximum SP, maximum rail spaces or None, one source space, sides)
CONCENTRATION = {
    100: (5, None, False, {'CSA'}),
    101: (5, None, False, {'CSA'}),
    75: (5, None, False, {'CSA'}),
    102: (2, 5, True, {'CSA'}),
    103: (2, 10, True, {'USA', 'CSA'}),
}
BRANCHED = frozenset({75, 102, 103})
ORIGINAL_CONFEDERATE_STATES = frozenset({'Virginia', 'North Carolina', 'South Carolina', 'Georgia', 'Florida',
                                         'Alabama', 'Mississippi', 'Louisiana', 'Texas', 'Arkansas', 'Tennessee'})


def _enemy(side):
    return 'CSA' if side == 'USA' else 'USA'


def _hostile(state, side, name):
    s = state.spaces[name]
    enemy = _enemy(side)
    enemy_sp = s.infantry[enemy] + sum(state.cavalry[c]['sp'] for c in s.cavalry if state.cavalry[c]['side'] == enemy)
    return enemy_sp > 0 or s.fort == enemy or bool(s.coastal_fort and s.control == enemy)


def _validate(state, side, card, choices):
    if card not in CONCENTRATION:
        raise ValueError('Not a concentration event')
    maximum, _reach, one_source, sides = CONCENTRATION[card]
    if side not in sides:
        raise ValueError('Wrong faction for this concentration')
    allowed = {'branch', 'general', 'transfers', 'move'}
    if set(choices) - allowed:
        raise ValueError('Unsupported choices may not be silently ignored: ' + ','.join(sorted(set(choices) - allowed)))
    if card in BRANCHED and choices.get('branch') != 'concentration':
        raise ValueError('Choose the concentration branch')
    general = choices.get('general')
    g = state.generals.get(general)
    if g is None or g['side'] != side or g['cavalry'] or g.get('status') != 'map':
        raise ValueError('The concentration goes to an actual friendly regular general on the map')
    transfers = [tuple(t) for t in choices.get('transfers') or ()]
    total = sum(int(n) for _o, n in transfers)
    if not transfers or total < 1 or total > maximum or any(int(n) < 1 for _o, n in transfers):
        raise ValueError('Move one to %d SP by strategic movement' % maximum)
    if one_source and len({o for o, _n in transfers}) != 1:
        raise ValueError('These SP come from one space')
    move = choices.get('move')
    if not isinstance(move, dict) or move.get('commander') != general or not move.get('steps'):
        raise ValueError('The concentration activates the receiving general with an actual move')
    last = move['steps'][-1]
    destination = last['destination'] if isinstance(last, dict) else last.destination
    if destination not in state.spaces:
        raise ValueError('The activated general must attempt to enter an actual space')
    return general, transfers, move, destination


def _transfer(work, graph, side, card, general, transfers, naval, details):
    _maximum, reach, _one, _sides = CONCENTRATION[card]
    destination = work.generals[general]['space']
    if work.control_of(destination) != side or _hostile(work, side, destination):
        raise ValueError('Strategic movement ends in a friendly-controlled space without enemy SP')
    if work.spaces[destination].state not in ORIGINAL_CONFEDERATE_STATES:
        # 4.51: the concentration space is in an original Confederate state,
        # even for the Union playing Seven Days/Chattanooga.
        raise ValueError('4.51: the concentration space must be in an original Confederate state')
    for origin, infantry in transfers:
        if origin == destination:
            raise ValueError('A strategic transfer moves SP to another space')
        if work.spaces[origin].infantry[side] < infantry:
            raise ValueError('Transfer source lacks the actual infantry')
        if work.control_of(origin) != side:
            raise ValueError('Strategic movement starts in a friendly-controlled space')
        proof = _rail_route(work, graph, side, origin, destination, naval)
        if proof.status == 'unknown':
            raise RulesBlocked(proof.reason, subsystem='strategic_route')
        if proof.status != 'allowed':
            raise ValueError(proof.reason)
        if reach is not None and len(proof.path) - 1 > reach:
            raise ValueError('Concentration rail route exceeds %d spaces' % reach)
        _source_support(work, side, origin, infantry)
        work.spaces[origin].infantry[side] -= infantry
        work.spaces[destination].infantry[side] += infantry
        details.setdefault('transfers', []).append({'origin': origin, 'destination': destination,
                                                    'infantry': infantry, 'path': list(proof.path)})
    work.validate()


def _activation_plan(work, graph, side, card, move):
    from .military import MilitaryStep, prepare_military_move
    steps = tuple(s if isinstance(s, MilitaryStep) else MilitaryStep(**s) for s in move['steps'])
    if any(s.action == 'transfer' for s in steps):
        raise ValueError('The concentration attack makes no pickups or drops')
    values = {k: move[k] for k in ('kind', 'commander', 'infantry', 'cavalry', 'companions', 'army',
                                   'second_in_command') if k in move}
    values['cavalry'] = tuple(values.get('cavalry', ()))
    values['companions'] = tuple(values.get('companions', ()))
    return prepare_military_move(work, graph, side, card, steps=steps, _campaign=True, **values)


def prepare_concentration(state, graph, side, card, choices, naval=None):
    """Validate the transfers and the compulsory activation on a reserved clone; no dice."""
    from .military import _normal_card_gate
    _normal_card_gate(state, side, card)
    if CARDS[card]['event_side'].upper() not in {side, 'BOTH'}:
        raise ValueError('Wrong faction for this event')
    general, transfers, move, destination = _validate(state, side, card, choices)
    work = state.clone()
    work.deck.reserve(side, card, 'EC', kind='normal')
    details = {}
    _transfer(work, graph, side, card, general, transfers, naval, details)
    if not _hostile(work, side, destination):
        raise ValueError('The activated general must attempt to enter a space with enemy SP or a fort')
    plan = _activation_plan(work, graph, side, card, move)
    return work, plan, details


def play_concentration(driver, graph, side, card, choices, services):
    state = driver.state
    prepare_concentration(state, graph, side, card, choices, services.naval(state))
    general, transfers, move, destination = _validate(state, side, card, choices)

    def effect(work):
        from .military import execute_prepared_military_activation
        details = {'card': card, 'side': side, 'general': general}
        _transfer(work, graph, side, card, general, transfers, services.naval(work), details)
        plan = _activation_plan(work, graph, side, card, move)
        response = services.response_policy
        context = {'loc': services.supply, 'commander_casualty_eligible_sides': (side,),
                   'after_battle': response.after_battle if response else None}
        receipt = execute_prepared_military_activation(work, graph, plan, services.supply,
                                                       crossing=services.crossing, response=response,
                                                       battle=services.battle, context=context)
        details['activation'] = deepcopy(receipt.details)
        details['sw_transactions'] = list(receipt.details.get('sw_transactions', ()))
        return EffectReceipt('concentration-' + str(card), ('4.21', 'Strategy card ' + str(card), '10.2'),
                             details=details)

    return driver.play_normal(side, card, 'EC', effect,
                              authorization=CardAuthorization(event_legal=True,
                                  remove_on_event=CARDS[card]['event_disposition_prototype'] == 'Card Removed',
                                  source_sections=('4.21',)))
