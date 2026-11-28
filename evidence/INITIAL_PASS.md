# Initial development pass

This records the first checkpoint of Taylor's ten-hour design window, not the morning completion report. Current scope is an original two-faction card-driven paper policy with a draw/bookkeeping helper. It preserves actual human rules and resources. The complete game is still resolved on the physical board by the operator.

## Produced

- 24 Union and24 Confederate original Dispatch cards.
- Original guidance for all130 real Strategy card identities and42 target routines.
- Rules and quantitative movement/force/guard/arrival procedures, five constructed legal worked positions and a sourced opening fragment.
- A normal-decision ranking harness using only public context and the bot's actual hand. Full candidate legality is external.
- A conditional battle evaluator separating formal winner, survivors and occupation. It receives final DRMs; it does not calculate legal routes or full operation odds.
- Five printable PDFs and an offline Dispatch drawer, event lookup, objective note, Undo and save/load.
- Independent source/rules/design reviews, reproducibility tools, raw component evidence and explicit unsupported boundaries.

## Confirmed corrections during initial review

Emancipation precedence, compulsory-action priority over strategy preferences, no invented pass in hopeless positions, correct lowest-adequate-OC/enemy-event ordering, Campaign real-card/component safeguards, exact exhausted-deck recovery, no voluntary capital relocation, blinded simultaneous general arrivals, proactive CSA command cards, live-objective follow-through, public opponent hand-count timing and capture-versus-battle-win distinction. The evidence retains the original reproductions instead of rewriting them as if they never failed.

## Validation and meaning

At this checkpoint64 unit cases and8 independently written policy assertions pass; the actual shipped JavaScript passes151 bookkeeping/lookup checks in a minimal DOM. These figures are distinct checks and include no full games. The combat tests also enumerate the small conditional sweeps recorded in `combat_validation.md`; the overlaps are described there. `SNAPSHOT_VERIFICATION.json` pins the actual current outputs and counts.

All five PDFs are rebuilt in independent directories and compared byte for byte. Deck PDFs contain exactly24 unique faction IDs each; the event guide contains all130 unique numbered entries. Rendered pages and selected full-size tables/cards were inspected; screenshots/renders are transient review material, not deliverables.

Full campaigns:0. Physical tabletop playtests:0. Complete event-execution tests: not done. Map adjacency is not modeled. Real-browser checks remain unverified because the local browser is absent and the cloud file URL was policy-blocked; no alternate protocol workaround was attempted. The actual-JavaScript DOM checks do not establish mobile layout, native files, storage or screen-reader behavior.

## Remaining priority

Strength, coherence and workload now matter more than additional similar component counts. Test concrete legal counterplay, all required choices and whole-turn accounting. A paper battle aid is needed to reduce36-pair manual work. Resolve the recorded source/edition ambiguities conservatively and explicitly. Do not advertise a calibrated difficulty, autonomous complete game engine or release readiness before the evidence supports it.
