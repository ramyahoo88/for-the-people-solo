# Pass12 — start genuine complete-game simulation development

The simulation effort now has an executable game-state foundation, source-transcribed map, real card/deck/Dispatch lifecycle, bounded paid events and PC/Division operations, supply proofs and political/attrition components. The current snapshot passes297 all-project unit tests, including191 new simulation tests, and the separately recorded independent contract suites. **It still has zero completed games.**

Taylor explicitly redirected work toward complete-game validation after being told that prior results were component checks and restricted traces. Existing paper rules,48Dispatches,130-card guidance, seven PDFs and helper remain unchanged by this new engine. No public publication occurred.

## What actually ran

| Evidence | Actual outcome | Limit |
| --- | --- | --- |
| Two seeded starts,1/2 | Whole setup, actual4-card hands, initiative, actual setup/normal Dispatch state saved; both halt at full legal candidate generation | No normal board action selected; not games |
| One unique Spring1861 kernel turn | Actual seed1 hands; seven voluntary ordinary discards and real#64EC; eight normal plays and six phases;18USA/12CSAinf;SW103+/100+;122draw/8discard/0removed | Declared human script, not A House Divided choices or a purposeful opponent; next reinforcement handler blocks |
| All-project unit suite |297passed,0failed |106prior unit methods plus191new simulation methods, not297games |
| Source graph |244nodes,432raw records/391endpoint pairs |2014map transcription; full naval/ocean rules and2024physical parity not certified |
| Event coverage |27identities' normal-effect branches complete;5partial;98blocked | Not all-card execution or complete-game fidelity |

The kernel turn is repeated for parity but counted once. Old two restricted policy-generated openings remain separate historical evidence. They are not retroactively called complete games. All win-rate fields remain null; aborted starts are neither losses nor draws. Planned study seeds are explicitly unrun.

## New executable contracts

`src/simulation/state.py` and `turns.py` preserve every Strategy identity across draw/hand/resolving/discard/removal zones, actual4/5/6/7deals, normal alternation, Campaign initiative commitment, response/replacement bookkeeping, Special/RedRiver restrictions and missing-phase stops. Full private state can round-trip RNG; policy views exclude opposite identities, future orders, blind identities and seeds. Blind arrival, first-command designation, cavalry SP conversion and Army/general location/support checks are bounded interfaces; actual cohorts and movement/reinforcement consequences remain incomplete.

`controller.py` uses the actual24-card faction decks, setup response and one fresh normal reveal. Re-entering a pending round cannot flip again. Normal completion advances the inclusive two-play objective clock once, including forced plays/Campaign's outer card; replies/submoves/reveals do not. Corrupt deck identity/side/current/RNG/round metadata is rejected before reveal or policy access. Python replay seeds differ from the JavaScript helper.

`events.py` and `event_adapter.py` prepare and commit the supported ordinary SW/track effects with real payment/disposition, correct fortune arithmetic, naval alternatives and blockade caps. #116 randomness is drawn after reservation inside the uncommitted clone; any failure rolls back cards, board, log and RNG. Known immediate Campaign SW victory ends correctly; the1861short scenario does not inherit an early Campaign ending. Unsupported branches never silently become OC or discarded cards.

`graph.py` preserves parallel routes, endpoint blue bars, dated modes, B&O and special-path metadata. `supply.py` proves actual positive LOCs and records paths/sources. Missing evidence remains unknown, not out of supply. Ordinary LOC is not a strategic-transfer or eastern-arrival rail certificate. Naval pressure and complete negative proofs remain unfinished.

`phases.py` implements scoped occupation, resource/coastal consequences, weariness and attrition with live LOC dependencies and atomic missing-rule stops. `state_control.py` preserves first-Border history, irreversible control, literal14-state thresholds, Shenandoah weighting, recurring original-Union penalties, conditional one-time Mississippi bonus and legal same-step SW ordering through known later Fall effects. External resource/port/naval facts are checked against known state and can remain unsupported.

`political_action.py` executes only the selected normal OCPC targets, with sequential live LOC and real payment. It is explicitly limited to exact-OPS lists; subset spending and certain consequences remain unsupported. `division_move.py` executes certificate-bound ordinary unopposed point-to-point1–3infantry movement, real OC cost,5spaces or7on entirely friendly rail, actual dated edges,5.42territory and end-specific river rules. No pickup, drop, battle, fort/capital capture, unknown response or unsupported organizational consequence is skipped. It requires a typed exact state/route passage certificate, empty opposing hand and bar-specific naval facts; it is not a general response/interception or movement engine.

`victory.py` supplies source-derived numeric predicates. World terminal flags require real supported conditions. Complete histories, integrated17.22/17.3adjudication, the unresolved simultaneous13.2case and faithful whole-board bot choice remain separate gates.

## Independent review and concrete corrections

- Eastern map review added Pittsburgh–Uniontown and Goldsboro–Fayetteville roads. Central review removed a false ColumbusGA–Georgetown rail. Land/coastal transcription scopes are pinned at their exact hashes; river-pressure topology is not accepted by those checks.
- Kernel review caught zero-SP Army acceptance, inconsistent Army locations and an incorrect15SP cap on the whole Army space. A legal Army15plus excess is preserved.
- Event integration now stops the actual immediate Campaign ending. A known unadjudicated ending blocks another normal card.
- The objective clock, corrupt Dispatch snapshot access and accepted-tuple re-entry defects were corrected and independently retested.
- Supply review caught two false sea-source proofs from missing river classification/fort association. Missing facts now remain unknown. Coastal immunity is never substituted for LOC.
- Cavalry PC removal now precedes dependent infantry fixed-point conversion. Unknown attrition facts block only when they can affect actual losses.
- State control refuses a resource-clear assertion contradicting an undestroyed known resource. Ordered target sequences prevent hash-seed-dependent normal PC placement.
- Division crossing queries now pass the exact bar/edge context; Dover's overall Cumberland control cannot stand in for its western Tennessee-side fact.

Original failing receipts, source hashes, fixture/checker corrections and postfix evidence are retained. An Acquia/Aquia checker name error and a constructed fixture missing Border history were checker errors, not game bugs. Reports do not invent pre-fix hashes where none were captured.

Fresh independent suites:17kernel,13source-free event,17supply/phase,13state-control,5controller,17normalPC and8Division methods. The retained full event source audit has14strict tests including the original byte check; rerunning the13component mode does not repeat that visual audit. Map postfix suites18/24/21 bind retained independent source readings. These overlapping bounded suites are not independent games or a universal rules-accuracy percentage.

## Reproducibility and status

Run `python3 scripts/simulate.py --readiness`, `python3 scripts/simulate.py --scenario 1861 --seeds 1 2`, or `python3 scripts/verify_simulation.py`. The complete existing verifier also checks the new layer. Current seven PDFs rebuild twice byte-identically;43copied packet pages and the unchanged helper retain their existing parity checks. The merged packet remains44pages.

The isolated packaged-source check **passed** on candidate archive `9454e8a407eb706586a3b3b19fc205abbc5f26c048a2042e34b06e0a69a6094e`, validating535manifest entries and the complete current verifier without commercial originals. Its actual result is retained in `clean_rebuild.json`; the final archive also includes the later receipt/metadata while code and player artifacts remain unchanged. Same implementation/runtime and packaged metadata do not constitute an independent rules engine. Original commercial map/rules/card faces remain outside the deliverable; strict-source inspections and source-free reruns are distinguished.

The critical next work is full paper-bot legal candidate generation, Army/Corps/cavalry/naval/battle/response/retreat integration, actual arrivals/strategic movement and the remaining relevant event effects. One genuinely complete audited1861scenario must precede debug/confirmation samples and purposeful-opponent win rates. The deadline stops further new scope; incomplete coverage is reported rather than filled with invented games or resources.


Final release-claims review passes14 evidence-consistency checks in `research/simulation_release_claims_review.md`. It rechecked actual log counts, null game rates, kernel/study classification, current source bindings, player-artifact parity and original-module integrity without inventing new test executions. All child sources/reports are frozen. `final_source_parity.json` records93 unchanged source/data/script/test/player files against the clean candidate; later archive additions are review/receipt/checkpoint metadata.
