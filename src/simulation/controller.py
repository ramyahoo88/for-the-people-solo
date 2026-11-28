"""Actual paper Dispatch lifecycle for the developing complete-game runner.

This is not legal candidate generation. It preserves setup responses and one
reveal per actual normal round without exposing future Dispatch/Strategy order.
Python random.Random and per-faction salted seeds are an engine replay scheme;
entering the engine seed in the JavaScript helper does not reproduce this order.
"""
from copy import deepcopy
from ..policy import DispatchDeck, load_dispatches
from .state import WorldState, RulesBlocked

DISPATCHES = {d['id']: d for d in load_dispatches()}
DISPATCH_SALTS = {'USA': 0x555341, 'CSA': 0x435341}


def validate_dispatches(state: WorldState):
    """Fail closed on corrupted private bot-deck snapshots before any use."""
    if not state.dispatch_state:
        return
    if set(state.dispatch_state) != {'USA', 'CSA'}:
        raise ValueError('A restored bot match needs both actual faction Dispatch decks')
    for side, saved in state.dispatch_state.items():
        if not isinstance(saved, dict) or not isinstance(saved.get('deck'), dict):
            raise ValueError('Malformed Dispatch snapshot')
        raw = saved['deck']
        expected = {f'{side}-{i:02}' for i in range(1, 25)}
        if raw.get('side') != side or type(raw.get('seed')) is not int:
            raise ValueError('Dispatch faction/seed changed in saved state')
        draw, discard, current = raw.get('draw_pile'), raw.get('discard'), raw.get('current')
        if not isinstance(draw, list) or not isinstance(discard, list) or not isinstance(current, str):
            raise ValueError('A setup response face and both Dispatch zones are required')
        ids = draw + discard + [current]
        if any(not isinstance(x, str) for x in ids) or len(ids) != 24 or set(ids) != expected:
            raise ValueError('Each of the24 actual faction Dispatch identities must occur exactly once')
        if type(raw.get('reshuffles')) is not int or raw['reshuffles'] < 0:
            raise ValueError('Malformed Dispatch reshuffle count')
        token = saved.get('prepared_normal_round')
        if token is not None:
            if (not isinstance(token, (list, tuple)) or len(token) != 2 or
                    any(type(x) is not int for x in token) or not 1 <= token[0] <= state.turn or token[1] < 1):
                raise ValueError('Malformed prepared normal-round marker')
            if token[0] == state.turn and token[1] > state.normal_round[side] + 1:
                raise ValueError('Dispatch marker claims a future normal round')
        # Restoring validates the private RNG representation; nothing is drawn
        # or written back, and none of it becomes policy information.
        try:
            DispatchDeck.restore(raw)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError('Malformed Dispatch RNG snapshot') from exc


def initialize_dispatches(state: WorldState):
    if state.dispatch_state:
        raise ValueError('A continuing game must restore its actual Dispatch decks, not reshuffle them')
    for side in ('USA', 'CSA'):
        deck = DispatchDeck(side, state.seed ^ DISPATCH_SALTS[side])
        initial = deck.reveal()
        state.dispatch_state[side] = {'deck': deck.snapshot(), 'prepared_normal_round': None}
        state.logs.append({'kind': 'dispatch_setup_response', 'side': side, 'dispatch': initial})
    validate_dispatches(state)


def prepare_normal_dispatch(state: WorldState) -> str:
    side = state.current_side
    if state.phase != 'strategy' or side not in ('USA', 'CSA') or not state.hands[side] or state.deck.resolving:
        raise ValueError('Reveal requires a real pending normal round, outside response/Campaign resolution')
    if side not in state.dispatch_state:
        raise RulesBlocked('Actual bot Dispatch deck has not been initialized/restored', subsystem='dispatch_lifecycle')
    validate_dispatches(state)  # Also before the already-prepared shortcut.
    saved = state.dispatch_state[side]
    token = [state.turn, state.normal_round[side] + 1]
    if saved['prepared_normal_round'] is not None and list(saved['prepared_normal_round']) == token:
        return saved['deck']['current']
    deck = DispatchDeck.restore(saved['deck'])
    current = deck.reveal()
    saved['deck'] = deck.snapshot()
    saved['prepared_normal_round'] = token
    state.logs.append({'kind': 'normal_dispatch_reveal', 'side': side, 'dispatch': current,
                       'turn': state.turn, 'normal_round': token[1]})
    return current


def policy_view(state: WorldState, side: str) -> dict:
    validate_dispatches(state)
    view = state.public_view(side)
    # The bot sees its actual current face, not its stored shuffled future.
    row = state.dispatch_state.get(side)
    if row:
        current = row['deck']['current']
        view['face_up_dispatch'] = deepcopy(DISPATCHES[current])
        view['dispatch_draw_count'] = len(row['deck']['draw_pile'])
        view['dispatch_discards'] = row['deck']['discard'][:]
    return view
