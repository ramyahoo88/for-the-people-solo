#!/usr/bin/env python3
"""Run unattended bot-versus-bot games and summarize them.

Examples:
  python3 scripts/autoplay.py --scenario 1861 --seeds 1 2 3
  python3 scripts/autoplay.py --scenario campaign --start 100 --count 20 --workers 2

Approximate games (the default) are labelled and summarized separately from
strict games. Read docs/AUTOPLAY.md before quoting any result.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _play(job):
    seed, scenario, mode, output = job
    from src.simulation.autoplay import run_game
    result = run_game(seed, scenario=scenario, mode=mode)
    path = Path(output) / f'{scenario}_{mode}_seed_{seed}.json'
    path.write_text(json.dumps(result, indent=1, default=str) + '\n')
    return {k: result[k] for k in ('seed', 'classification', 'completed', 'winner', 'turn_reached',
                                   'phase_reached', 'normal_plays', 'deviations', 'final', 'seconds', 'halt')}


def summarize(rows, scenario, mode):
    completed = [r for r in rows if r['completed']]
    wins = Counter(r['winner'] for r in completed)
    n = len(completed)

    def mean(values):
        return round(statistics.mean(values), 2) if values else None
    deviations = Counter()
    for r in completed:
        deviations.update(r['deviations'])
    return {
        'scope': f'Unattended {mode} bot-versus-bot games; see docs/AUTOPLAY.md for every simplification',
        'scenario': scenario, 'mode': mode,
        'started': len(rows), 'completed': n,
        'halted': [{'seed': r['seed'], 'classification': r['classification'],
                    'turn': r['turn_reached'], 'phase': r['phase_reached'],
                    'message': (r['halt'] or {}).get('message')} for r in rows if not r['completed']],
        'unscored_simultaneous_13_2': sum(r['classification'] == 'unscored_simultaneous_13_2' for r in rows),
        'union_wins': wins['USA'], 'confederate_wins': wins['CSA'], 'draws': wins['DRAW'],
        'union_win_rate': round(wins['USA'] / n, 3) if n else None,
        'confederate_win_rate': round(wins['CSA'] / n, 3) if n else None,
        'draw_rate': round(wins['DRAW'] / n, 3) if n else None,
        'mean_final_sw': {'USA': mean([r['final']['sw']['USA'] for r in completed]),
                          'CSA': mean([r['final']['sw']['CSA'] for r in completed])},
        'mean_final_infantry': {'USA': mean([r['final']['infantry']['USA'] for r in completed]),
                                'CSA': mean([r['final']['infantry']['CSA'] for r in completed])},
        'border_state_control': {state: dict(Counter(str(r['final']['state_control'].get(state)) for r in completed))
                                 for state in ('Missouri', 'Kentucky', 'West Virginia')},
        'mean_normal_plays': mean([r['normal_plays'] for r in completed]),
        'mean_deviations_per_game': {k: round(v / n, 2) for k, v in sorted(deviations.items())} if n else {},
        'mean_seconds_per_game': mean([r['seconds'] for r in rows]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scenario', choices=('1861', 'campaign'), default='1861')
    parser.add_argument('--mode', choices=('approximate', 'strict'), default='approximate')
    parser.add_argument('--seeds', type=int, nargs='*')
    parser.add_argument('--start', type=int, default=1)
    parser.add_argument('--count', type=int, default=4)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--output', type=Path, default=ROOT / 'tmp' / 'autoplay')
    args = parser.parse_args()
    seeds = args.seeds if args.seeds else list(range(args.start, args.start + args.count))
    if len(set(seeds)) != len(seeds):
        parser.error('Repeated seeds are not independent games')
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = [(s, args.scenario, args.mode, str(args.output)) for s in seeds]
    rows = []
    if args.workers > 1:
        with ProcessPoolExecutor(args.workers) as pool:
            for row in pool.map(_play, jobs):
                rows.append(row)
                print(json.dumps({k: row[k] for k in ('seed', 'classification', 'winner', 'normal_plays', 'seconds')}), flush=True)
    else:
        for job in jobs:
            row = _play(job)
            rows.append(row)
            print(json.dumps({k: row[k] for k in ('seed', 'classification', 'winner', 'normal_plays', 'seconds')}), flush=True)
    summary = summarize(rows, args.scenario, args.mode)
    (args.output / f'summary_{args.scenario}_{args.mode}.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
