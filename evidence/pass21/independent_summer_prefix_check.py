"""Read-only actual33-36 Summer mandatory-phase accounting/primary-rule audit.

No phase is executed/replayed here. It reads immutable032-036 and fixed rows,
checks complete manual deltas, real occupation supply and no repeat stateSW.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.simulation.state import WorldState

OUT = ROOT / 'evidence/pass21'
CHECKS = []


def check(name, condition, detail=None):
    CHECKS.append({'name': name, 'passed': bool(condition), 'detail': detail})
    if not condition:
        raise AssertionError(name)


def digest(p):
    return sha256((ROOT / p).read_bytes()).hexdigest()


def main():
    fixed = ['evidence/pass21/independent_actual_rows33_36.json'] + [
        f'evidence/pass13/operator_pilot/private_after_{i:03}.json' for i in range(32, 37)]
    hashes = {p: digest(p) for p in fixed}
    rows = json.loads((ROOT / fixed[0]).read_text())
    states = {i: json.loads((ROOT / f'evidence/pass13/operator_pilot/private_after_{i:03}.json').read_text())
              for i in range(32, 37)}
    names = ['capital_relocation', 'political_pc', 'political_state', 'political_weariness', 'attrition']
    for offset, row in enumerate(rows):
        i = 33 + offset; before, after = states[i - 1], states[i]
        check(f'Actual{i} is its exact mandatory phase and continuous immutable state chain',
              row['index'] == i and row['command'] == 'phase' and row['choice']['phase_choices'] == {}
              and before['phase'] == names[offset] and after['phase'] == names[offset + 1]
              and WorldState.from_dict(before).canonical_hash() == row['before_state']
              and WorldState.from_dict(after).canonical_hash() == row['after_state'])
        expected = deepcopy(before); expected['phase'] = names[offset + 1]
        if i == 34:
            expected['spaces']['Charleston, WV']['pc'] = 'CSA'
        actual = deepcopy(after); expected.pop('logs'); actual.pop('logs')
        check(f'Actual{i} whole nonlog delta is only prescribed phase/occupation effect', expected == actual)
        check(f'Actual{i} retains prior logs and adds only one phase completion',
              after['logs'][:len(before['logs'])] == before['logs']
              and Counter(x['kind'] for x in after['logs'][len(before['logs']):]) == Counter({'phase_complete': 1}))
    check('Both hands empty and17historicalnormalplays remain throughout mandatory phases',
          all(not any(x['deck']['hands'].values()) and x['normal_round'] == {'USA': 4, 'CSA': 5}
              and x['strategy_round'] == 9 and x['turn'] == 2 and x['scenario'] == '1861'
              for x in states.values()))
    check('Both capitals remain onmap; no replacement/card orSW occurs at33',
          all(v is not None for v in states[32]['capitals'].values())
          and rows[0]['receipt']['details'] == {'placements': [], 'sw_transactions': [], 'supply_checks': []})
    ch = states[33]['spaces']['Charleston, WV']
    check('Charleston alone has eligible hostilePC occupation to convert',
          ch['pc'] == 'USA' and ch['infantry'] == {'USA': 0, 'CSA': 5}
          and rows[1]['receipt']['details']['conversions'] == [{'space': 'Charleston, WV', 'side': 'CSA'}])
    part = json.loads((ROOT / 'data/simulation/map_east.json').read_text())
    edges = part['edges']; before = states[33]
    path = ['Charleston, WV', 'Lewisburg', 'Wytheville', 'Lynchburg', 'Charlottesville', 'Gordonsville', 'Hanover', 'Richmond']
    paired = ['Richmond', 'Drewys Bluff', 'Suffolk', 'Weldon', 'Goldsboro', 'Fayetteville, NC']
    def positive(route):
        for a, b in zip(route, route[1:]):
            if not any({a, b} == {e['a'], e['b']} and set(e['modes']) & {'road', 'rail'}
                       and e.get('river') is None and not any(e['blue_bar_at_endpoints'].values())
                       and e['available_from_turn'] <= 2 for e in edges):
                return False
        return all((before['spaces'][n]['pc'] if before['spaces'][n]['pc'] is not None else before['spaces'][n]['home_side']) in {'CSA', None}
                   and not before['spaces'][n]['infantry']['USA'] and before['spaces'][n]['fort'] != 'USA'
                   for n in route[1:])
    check('Actual34 conversion has independent friendlylandLOC to realpaired resource',
          positive(path) and positive(paired) and all(before['spaces'][n]['resource_value'] > 0
          and not before['spaces'][n]['resource_destroyed'] for n in ('Richmond', 'Fayetteville, NC')), path)
    check('Actual34 does not destroyresource/capturefort/removeCavPCorawardSW',
          all(not rows[1]['receipt']['details'][k] for k in ('resources_destroyed', 'coastal_captures', 'cavalry_pc_removals', 'sw_transactions')))
    def pc_count(index, side, state):
        return sum((x['pc'] if x['pc'] is not None else x['home_side']) == side
                   for x in states[index]['spaces'].values() if x['state'] == state)
    check('Occupation changesWVfrom4USA/3CSAto3USA/4CSAatproperPCstep only',
          (pc_count(33, 'USA', 'West Virginia'), pc_count(33, 'CSA', 'West Virginia')) == (4, 3)
          and (pc_count(34, 'USA', 'West Virginia'), pc_count(34, 'CSA', 'West Virginia')) == (3, 4))
    check('WVretains alreadyfirst-controlledCSA; no repeated first-control5SW',
          all(states[i]['state_control']['West Virginia'] == 'CSA'
              and states[i]['border_first_control']['West Virginia'] == 'CSA' for i in (32, 33, 34, 35, 36))
          and rows[2]['receipt']['details']['state_changes'] == []
          and rows[2]['receipt']['details']['border_pc_changes'] == []
          and rows[2]['receipt']['details']['sw_transactions'] == {'USA': [], 'CSA': []})
    check('Other borderstates do not newlymeet7PCthreshold for either side',
          all(pc_count(34, who, region) < 7 for region in ('Kentucky', 'Missouri') for who in ('USA', 'CSA')))
    check('ActualMississippi denial has physicalColumbusfort and no bonus',
          states[34]['spaces']['Columbus, KY']['fort'] == 'CSA'
          and rows[2]['receipt']['details']['mississippi']['status'] == 'denied'
          and rows[2]['receipt']['details']['mississippi']['witness'] == 'Columbus, KY'
          and not states[35]['mississippi_bonus_awarded'])
    check('Summerturn2doesnotpayFallweariness/guilt evenwhenphasecalled',
          rows[3]['receipt']['details']['transactions'] == []
          and all(states[i]['sw'] == {'USA': {'value': 103, 'direction': '+'},
                                     'CSA': {'value': 103, 'direction': '+'}} for i in states))
    check('All immutable phase/snapshot files remain unchanged', all(digest(p) == h for p, h in hashes.items()))
    return {'input_hashes': hashes, 'independent_conversion_loc': path, 'paired_resource_path': paired,
            'actual_rows_checked': [33, 34, 35, 36], 'phase_executions_or_replays': 0}


if __name__ == '__main__':
    result = {}; error = None
    try:
        result = main()
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)}
    result.update(created_utc=datetime.now(timezone.utc).isoformat(), passed=error is None,
        checks_run=len(CHECKS), checks_passed=sum(x['passed'] for x in CHECKS), checks_failed=sum(not x['passed'] for x in CHECKS),
        checks=CHECKS, error=error, checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        new_historical_actions=0, completed_games=0,
        scope='Read-only actual33-36 phase legality/accounting, not autonomous policy or a complete game')
    (OUT / 'independent_summer_prefix_review.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_run', 'checks_passed', 'checks_failed',
        'error', 'new_historical_actions', 'completed_games')}, indent=2))
    if error is not None:
        sys.exit(1)
