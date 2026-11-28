# Pass25 — independent metrics postfix review

**The frozen patch correctly reports one completed operator1861 scenario and changes no game position or accepted action. No blocker was found.** Thirty-two bounded independent checks pass. The result remains the same previously audited13.2 draw; replay creates zero new samples, automated games remain zero, and full Campaigns remain zero.

The [independent audit](../evidence/pass25/metrics_independent_review.py), [result](../evidence/pass25/metrics_independent_review.json) and [pre-freeze baseline](../evidence/pass25/metrics_independent_baseline.json) are separate from the writer's reconciliation evidence. Execution began only after root explicitly approved the four-file writer freeze. The reviewer ran reporting helpers and read-only historical guards, not `main`, `replay`, `apply_choice`, any phase/action, a historical checker replay or the full unit suite. No production source, data, policy, metrics or shared artifact was written by this reviewer.

## Correct completion and normal-play counts

| Recorded prefix | Completed operator scenarios / complete games | Current-turn normal plays | Lifetime normal plays | Automated / full Campaigns / new replay samples |
| --- | --- | --- | --- | --- |
|14, ongoing Summer reinforcement |0 /0 |0 |8 |0 /0 /0 |
|38, ongoing Fall reinforcement |0 /0 |0 |17 |0 /0 /0 |
|62, actual valid13.2 terminal draw |1 /1 |11 |28 |0 /0 /0 |

The partial-prefix public wrappers link exactly to the next accepted row's public hash and opaque before-state hash. Their old `normal_round` counters still describe the preceding completed turn; they are not new-turn normal plays and do not constitute completed scenarios. The new helper correctly counts current-turn normal log entries separately from the lifetime accepted normal-play count.

There are30 accepted `play` commands, including initiative records23/45, hence28 normal card plays. Records1–4 retain their original missing `command` field and are counted with the original replayer's `play` default; no historical row was edited to manufacture that count. The terminal helper also requires a valid terminal predicate and an exact match to the final accepted after-state. It does not trust a terminal flag or stale top-level count alone.

Two repeated reporting calls produce identical metrics and mutate neither their public/count-only facade nor the supplied history. Ongoing prefixes derive zero completion even when the supplied top-level completion metadata is deliberately stale at one. Seven malformed/ambiguous/unrecorded terminal claims fail closed: wrong winner, wrong turn, unreached phase, bare terminal flag, simultaneous scenario conditions, missing accepted final record and mismatching final accepted-state hash. No synthetic scenario was played.

## Exact world/action preservation

The terminal world remains byte-identical to `pre_metrics_terminal/private_state.json`, SHA256 `74ab1dd2a7dbf47b0623f14a148a47e7b75d5da583e8d5b87171be1192358f39`. Its opaque source-canonical hash remains `d06592bfd707e058d740a2429ae8d43f4805ea1212b6d70836550f7d6f411a19`, including all private fields without exposing their values. Both current public files retain their complete bytes, view hashes and key sets. No metrics fields enter either policy view.

The exact62 accepted rows—including choices, receipts, before/after hashes, historical source pins and missing fields—retain canonical list hash `e5b16c1403d5b59023d0cfaa9fa9fa7584c19fcf0687e46cc5b380a34408628b`. Journal differences are confined to the seven derived top-level metric fields. Existing seed, scope, limits and source-at-start metadata are not restamped. Fresh replay metadata describes that same accepted trace and reports `new_games_from_replay:0`.

All saved-v19 game/input source pins except the explicitly approved reporting runner remain exact. The complete `apply_choice` and file-writing function ASTs are unchanged. The replay's reconstruction/checking prefix and the main initialization/action/phase/rollback/public-export code are unchanged. The only new runner function is `operator_metrics`; later additions propagate its derived counts into journal-top, CLI and replay metadata. No rules, WorldState, action executor, normal clock, hand, dice/general RNG, deck or policy decision was changed.

Private files were used only for whole-file/canonical opaque hashes and normal-log `kind`/`turn` count fields. The helper received public terminal facts, those count fields and an opaque accepted-state hash. No WorldState instance was constructed from private data, and no hand/deck/future-random values were inspected.

## Narrow frozen source change

| File | Frozen postfix SHA prefix | Scope inspected |
| --- | --- | --- |
| `scripts/run_operator_pilot.py` | `c78b8a1f7f75` | Pure derived counts and reporting propagation. |
| `scripts/verify_pass13.py` | `28a109a5b112` | Propagate recorded operator completion; preserve unattended/Campaign/new-sample zero; fresh61 outputs in Pass25. |
| `scripts/verify.py` | `ba5e335a3e26` | Report the operator completion distinctly from component checks and unattended studies. |
| `scripts/recheck_legacy84.py` | `eb2616291ccf` | Add one exact reporting-runner source qualification and redirect fresh output; retain strict old artifacts. |

The full exact old/new hashes are bound in the independent JSON. The new operator source is checked against root's explicitly approved full SHA, not a prefix or wildcard. Planned unattended-study counts and data are not promoted by this operator completion.

## Historical61 guard remains strict

The guard accepts exactly two source-version exceptions: old operator `c9d53f73…` from its exact saved-v19 source to approved `c78b8a1f…`, and old naval `10a151a7…` from its exact saved-v18 copy to the already qualified `a18b4765…`. Every other historical source/fixture pin and frozen artifact remains enforced. The whole Pass15 and Pass23 artifact file sets and bytes match the independent pre-freeze manifest; neither was restamped.

Fresh same61 output paths are exclusively Pass25. Read-only validation confirms that the writer's fresh receipt uses the exact frozen checker, same61 check identities/order/results, current source/fixture hashes, two qualified exceptions and zero new/completed games from that historical partial replay. This reviewer did not execute that checker again.

The AST output redirect changes exactly one receipt-path literal; reversing that literal recovers the entire frozen checker AST. Eight in-memory file/hash mismatches are rejected, covering current runner/naval, both exact old baselines, checker, historical receipt, verification artifact and a non-exception source. Both changed historical old-source pins are also rejected. These negative fixtures write no protected file and execute no recorded game.

## Frozen limits

The earlier rules/source ending audit established the same actual draw before this patch. This review establishes faithful completion bookkeeping and strict historical qualification; it does not create another trial or an independent rules engine. Root's full verifier/clean rebuild and coherent save are separate follow-up checks. They may regenerate current replay and Pass25 fresh61 metadata without altering the frozen independent proof or adding samples. No win-rate, balance, difficulty, autonomous-game or full-Campaign claim follows from these changes.
