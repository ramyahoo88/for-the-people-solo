# Reporting reconciliation for the completed operator scenario

**PASS: reporting now recognizes the same accepted 1861 operator scenario as one completed scenario/game, with a validated 13.2 DRAW.** It reports zero automated games, zero full Campaign games and zero new games from replay. The actual ending and all game consequences existed before this reporting change.

Only four reporting/provenance scripts changed: `run_operator_pilot.py`, `verify_pass13.py`, `verify.py` and `recheck_legacy84.py`. No game engine, permissions, policy view, action, phase, scoring rule or test method was added or changed. The pre-metrics terminal archive, saved-v19 sources and earlier raw zero-count outputs remain intact. Historical Pass15/Pass23 receipts are not restamped.

## Completion and normal-play counts

The new read-only `operator_metrics` helper calls the existing terminal validator. It counts one only for `game_over`, scenario 1861, turn 3, final `game_over` phase, result rule 13.2 and checkpoint `turn_end`, bound to the exact final accepted record's state hash. A valid draw counts as completed. It derives a 0/1 count rather than incrementing a counter when exporting or replaying.

`complete_games` is explicitly paired with `completed_operator_scenarios`; it does not mean an unattended bot game. `automated_games`, `full_campaigns` and `new_games_from_replay` stay zero. Both verifiers propagate the operator count while preserving the separate foundation/partial-fixture zero counts and the absence of win-rate evidence.

Actual accepted-prefix checks, rather than invented terminal fixtures, establish the boundary:

| Accepted prefix | Actual state turn | Completed operator scenarios | Normal plays in current turn | Lifetime normal plays |
| --- | ---: | ---: | ---: | ---: |
| 14 | 2 | 0 | 0 | 8 |
| 38 | 3 | 0 | 0 | 17 |
| 62, terminal | 3 | 1 | 11 | 28 |

Lifetime counting uses the replay's legacy default `row.get('command','play')`, excluding initiative choices. Thus the four older records lacking `command` are not omitted. Current-turn counting uses the actual turn-stamped `normal` logs: snapshots 14/38 have advanced to the next turn while retaining the preceding turn's normal counters until the next deal. Completed turns, phase records and initiative choices do not create extra normal plays or completed scenarios.

Each helper result is identical on two calls and leaves its entire supplied WorldState hash unchanged. Two actual terminal `show` exports return the same counts and produce identical updated journal bytes. They add no action. Only derived history-top metadata changes; all 62 accepted records and their receipts remain canonically identical. The full private WorldState and both exported public files remain byte-identical to their pre-metrics versions. No metric enters a policy view.

## Replay and historical provenance

The current runner's bookkeeping-only SHA is `c78b8a1f7f7530eb65bd07fc17ed8e36a9aa850e965cb7164ddabc30f9374d00`. Its `apply_choice` function remains byte-identical to old runner `c9d53f73c797c8ed68529fa17b33e4e99e656061a33e1e454e9465674a7613f5`. Full replay of all 62 accepted records passes every original before-state, receipt and after-state comparison, ending at the unchanged hash `d06592bfd707e058d740a2429ae8d43f4805ea1212b6d70836550f7d6f411a19`. Its reporting says one original completed operator scenario and zero new replay games.

The strict legacy84 wrapper now permits exactly two version-bound source differences, each requiring the exact historical source copy:

- Old naval `10a151a7…` from `baseline_v18/naval_actions.py` to the unchanged reviewed current naval `a18b4765…`.
- Old operator runner `c9d53f73…` from `baseline_v19/run_operator_pilot.py` to exact bookkeeping-only `c78b8a1f…`.

Every other historical source/fixture pin and every frozen Pass15 artifact pin remains enforced. The original checker SHA remains `840c20ac…`. Only its one AST output-path literal is redirected, now to distinct **Pass25** outputs. All same 61 assertions and the exact record24 clone replay pass, with unchanged non-timestamp/non-source result fields. That historical partial trace still correctly reports zero completed games; it is not the terminal62 scenario and supplies no new sample.

## Evidence and remaining validation

`evidence/pass25/metrics_reconciliation_check.py` passes the actual-prefix, helper-idempotence, two-export and unchanged-state/record/public-view checks. `metrics_before.json`, `metrics_reconciliation.json` and `metrics_after.json` retain opaque integrity hashes and count results without private future values. Full replay output is `metrics_replay_62_output.txt`. New strict historical outputs are `legacy84_current_receipt.json`, `legacy84_recheck.json` and `legacy84_recheck_output.txt`, all under Pass25.

These reporting checks, full actual replay and same 61-contract historical replay passed. No unit method was added; the coordinator's full 720-method verification and isolated package rebuild remain next. The independent 139-check ending review and old-source exact62 replay preceded this change. This reconciliation adds no gameplay, completed scenario, autonomous evidence or strength sample beyond that one already completed operator-driven 1861 scenario.
