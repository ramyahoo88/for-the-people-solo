"""Actual31 ordinary Choctaw discard, reservation, RNG and clock audit.

Only immutable030/031, fixed31 and sealedCSA008 own input/choice are read.
One isolated exact-choice replay has an observer around the original random
helper; it changes no branch or choice. No live/source/futureCSA009 input.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation import board_events
from src.simulation.controller import prepare_normal_dispatch, policy_view
from src.simulation.graph import MapGraph
from src.simulation.state import WorldState
from scripts.run_operator_pilot import apply_choice

OUT = ROOT / 'evidence/pass20'
CHECKS = []
REPLAYS = 0


def check(name, condition, detail=None):
    CHECKS.append({'name': name, 'passed': bool(condition), 'detail': detail})
    if not condition:
        raise AssertionError(name)


def normalized(x):
    return json.loads(json.dumps(x))


def canonical(x):
    return sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def digest(p):
    return sha256((ROOT / p).read_bytes()).hexdigest()


def main():
    global REPLAYS
    row = json.loads((OUT / 'CSA008_actual_row31.json').read_text())
    choice = json.loads((OUT / 'CSA008_preplan_choice.json').read_text())
    wrapper = json.loads((OUT / 'CSA008_preplan_public.json').read_text()); view = wrapper['view']
    pre = WorldState.from_dict(json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_030.json').read_text()))
    after = WorldState.from_dict(json.loads((ROOT / 'evidence/pass13/operator_pilot/private_after_031.json').read_text()))
    fixed = ['evidence/pass13/operator_pilot/private_after_030.json',
        'evidence/pass13/operator_pilot/private_after_031.json', 'evidence/pass20/CSA008_actual_row31.json',
        'evidence/pass20/CSA008_preplan_choice.json', 'evidence/pass20/CSA008_preplan_public.json']
    input_hashes = {p: digest(p) for p in fixed}
    check('Only fixed accepted31 normal event is audited', row['index'] == 31 and row['command'] == 'play')
    check('Accepted actual choice equals the sealed independent actor choice', row['choice'] == choice)
    check('Sealed own view hash binds the actual decision',
          canonical(view) == wrapper['public_view_hash'] == choice['public_view_hash'])
    check('CSA actor input has its actual own hand and only opponent count',
          view['own_hand'] == [49, 27] and view['opponent_card_count'] == 1
          and not {'deck', 'hands', 'opponent_hand', 'enemy_hand', 'seed', 'dice_rng_state',
                   'general_rng_state', 'dispatch_state'} & set(view))
    check('Payload contains empty choices and no actor-selected opposing card or index',
          choice['payload'] == {'choices': {}} and choice['kind'] == 'event'
          and choice['side'] == 'CSA' and choice['card_number'] == 27 and choice['use'] == 'EC')
    check('Actual source030 is legalCSA normal round with both hands nonempty',
          pre.turn == 2 and pre.phase == 'strategy' and pre.current_side == 'CSA'
          and pre.normal_round == {'USA': 4, 'CSA': 3} and len(pre.hands['USA']) == 1
          and pre.hands['CSA'] == [49, 27])
    prepare_normal_dispatch(pre)
    check('One Dispatch reconstruction binds row31 exact before-state', pre.canonical_hash() == row['before_state'])
    check('Reconstructed own public view exactly equals sealed actor input',
          normalized(policy_view(pre, 'CSA')) == view)
    check('Accepted031 snapshot has exact actual after hash', after.canonical_hash() == row['after_state'])

    cards = {c['number']: c for c in json.loads((ROOT / 'data/module_cards.json').read_text())}
    details = row['receipt']['details']; selected = details['random_hand_discard']
    check('Original27 face matches actual registeredChoctaw event and ordinary disposition',
          digest('evidence/pass20/CSA008_actual_card027.png') == cards[27]['image_sha256']
          and cards[27]['event_side'] == 'CSA' and cards[27]['ops'] == 3
          and cards[27]['event_disposition_prototype'] == 'Card Discarded'
          and 'Choctaw' in cards[27]['title'])
    check('Actual selected4 face is an ordinary registeredCostlyMistake, not a Special',
          digest('evidence/pass20/CSA008_actual_card004.png') == cards[4]['image_sha256']
          and cards[4]['title'] == 'Costly Mistake' and 4 not in {81, 82})
    check('Actual receipt is implemented27EC from matching sourceface',
          row['receipt']['action_id'] == 'normal-board-event-27' and row['receipt']['implemented'] is True
          and details['card'] == 27 and details['side'] == 'CSA'
          and details['source_face_sha256'] == cards[27]['image_sha256']
          and details['card_disposition'] == 'discard')

    original_pre = pre.to_dict()
    plan = board_events.prepare_board_event(pre, 'CSA', 27, {})
    check('Normal event preparation preserves all actual state and RNG', pre.to_dict() == original_pre)
    check('Preparation binds empty choices and real reserved27without selecting opposing card',
          plan.choices == {} and plan.card_number == 27 and plan.side == 'CSA'
          and plan.pre_state_hash == pre.canonical_hash() and plan.source_disposition == 'discard')
    reserved = pre.clone(); reserved.deck.reserve('CSA', 27, 'EC', kind='normal')
    check('Preparation reservation hash equals actual held-card reservation only',
          reserved.canonical_hash() == plan.reserved_state_hash
          and reserved.hands['USA'] == pre.hands['USA'] and reserved.dice_rng_state == pre.dice_rng_state)
    rejected = False
    try:
        board_events.prepare_board_event(pre, 'CSA', 27, {'selected_card': 4})
    except ValueError:
        rejected = True
    check('Actor cannot inject revealedcard selection key into this branch', rejected and pre.to_dict() == original_pre)

    rng = random.Random(); rng.setstate(pre.dice_rng_state)
    uniform_index = rng.randrange(len(pre.hands['USA']))
    revealed_card = pre.hands['USA'][uniform_index]
    check('One actual uniform-index operation on real one-card hand selects0/revealed4',
          len(pre.hands['USA']) == 1 and uniform_index == 0 and revealed_card == 4
          and selected['random_index'] == uniform_index and selected['card'] == revealed_card and selected['side'] == 'USA')
    check('After RNG exactly equals one randrange1 operation, not inventedCRTdie',
          rng.getstate() == after.dice_rng_state and pre.dice_rng_state != after.dice_rng_state)
    check('Receipt records ordinary discard only, no qualified Special or nested effect',
          selected['eligible_special_trigger'] is False and 'forced_special' not in details
          and set(details) == {'card', 'side', 'scope', 'random_hand_discard', 'source_face_sha256', 'card_disposition'})
    check('Ordinary selected4 is discarded before outer27 finishes/discards',
          after.deck.discard == pre.deck.discard + [4, 27]
          and after.deck.removed == pre.deck.removed and after.deck.resolving == pre.deck.resolving == [])
    check('Real hand accounting leavesUSAempty and exactlyCSA49stillowed',
          after.hands['USA'] == [] and after.hands['CSA'] == [49])
    check('No replacement Strategy draw shuffle or deckRNG advance',
          after.deck.draw_pile == pre.deck.draw_pile and after.deck.draws == pre.deck.draws
          and after.deck.shuffle_count == pre.deck.shuffle_count and after.deck.rng_state == pre.deck.rng_state
          and after.deck.reshuffle_before_next_turn == pre.deck.reshuffle_before_next_turn)
    check('No general identity RNG or Dispatch draw occurs during effect',
          after.general_rng_state == pre.general_rng_state
          and normalized(after.dispatch_state) == normalized(pre.dispatch_state))
    check('OnlyCSA normal clock advances; USA discard grants no normal play',
          after.normal_round == {'USA': 4, 'CSA': 4} and after.strategy_round == pre.strategy_round + 1)
    check('Remaining49requires nextCSA normal5 and phase does not advance early',
          after.current_side == 'CSA' and after.normal_round['CSA'] + 1 == 5
          and after.hands['CSA'] == [49] and after.phase == pre.phase == 'strategy'
          and after.turn == pre.turn == 2 and not after.game_over and after.result is None)
    check('Actual record does not execute49or add a Union pass action',
          not any(x.get('kind') == 'normal' and x.get('card') != 27 for x in after.logs[len(pre.logs):]))
    check('FiniteWestVirginia objective ticks once; opposing objective stays unchanged',
          after.objectives['CSA'] == {'target': 'West Virginia', 'plays_remaining': 1}
          and after.objectives['USA'] == pre.objectives['USA'])

    check('No physical piece general Army or supply-resource state changes',
          pre.spaces == after.spaces and pre.generals == after.generals and pre.armies == after.armies
          and pre.cavalry == after.cavalry and pre.available_forts == after.available_forts
          and pre.capitals == after.capitals and pre.destroyed_resources == after.destroyed_resources)
    check('No normal or Special SW/flags change',
          pre.sw == after.sw == {'USA': {'value': 103, 'direction': '+'}, 'CSA': {'value': 103, 'direction': '+'}}
          and pre.emancipation == after.emancipation is False
          and pre.foreign_intervention == after.foreign_intervention is False
          and pre.ep_qualified_while_held == after.ep_qualified_while_held
          and pre.event_flags == after.event_flags)
    check('Charleston occupation retainsUnionPC and no earlyWVstate claim',
          after.spaces['Charleston, WV'].infantry['CSA'] == 5 and after.spaces['Charleston, WV'].pc == 'USA'
          and sum(s.pc == 'USA' for s in after.spaces.values() if s.state == 'West Virginia') == 4
          and pre.state_control == after.state_control and after.state_control['West Virginia'] == 'CSA')
    check('All previous logs intact and only one normal event ledger appended',
          after.logs[:len(pre.logs)] == pre.logs
          and Counter(x['kind'] for x in after.logs[len(pre.logs):]) == Counter({'normal': 1}))
    normal = after.logs[len(pre.logs):][0]
    check('Actual normal record has27ECround4 and exact event receipt',
          normal['kind'] == 'normal' and normal['side'] == 'CSA' and normal['card'] == 27 and normal['use'] == 'EC'
          and normal['normal_round'] == 4 and normal['effect_details'] == details
          and normal['action_id'] == row['receipt']['action_id'])

    expected = normalized(pre.to_dict())
    expected['deck']['hands']['CSA'].remove(27); expected['deck']['hands']['USA'].remove(4)
    expected['deck']['discard'].extend([4, 27]); expected['dice_rng_state'] = normalized(rng.getstate())
    expected['normal_round']['CSA'] += 1; expected['strategy_round'] += 1
    expected['objectives']['CSA'] = {'target': 'West Virginia', 'plays_remaining': 1}
    actual = normalized(after.to_dict()); expected.pop('logs'); actual.pop('logs')
    check('Complete nonlog after-state equals independent exact manual event delta', expected == actual)

    source_paths = ['src/simulation/board_events.py', 'src/simulation/state.py', 'src/simulation/turns.py',
        'src/simulation/services.py', 'src/simulation/controller.py', 'scripts/run_operator_pilot.py',
        'data/module_cards.json', 'data/event_policy.json', 'data/rules_profile.json',
        'research/rules_2024.pdf', 'docs/DESIGN_SPECIFICATION.md']
    source_hashes = {p: digest(p) for p in source_paths}
    check('Actual31 critical source bindings match current frozen engine',
          all(row['source_hashes'].get(p) == h for p, h in source_hashes.items() if p in row['source_hashes']))

    observations = []
    original_helper = board_events._random_discard
    def observe_reserved_selection(work, ctx, side, event_details):
        start = {'outer_reserved': work.deck.resolving == [{'card': 27, 'side': 'CSA', 'use': 'EC', 'kind': 'normal'}],
            'outer_not_held': 27 not in work.hands['CSA'], 'own49_retained': work.hands['CSA'] == [49],
            'opponent_count_before_selection': len(work.hands['USA']),
            'normal_before_selection': deepcopy(work.normal_round),
            'same_preselection_rng': work.dice_rng_state == pre.dice_rng_state,
            'same_effect_dispatch': normalized(work.dispatch_state) == normalized(pre.dispatch_state)}
        #The actual rule helper makes its original uniform selection. No
        #identity/index enters from the observer, actor or payload.
        result = original_helper(work, ctx, side, event_details)
        start.update(outer_still_resolving_after_discard=work.deck.resolving ==
            [{'card': 27, 'side': 'CSA', 'use': 'EC', 'kind': 'normal'}],
            opponent_empty_after_selection=work.hands['USA'] == [],
            nested_discard_only=work.deck.discard == pre.deck.discard + [4],
            normal_still_unadvanced=work.normal_round == pre.normal_round,
            actual_selection=deepcopy(event_details['random_hand_discard']))
        observations.append(start)
        return result
    replay = pre.clone(); REPLAYS += 1
    with patch.object(board_events, '_random_discard', observe_reserved_selection):
        replay_receipt = apply_choice(replay, MapGraph.load(), deepcopy(choice), 'play')
    check('One actual blind helper call occurs only after normal27reservation',
          len(observations) == 1 and observations[0]['outer_reserved'] and observations[0]['outer_not_held']
          and observations[0]['own49_retained'] and observations[0]['opponent_count_before_selection'] == 1
          and observations[0]['normal_before_selection'] == {'USA': 4, 'CSA': 3}
          and observations[0]['same_preselection_rng'] and observations[0]['same_effect_dispatch'])
    check('Random ordinary discard completes while outer27stillresolving and normal clocks unadvanced',
          observations[0]['outer_still_resolving_after_discard'] and observations[0]['opponent_empty_after_selection']
          and observations[0]['nested_discard_only'] and observations[0]['normal_still_unadvanced']
          and observations[0]['actual_selection'] == selected)
    check('One isolated exact-choice replay matches whole actual receipt', replay_receipt == row['receipt'])
    check('Isolated replay exactly matches whole saved after-state and hash',
          replay.canonical_hash() == row['after_state'] == after.canonical_hash()
          and normalized(replay.to_dict()) == normalized(after.to_dict()))
    check('Immutable snapshots sealed input and actual source files remain unchanged',
          all(digest(p) == h for p, h in {**input_hashes, **source_hashes}.items()))
    return {'source_hashes': source_hashes, 'input_hashes': input_hashes,
        'actual_before_state_hash': row['before_state'], 'actual_after_state_hash': row['after_state'],
        'reservation_observation': observations[0],
        'actual_selection': {'public_revealed_card': 4, 'index': 0, 'hand_size': 1,
            'operation': 'One random.Random.randrange(1) uniform hand-index operation, not a CRT d6',
            'ordinary_discard_only': True, 'special_effect_executed': False},
        'normal_clocks_after': {'USA': 4, 'CSA': 4}, 'next_pending_normal': {'side': 'CSA', 'number': 5, 'held_card': 49},
        'historical_normal_plays_after_record31': 16,
        'source_extraction_note': 'Initial extractor guessed images/004.png; corrected to immutable registry image_member before face inspection. No game/checker execution or source change resulted.'}


if __name__ == '__main__':
    result = {}; error = None
    try:
        result = main()
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(created_utc=datetime.now(timezone.utc).isoformat(), passed=error is None,
        checks_run=len(CHECKS), checks_passed=sum(x['passed'] for x in CHECKS),
        checks_failed=sum(not x['passed'] for x in CHECKS), checks=CHECKS, error=error,
        isolated_same_choice_replays=REPLAYS, checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        author_overlap={'board_events.py': 'Not authored by this reviewer',
            'state.py/turns.py': 'Not authored by this reviewer',
            'scope': 'Hindsight actual accounting audit, not the blind policy selector or global-blindness proof'},
        complete_games=0, new_historical_actions=0,
        limits=['Actual ordinary-card forced discard only; no runtime Special branch accepted here',
            'One-card hand cannot empirically establish multi-card fairness; uniformity follows the source randrange contract',
            'One clone verifies the same recorded card, not a new sample',
            'No current/future CSA009 input or autonomous choice used',
            'Remaining49 still requires its real subsequent normal play; no early political phase'])
    (OUT / 'CSA008_actual_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_run', 'checks_passed', 'checks_failed',
        'error', 'isolated_same_choice_replays', 'complete_games', 'new_historical_actions')}, indent=2))
    if error is not None:
        sys.exit(1)
