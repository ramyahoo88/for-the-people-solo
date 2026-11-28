# Pass22 — static 1861 ending review

Frozen source review only. No game state, actual-play journal, actor plan, opposing hand or random state was opened, and no game or existing test was executed. This review does not assess the pilot's result or establish that its endpoint has been reached. Production source and existing tests were not modified.

The official PDF is `research/official_rules_2024.pdf`, SHA256 `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`, matching `data/rules_profile.json`. Its printed pages11–12,39–41,44–45 were extracted directly and checked against `research/rules_2024_layout.txt`. The receipt binds the precise source and test-definition hashes reviewed: [ending_review_static.json](../evidence/pass22/ending_review_static.json). Its [reproducer](../evidence/pass22/ending_review_static.py) reads an explicit static-file allowlist, parses Python AST and existing test definitions, and writes only that receipt. Its fourteen bounded checks concern source structure, not passing runtime tests or played games.

## Correct section and endpoint

**13.1 is setup. The 1861 victory section is13.2, printed p41.** The named short scenario ends at the conclusion of Fall1861, turn3. Sections3.4–3.6 require the final Strategy rounds, capital replacement if required, Political Control steps1–3 and attrition to finish before the normal turn-end scenario score. An empty hand, a desired state-control threshold, or a favorable SW reading during Strategy play is not this endpoint.

| Required order | Source | Relevant ending consequence |
| --- | --- | --- |
| Finish all actual Strategy cards and their required effects/responses |3.32 | No projected remaining play is counted as performed. |
| Change capital segment |3.41,11.22–11.23,12.6 | Resolve actual displacement/replacement SW and legal placement. |
| Political Control step1 |3.42.1,11.1,12.2 | Supplied infantry converts occupation; newly destroyed resources and associated fort effects alter SW. Cavalry does not receive infantry PC-placement permission. |
| Political Control step2 |3.42.2,12.1,12.8 | Adjudicate state control, applicable original-Union-state PC penalties, and any first Mississippi award. |
| Political Control step3 |3.42.3,12.9 | Apply actual Fall Union weariness and conditional post-EP Confederate guilt, with actual SW direction. |
| Attrition, then end of turn |3.5–3.6,9.1–9.2 | Complete required losses and organizational consequences before13.2 scoring. |

`turns.POLITICAL_PHASES` has this order. `administration.resolve_turn_end` requires the `turn_end` phase, scores the named1861 profile only on turn3, and otherwise returns a continuing-turn receipt. `TurnDriver.advance_phase` blocks an unended1861 turn3 instead of advancing to turn4. `WorldState.validate_terminal` separately enforces the13.2 scenario/turn/checkpoint and winner predicates. `services.register_phases` registers the state-control and turn-end handlers. These are source safeguards; a supplied object labelled `turn_end` by itself is not evidence that earlier legal phases occurred.

## Public victory predicates and ties

Let U mean Union control of **all Missouri, Kentucky and West Virginia**, **or** Confederate SW strictly below80. Let C mean Confederate control of **both Missouri and Kentucky**, **or** Union SW strictly below85.

| U | C | Proper13.2 disposition | Existing implementation |
| --- | --- | --- | --- |
| False | False | Draw | `score_1861` returns a draw; terminal adapter stores `DRAW`. |
| True | False | Union victory | `USA`. |
| False | True | Confederate victory | `CSA`. |
| True | True | No verified precedence in the inspected13.2 text | `ScoringAmbiguity`; terminal validator also refuses a claimed winner. |

Equality at CSA80 or USA85 does **not** satisfy the respective SW branch; an independently satisfied control branch still counts. Both conditions true is not covered by treating the result as a normal draw. The printed state-control tie instruction in12.1.4 concerns which side controls a state; it does not resolve simultaneous opposing scenario victory conditions. The Border State resolution code considers a qualifying Union first-control result first, consistent with that state-control tie instruction.

`score_1861` has the exact strict comparisons, all-three/two-state requirements, and simultaneous-condition guard. Existing definitions in `test_victory.py`, `test_administration.py` and `test_state_turns.py` cover these boundaries, the reached-Fall gate, atomic ambiguity rejection, and refusal of bare or false terminal claims. They were inspected, not rerun. No duplicate runtime grid was added.

## Required public history

The final predicate itself needs three **adjudicated state-control flags** and both final integer SW values. The evidence supporting those values needs the public history below.

| Public fact/history | Why it is needed |
| --- | --- |
| `state_control` and `border_first_control` for MO/KY/WV | Raw current PC counts do not replace permanent state-control history. Union-first Border States remain Union-controlled; a CSA-first state can later convert permanently to Union. First acquisition earns only that side's SW value; a later Union conversion of a CSA-first Border State gains the Union value and deducts the Confederate value. |
| Actual phase-space PC, infantry, cavalry, fort and LOC consequences | Step1 occupation can change the counts used in step2. First Border State acquisition also removes/fills PCs with the printed enemy-force/fort exceptions. A future conversion cannot be awarded during the preceding Strategy play. |
| Ordered SW ledger and direction, including card-specific rules | Initial1861 SW is100 each, Union minus and CSA plus (2.7). Ordinary12.4 direction changes add2 to a gain or3 to a loss. Each affected player chooses ordering within the same legal segment/step; effects cannot be moved across steps. Values are not clamped at zero. |
| Permanent resource destruction and actual printed values | Destruction applies once and cannot be repaired by recapture (12.2). Destroyed-resource history supports both the SW ledger and original-Confederate-state conversion prerequisites. |
| Resource/runner-port prerequisites for any otherwise qualifying original Confederate state |12.1.1 requires the threshold plus no surviving resource and no open runner port. A resulting CSA SW loss can affect13.2 even though that state's control is not itself a13.2 border-control condition. Required unknown facts must block. |
| `mississippi_bonus_awarded` plus actual river control if newly claimed | The12.8 Union bonus is once only; current control without history must not create a duplicate gain. |
| Actual emancipation flag and Fall step3 receipt | The Union owes base5 weariness every Fall. The Confederacy owes base5 guilt only after EP; a plus-to-minus change can make the actual loss8. |
| Completed mandatory phase receipts and terminal result fields | A nonambiguous endpoint needs its actual turn3/`turn_end`, winner/rule/reason, and preceding phase evidence. A terminal predicate does not certify a whole prior game. |

The public view already exposes SW/directions, state and first-control flags, resource destruction, Mississippi-award history, EP, turn/phase and terminal result. None of these questions needs an opposing hidden hand or future randomness. Existing state-control/phase tests define the permanent-control, once-only, direction/order and completed-step boundaries; the receipt lists the definitions actually inspected.

## Campaign automatic endings: distinct scope and precedence

Under the Campaign rules17.21, CSA SW at or below zero produces a Union ending; the source explicitly gives the Union a same-phase simultaneous-zero result. During Political Control, the zero-or-less check is at the **end of each of the three completed steps**, and later steps are skipped if terminal. A temporary intermediate value inside an unfinished step is therefore not the completed-step predicate. CSA's greater-than-twice-Union condition is strictly greater and is checked at turn conclusion; the election condition is Union SW below50 at the end of Fall1864. Under17.22, all Confederate resources destroyed **and** all blockade-runner ports closed yields an instant Union ending. Unknown is not true. These rules do not supply a precedence ruling for simultaneous13.2 conditions.

**Short-scenario applicability remains an explicit source-profile question.** General3.6 references automatic victory17.2, while17.2 is specifically headed as Campaign automatic victory and13.2 supplies the short scenario's endpoint. The implementation scopes the17.21/17.22 political checks and17.21 terminal claims to `campaign`; the named1861 profile continues toward its13.2 endpoint. This review does not promote that implementation choice into a newly verified universal ruling, change the profile, or infer a new early short-scenario win. The scope must remain explicit if an otherwise material automatic-condition case is actually reached. The Fall1864 election condition cannot arise within this three-turn scenario.

The complete world-terminal adapters for17.22 and17.3 deliberately remain blocked. Campaign final ten-state/cancellation/SW-equivalent scoring is not the1861 scenario score. These known broader integration limits are not new defects in the narrow13.2 predicate and do not justify an implementation change here.

## Frozen finding

No confirmed implementation fix was found for the narrow, properly reached, nonambiguous13.2 ending. The corrections/limits are documentation-level: cite13.2 rather than13.1, retain simultaneous-scenario ambiguity, state the current short-scenario automatic-victory scope, and require the actual public phase/SW/control history before using the final predicate. Unknown material phase/resource/port facts or simultaneous13.2 conditions remain legitimate blockers if actually reached. The actual ending will require a separate review of its reached public evidence.
