# Normal OC political placement adapter

`src/simulation/political_action.py` now executes a bounded real normal OC political action through the actual `WorldState` and `TurnDriver`. It converts only the explicitly ordered target list, spends one actual held card and preserves atomic rollback. It never calls the all-board Political Control Phase converter, supplies a movement action or adds an SP/card/SW bonus. This is one supported action family for the developing full-game engine; no complete game or campaign win rate is produced.

## API and information boundary

- `prepare_political_oc(state,side,card_number,targets)` returns an immutable `PoliticalOCPlan` tied to the exact pre-payment state, actual source face and post-reservation clone. It does not cache LOC decisions before earlier conversions.
- `play_prepared_political_oc(driver,plan,loc,resource_values=None,resource_victory_status=None)` rechecks the source/payment binding and commits through `TurnDriver` only after every supported effect succeeds.
- `play_political_oc(driver,side,card_number,targets,loc=None,...)` combines those steps.

The LOC callback signature is `(current_work_state,side,target)->SupplyResult`. It must query the live uncommitted clone. A positive result requires a nonempty named path beginning at the target and ending at its source. Unknown blocks, certified out-of-supply rejects, and bare `True` is refused rather than assuming all units supplied. Query callbacks must be pure; mutating board/cards/RNG/log state is detected and blocks the whole operation. Private full-state hashes are engine integrity bindings, not opposing hand identities supplied to a policy.

## Implemented source contracts

| Rule | Actual behavior |
|---|---|
| 4.1F /11.3 | One normal OC from the acting faction's actual hand; real OPS and actual Strategy alternation/discard are enforced by `TurnDriver` |
| 11.3A | A selected target needs friendly in-supply infantry, or a genuinely neutral Border-State space without PC, enemy SP or fort; cavalry is not counted as infantry |
| 11.3B | A government in flight prohibits OC PC. During a legal Strategy sequence a captured government cannot return before the Political Control Phase, so the actual missing capital is the relevant gate |
| 11.3C | Distinct targets only; redundant already-controlled targets remain outside this useful-placement adapter rather than silently spending markers on unrelated spaces |
| 8.1/11.3A | Targets are assessed in the provided order after all earlier selected placements, so a real three-space LOC chain can become eligible dynamically |
| 12.2 /12.4 | A newly controlled undestroyed Confederate resource causes its actual printed Union gain/CSA loss and ordinary fortune changes; destruction is recorded once and not repaired by recapture |
| 6.84 /12.11 | A newly Union-controlled port flips its actually ungarrisoned Confederate guarding coastal fort, with actual fort SW; an occupied fort is not converted for free |
| 6.7 | Known Confederate naval weapons are removed when an actual Union PC is placed; their removal supplies no invented SW |
| 17.21 | A completed supported normal operation uses the real Campaign instant CSA-SW checkpoint under `after_effect`, distinct from the Political Control Phase step checkpoint |

Enemy SP, an unresolved occupied enemy government/general/counter-fort, unknown component resource identity, unsupported naval-weapon identity/owner or unsupported coastal recapture blocks before committing. No forced-removal or fort destruction is invented to repair an earlier unresolved movement effect. Direct enemy coastal-fort PC conversion is supported only for Union capture; uncertain Confederate recapture consequences remain blocked.

## Explicit partial coverage

The first scope supports **exactly the card's OC count** in selected targets. More targets are invalid payment; fewer targets raise `RulesBlocked` with subsystem`partial_pc_spending`. This does not assert that fewer-than-OPS use is forbidden by the real game: section11.3's number/value wording has not yet supplied an explicit confirmed partial-spending interpretation for this executor. A future verified extension can enlarge its legal menu.

The adapter does not generate the paper bot's complete political choices, manage its objective clock, implement EC PC effects, remove enemy PC using cavalry's distinct5.53 operation, move units, replace capitals, conduct battles or implement all Special/RedRiver effects. The real driver preserves mandatory Emancipation/ForeignIntervention timing, while Union RedRiver cannot enter this action without its separate printed-consequence handler.

Outside the Political Control Phase the17.21 zero-SW condition is instant. If an earlier marker would end the Campaign before later selected markers, or resource destruction reaches zero before an unresolved associated-fort capture, this initial adapter raises atomic`mid_operation_victory`. It does not continue applying markers after an instant ending or pretend that the Political Control Phase's special end-of-step timing applies to a normal OC. A future independently checked prefix-ending adapter is needed for those branches. A final single fully resolved target can commit a known actual17.21 ending. Potential17.22 resource/port endings still block when their actual complete status or terminal handler is unavailable.

## Executed checks

Run `python3 -m unittest tests.simulation.test_political_action -v`. **All21 tests pass.** They cover:

- An actual1OC15 Fisher conversion after a declared one-infantry landing, real sea-facing-coastal LOC, Union98−→101+/CSA100+→96−, real card/round payment and an unselected occupied Pulaski remaining unconverted.
- Three neutral Border markers from one actual3OC12, and a separate three-infantry enemy-PC chain Falmouth→Lexington→Frankfort using the actual map/SupplyResolver against the live changing clone.
- A later unknown target rolling back earlier conversions and the real payment; stale/tampered plans, pure-query enforcement and unavailable metadata.
- Actual Atlanta5 resource destruction/fortune and no second resource award from a separately constructed recapture position.
- Actual land LOC into Savannah through a declared friendly corridor, with known printed non-resource value0; port conversion triggers empty Pulaski capture. The guarded, enemy-PC mainland port is not invented as its own sea supply source.
- Known torpedo/Hunley removal, absent capital, enemy occupancy, cavalry-only enemy-PC target, duplicate/empty/over-budget targets, partial-spending gap, RedRiver and unresolved counter-fort/CSA coastal capture.
- Mandatory Emancipation precedence, actual final single-target17.21 ending and two distinct mid-operation/pending-derived-capture endings blocked atomically.

These are constructed action/effect positions, not reconstructions of their complete preceding movement, deals, reinforcements or campaigns. Early test development exposed an unknown Savannah non-resource value in the raw state; the fixture now supplies the actual traced-map value0 rather than changing production to assume zero. Manual occupied-port LOC stubs were replaced by actual land-corridor supply witnesses. The CSA coastal-block test uses a real1OC5 and verifies the intended`coastal_recapture` blocker, avoiding a false pass caused by partial OPS use. Reused phase checkpoint logic had a phase-specific human-readable reason; the normal adapter now labels its actual normal OC timing without changing the predicate.

An independent reviewer owns the separate political-action review files. Production ownership of this module/tests/report remains separate from that review. Full scenario/campaign admission remains fail-closed until the other required rule systems and legal choices are implemented.


## Independent input-order finding and postfix

The independent reviewer reproduced an input-order defect: accepting an unordered three-target set produced different prepared orders under Python hash seeds1 and2, which can change sequential LOC eligibility. The adapter now requires an ordered Sequence and rejects sets/mappings before any payment or effect. A dedicated atomic-input regression was added; the supplied twenty-one tests pass. The independent reviewer retains the pre-fix two-process evidence and separate postfix checks. This is an API/sequence-integrity correction, not a changed human action permission or a claimed game result.

## Independent final review

The separate reviewer accepted production SHA256`809d5b412f538eceda12dd4c180338a16cdffbf45a2c180d948d2721497e16d7` after17 independent tests. Its own report/assertions/receipt are `research/simulation_political_action_review.md` and `evidence/simulation/political_action_review*`. The review confirms the source-bound single/multi-PC effects, live LOC sequence, actual payment/turn handling, atomic blockers and corrected ordered input. Its additional Columbus,GA3-resource plus empty-Gadson/weapon case produces actual Union106+/CSA93− while an unselected Fisher is untouched. A reviewer fixture initially added a fort counter without decrementing the available pool; correcting that setup preserved actual counter conservation and revealed no production bug. No additional full-game claim follows from these38 author/independent tests.
