#!/usr/bin/env python3
"""Verify the simulation milestone without manufacturing complete games."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.events import event_coverage
from src.simulation.graph import MapGraph
from src.simulation.runner import start_attempt, summarize_attempts, Journal, input_hashes
from src.simulation.state import WorldState


def run(args, logname):
    result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=120)
    path = ROOT / 'evidence/simulation' / logname
    path.write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f'Failed simulation verification: {args}; see {path}')
    return result.stdout + result.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-unit', action='store_true', help='Parent verifier already ran all tests')
    args = parser.parse_args()
    checks = []
    if args.skip_unit:
        checks.append({'name': 'unit_suite', 'scope': 'Executed by the parent all-project verifier'})
    else:
        output = run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests/simulation', '-v'], 'unit_tests_output.txt')
        checks.append({'name': 'simulation_unit_cases', 'passed': int(re.search(r'Ran (\d+) tests?', output).group(1)), 'failed': 0})

    profile = json.loads((ROOT / 'data/rules_profile.json').read_text())
    assert all(profile[key] is False for key in ('optional_general_capabilities', 'optional_cavalry_replacements',
                                                'railroad_logistics', 'operations_queue'))
    assert not any(profile['faction_bonuses'].values())
    assert profile['strategy_cards']['normal_hands'] and profile['strategy_cards']['extra_bot_strategy_cards'] == 0
    checks.append({'name': 'normal_human_resources_and_declared_profile', 'passed': True})

    graph = MapGraph.load()
    manifest = graph.manifest()
    assert manifest['nodes_recorded'] == manifest['expected_nodes'] == 244
    assert not manifest['missing_nodes'] and not manifest['unknown_node_properties']
    assert not manifest['land_records_with_unknown_endpoint_bars']
    assert all(i['kind'] == 'source_unresolved' for i in manifest['issues'])
    assert manifest['full_game_ready'] is False
    (ROOT / 'evidence/simulation/map_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    checks.append({'name': 'structural_map_inventory', 'nodes': 244,
                   'raw_edge_records': manifest['edge_records'],
                   'distinct_endpoint_pairs': manifest['distinct_endpoint_pairs'],
                   'full_legal_map_certified': False})
    for region, expected in [('east', 18), ('center', 24), ('west', 21)]:
        run([sys.executable, f'evidence/simulation/map_{region}_review_check.py'], f'map_{region}_review_output.txt')
        receipt = json.loads((ROOT / f'evidence/simulation/map_{region}_review_receipt.json').read_text())
        assert len(receipt['checks']) == expected
        # Review scripts deliberately retain the historical visual review at its
        # pinned data hash; this source-free run is not a new artwork audit.
        checks.append({'name': f'retained_{region}_map_review', 'checks': expected,
                       'scope': 'Fresh version-pinned checks; retained independent2014-map visual audit'})

    actual_events = json.loads((ROOT / 'data/simulation/event_coverage.json').read_text())
    assert actual_events == event_coverage()
    assert len(actual_events['events']) == 130
    checks.append({'name': 'real_event_effect_coverage', **actual_events['counts'],
                   'scope': 'Effect-builder coverage, not full event/game execution'})

    run([sys.executable, 'evidence/simulation/core_review_assertions.py'], 'core_review_output.txt')
    core = json.loads((ROOT / 'evidence/simulation/core_review_results.json').read_text())
    assert core['failures'] == core['errors'] == 0
    checks.append({'name': 'independent_kernel_contracts', 'passed': core['tests_run']})
    run([sys.executable, 'evidence/simulation/event_review_assertions.py', '--components-only'], 'event_review_output.txt')
    events = json.loads((ROOT / 'evidence/simulation/event_review_components.json').read_text())
    assert events['failures'] == events['errors'] == 0
    checks.append({'name': 'independent_event_components', 'passed': events['tests_run'],
                   'scope': 'No commercial original reopened; full32-face review retained separately'})

    for label, script, filename, expected in [
        ('independent_supply_phase_contracts', 'supply_phase_review_assertions.py', 'supply_phase_review_results.json', 17),
        ('independent_state_control_contracts', 'state_control_review_assertions.py', 'state_control_review_receipt.json', 13),
        ('independent_controller_contracts', 'controller_review_assertions.py', 'controller_review_receipt.json', 5),
        ('independent_normal_pc_contracts', 'political_action_review_assertions.py', 'political_action_review_receipt.json', 17),
        ('independent_unopposed_division_contracts', 'division_move_review_assertions.py', 'division_move_review_receipt.json', 8),
    ]:
        run([sys.executable, 'evidence/simulation/' + script], label + '_output.txt')
        reviewed = json.loads((ROOT / 'evidence/simulation' / filename).read_text())
        assert reviewed['tests_run'] == expected and reviewed['failures'] == reviewed['errors'] == 0
        checks.append({'name': label, 'passed': expected, 'scope': 'Independent bounded contracts; no full-game claim'})
    results = []
    directory = ROOT / 'evidence/simulation/attempts'
    directory.mkdir(exist_ok=True)
    for seed in (1, 2):
        first, second = start_attempt(seed), start_attempt(seed)
        assert first == second, f'Seed{seed} changed on an identical fresh replay'
        assert first['classification'] == 'unsupported_rule' and not first['completed']
        assert first['winner'] is None and first['normal_plays_completed'] == 0
        Journal.validate(first['journal'])
        restored = WorldState.from_dict(first['final_private_replay_state'])
        assert restored.canonical_hash() == first['journal'][-1]['after_state']
        for secret in ('seed', 'draw_pile', 'rng_state', 'general_rng_state', 'dice_rng_state', 'dispatch_state'):
            assert secret not in first['next_policy_view']
        (directory / f'1861_seed_{seed}.json').write_text(json.dumps(first, indent=2) + '\n')
        results.append(first)
    summary = {'scope': 'Two incomplete seeded setup/deal/initiative/Dispatch attempts, not completed games',
               'scenario': '1861', 'seeds': [1, 2], **summarize_attempts(results),
               'halts': [{'seed': r['seed'], 'halt': r['halt']} for r in results]}
    assert summary['completed_games'] == 0 and summary['union_win_rate'] is None and summary['confederate_win_rate'] is None
    (directory / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    checks.append({'name': 'seeded_attempt_replay_and_stop_contract', 'attempts': 2, 'completed_games': 0,
                   'stops': [r['halt']['subsystem'] for r in results],
                   'scope': 'No restricted-menu substitution or unsupported-card OC fallback'})

    receipt = {'scope': 'Simulation-engine milestone verification; no complete-game or win-rate evidence',
               'passed': True, 'complete_games': 0, 'full_campaigns': 0, 'checks': checks,
               'source_hashes': input_hashes(),
               'limits': ['Full paper-bot priority/action construction, remaining rule branches and phase-choice policies are incomplete',
                          'Positive-only supply and partial phase/action handlers cannot certify full games',
                          'All source graph and event review scopes remain bounded and version-specific',
                          'No physical playtest or real-browser claim']}
    (ROOT / 'evidence/simulation/verification.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'passed': True, 'complete_games': 0, 'checks': len(checks),
                      'started_incomplete_attempts': 2, 'event_effects': actual_events['counts']}, indent=2))


if __name__ == '__main__':
    main()
