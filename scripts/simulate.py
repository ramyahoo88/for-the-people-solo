#!/usr/bin/env python3
"""Start auditable full-game attempts; current engine stops at missing rules."""
from pathlib import Path
import argparse
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.runner import start_attempt, summarize_attempts, coverage_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', choices=('1861', 'campaign'), default='1861')
    parser.add_argument('--seeds', type=int, nargs='+', default=[1, 2])
    parser.add_argument('--output', type=Path, default=ROOT / 'evidence/simulation/attempts')
    parser.add_argument('--readiness', action='store_true', help='Print current implemented/blocked coverage only')
    args = parser.parse_args()
    if args.readiness:
        print(json.dumps(coverage_snapshot(), indent=2))
        return
    if len(set(args.seeds)) != len(args.seeds):
        parser.error('Repeated seeds are not independent attempts')
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for seed in args.seeds:
        result = start_attempt(seed, scenario=args.scenario)
        (args.output / f'{args.scenario}_seed_{seed}.json').write_text(json.dumps(result, indent=2) + '\n')
        results.append(result)
    summary = {'scope': 'Full-game simulation engine development; incomplete attempts are not game results',
               'scenario': args.scenario, 'seeds': args.seeds, **summarize_attempts(results),
               'halts': [{'seed': r['seed'], 'classification': r['classification'], 'halt': r['halt']} for r in results]}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
