"""Reproducible complete-game attempts that stop at missing rule handlers.

Current attempts can set up/deal the real game and sometimes resolve forced
initiative. They deliberately do not substitute the old restricted candidate
provider for the actual paper bot. No completed games are emitted by this
milestone. The saved private state supports later faithful continuation.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Iterable

from .graph import MapGraph, GraphNotReady, source_hashes as graph_hashes
from .state import new_1861_state, WorldState, RulesBlocked
from .turns import TurnDriver, CAMPAIGNS
from .controller import initialize_dispatches, prepare_normal_dispatch, policy_view

ROOT = Path(__file__).resolve().parents[2]
ENGINE_VERSION = '0.1.0-foundation'
CLASSIFICATIONS = frozenset({'unsupported_rule', 'source_ambiguity', 'illegal_transition',
                             'engine_error', 'truncated', 'completed_game'})


def canonical_hash(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class Journal:
    """Hash-chained audit records; neither an action generator nor rules proof."""
    def __init__(self):
        self.records = []

    def append(self, kind: str, before: str | None, after: str, details: dict | None = None):
        row = {'sequence': len(self.records), 'kind': kind, 'before_state': before,
               'after_state': after, 'details': deepcopy(details or {}),
               'previous_record': self.records[-1]['record_hash'] if self.records else None}
        row['record_hash'] = canonical_hash(row)
        self.records.append(row)

    @staticmethod
    def validate(records: list[dict]):
        previous = None
        previous_state = None
        for index, original in enumerate(records):
            row = deepcopy(original)
            digest = row.pop('record_hash')
            if digest != canonical_hash(row) or row['sequence'] != index or row['previous_record'] != previous:
                raise ValueError('Audit record chain has changed')
            if index and row['before_state'] != previous_state:
                raise ValueError('State transition chain is discontinuous')
            previous, previous_state = digest, row['after_state']


def input_hashes(root: Path = ROOT) -> dict[str, str]:
    paths = ['data/rules_profile.json', 'data/module_cards.json', 'data/module_generals.json',
             'data/dispatch_decks.json', 'data/event_policy.json',
             'docs/DESIGN_SPECIFICATION.md', 'docs/FORCE_PROCEDURE.md',
             'scripts/run_operator_pilot.py',
             'scripts/operator_campaign_choices.py',
             'src/policy.py', 'src/combat.py', 'src/phase_math.py',
             'data/simulation/rules_coverage.json', 'data/simulation/event_coverage.json']
    paths += [p.relative_to(root).as_posix() for p in sorted((root / 'src/simulation').glob('*.py'))]
    paths += [p.relative_to(root).as_posix() for p in sorted((root / 'data/simulation').glob('*.json'))
              if p.relative_to(root).as_posix() not in paths]
    result = {p: sha256((root / p).read_bytes()).hexdigest() for p in paths if (root / p).exists()}
    result.update(graph_hashes(root))
    return result


def coverage_snapshot(root: Path = ROOT) -> dict:
    result = {'full_game_ready': False,
              'note': 'Component/source coverage does not establish a complete game engine'}
    for name in ('rules_coverage.json', 'event_coverage.json'):
        path = root / 'data/simulation' / name
        if not path.exists():
            result[name] = {'status': 'missing'}
            continue
        data = json.loads(path.read_text())
        if name == 'rules_coverage.json':
            systems = data.get('systems', [])
            result[name] = {'systems': len(systems), 'status_counts': dict(Counter(x['status'] for x in systems)),
                            'blocked': [{'id': x['id'], 'name': x['name']} for x in systems if x['status'] == 'blocked']}
        else:
            result[name] = {'counts': data['counts'], 'scope': data['scope']}
    try:
        result['map'] = MapGraph.load(root).manifest()
    except GraphNotReady as exc:
        result['map'] = {'status': 'missing', 'reason': str(exc)}
    return result


def attach_known_map_properties(state: WorldState, graph: MapGraph) -> None:
    """Populate already-transcribed factual fields; unknown remains None.

    This never certifies a route, supply or movement rule. Every edge still
    needs its actual movement/crossing/force handler.
    """
    for name, node in graph.nodes.items():
        properties = node.get('properties', {})
        if properties.get('resource_value') is not None:
            state.spaces[name].resource_value = properties['resource_value']
        if properties.get('coastal_fort') is not None:
            state.spaces[name].coastal_fort = properties['coastal_fort']
    state.coverage['map'] = {'source': 'Supplied2014 map, full2024physical parity unverified',
                             'node_properties_attached': len(graph.nodes),
                             'legal_routes_certified': False}
    state.validate()


def start_attempt(seed: int, *, scenario: str = '1861', root: Path = ROOT) -> dict:
    """Start a real seed and save the exact first unsupported decision.

    No held card is secretly downgraded to an implemented event/OC. The old
    restricted action menu is not a substitute for the actual bot's choices.
    """
    if type(seed) is not int:
        raise ValueError('Seed must be an integer')
    state = new_1861_state(seed, scenario)
    initialize_dispatches(state)
    journal = Journal()
    graph = None
    try:
        graph = MapGraph.load(root)
        attach_known_map_properties(state, graph)
    except GraphNotReady:
        # A missing graph does not prevent recording the correct setup/deal.
        # It will remain an explicit blocker before any action is selected.
        pass
    initial = state.to_dict()
    journal.append('setup', None, state.canonical_hash(),
                   {'scenario': scenario, 'turn': 1, 'infantry': {s: state.total_infantry(s) for s in ('USA', 'CSA')},
                    'note': 'Spring1861 skips the whole Reinforcement Phase; no bonus arrivals'})
    driver = TurnDriver(state)
    classification, halt = 'unsupported_rule', None
    try:
        before = state.canonical_hash()
        driver.deal()
        journal.append('strategy_deal', before, state.canonical_hash(),
                       {'actual_hand_counts': {s: len(state.hands[s]) for s in ('USA', 'CSA')},
                        'deal_convention': 'alternatingUSA/CSA; actual130-card deck', 'completed_games': 0})
        held_campaigns = sorted(CAMPAIGNS.intersection(state.hands['CSA']))
        if held_campaigns:
            raise RulesBlocked('Confederate initiative preference needs full public threat/objective assessment',
                               subsystem='initiative_policy', details={
                                   'own_held_campaigns': held_campaigns,
                                   'no_fallback': 'Do not silently let Union go first to hide an unimplemented decision'})
        before = state.canonical_hash()
        driver.choose_first('USA')
        journal.append('initiative', before, state.canonical_hash(),
                       {'first_side': 'USA', 'reason': 'CSA holds no Campaign;3.31 default is forced'})
        before = state.canonical_hash()
        current = prepare_normal_dispatch(state)
        journal.append('normal_dispatch', before, state.canonical_hash(),
                       {'side': state.current_side, 'face_up_dispatch': current,
                        'note': 'Pending normal round only; no extra Strategy card or action'})
        raise RulesBlocked('Actual paper-bot legal candidate generation is not implemented for the full board',
                           subsystem='legal_candidate_generation', details={
                               'side': state.current_side,
                               'missing': ['Full force/route/LOC eligibility', 'Public emergency and target enumeration',
                                           'All relevant event/interrupt/Campaign effects', 'Full phase and terminal adjudication'],
                               'no_fallback': 'No restricted menu, arbitrary discard, skipped event or invented pass'})
    except RulesBlocked as exc:
        halt = exc.to_dict()
    except ValueError as exc:
        classification = 'illegal_transition'
        halt = {'message': str(exc), 'subsystem': 'state_or_transition_invariant', 'details': {}}
    except Exception as exc:
        classification = 'engine_error'
        halt = {'message': f'{type(exc).__name__}: {exc}', 'subsystem': 'unexpected_engine_error', 'details': {}}
    journal.append('halt', state.canonical_hash(), state.canonical_hash(),
                   {'classification': classification, **halt})
    Journal.validate(journal.records)
    return {
        'schema': 1, 'engine_version': ENGINE_VERSION, 'scenario': scenario, 'seed': seed,
        'rng_replay': {'implementation': 'Python random.Random; Strategy seed and separate salted dice/general/Dispatch streams',
                       'scope': 'Replay with this engine or its private saved state; JavaScript helper seeds use a different scheme'},
        'classification': classification, 'completed': False, 'countable_complete_game': False,
        'winner': None, 'audit_status': 'incomplete', 'completed_turns': 0, 'normal_plays_completed': 0,
        'halt': halt, 'journal': journal.records,
        'initial_private_replay_state': initial, 'final_private_replay_state': state.to_dict(),
        'next_policy_view': policy_view(state, state.current_side or 'CSA'),
        'coverage': coverage_snapshot(root), 'source_hashes': input_hashes(root),
        'limits': ['An incomplete seeded attempt, not a completed game or a loss',
                   'Private replay snapshots contain both hands and future RNG for audit only; never policy input',
                   'Current normal event adapters and conditional combat are bounded components',
                   'No human-opponent strength, balance, physical playtest or campaign win-rate evidence'],
    }


def summarize_attempts(results: Iterable[dict]) -> dict:
    """Never turn unsupported/failed/truncated attempts into wins or draws."""
    results = list(results)
    classifications = Counter()
    completed = []
    for result in results:
        kind = result['classification']
        if kind not in CLASSIFICATIONS:
            raise ValueError('Unknown result classification')
        classifications[kind] += 1
        if kind == 'completed_game':
            if not (result.get('completed') is True and result.get('countable_complete_game') is True
                    and result.get('audit_status') == 'accepted' and result.get('winner') in {'USA', 'CSA', None}):
                raise ValueError('Incomplete or unaudited game cannot enter win-rate denominator')
            completed.append(result)
        elif result.get('completed') or result.get('winner') is not None:
            raise ValueError('An incomplete attempt cannot carry a game outcome')
    n = len(completed)
    wins = Counter(r['winner'] for r in completed)
    return {'started_attempts': len(results), 'completed_games': n, 'incomplete_attempts': len(results) - n,
            'completion_rate': n / len(results) if results else None,
            'classifications': dict(classifications), 'union_wins': wins['USA'], 'confederate_wins': wins['CSA'],
            'draws': wins[None], 'union_win_rate': wins['USA'] / n if n else None,
            'confederate_win_rate': wins['CSA'] / n if n else None, 'draw_rate': wins[None] / n if n else None,
            'denominator': 'Completed independently accepted games only; unsupported attempts excluded',
            'sampling_limit': 'With incomplete attempts, any completed-game rates describe only the accepted subset; report all aborts and do not infer unconditional win rates',
            'strength_established': False}
