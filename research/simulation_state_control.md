# Simulation Political Control step2 — state control and Mississippi

This adds an executable, atomic state-control component. It still adds **zero complete games**. The full legal-action, event, response, movement, reinforcement and phase path must be supported before any simulated win/loss/draw is counted. The numerical or supplied-position tests below are not full games.

## Interface and actual dependencies

`src/simulation/state_control.py` exposes `resolve_state_control(state, *, resources_clear=None, ports_closed=None, mississippi_control=None, resource_victory_status=None)` and `register_state_control(driver, **conditions)`. It runs only in the actual `political_state` step. Each resolver works on a clone and commits after every required fact and consequence succeeds.

The resource and port predicates receive `(work, state_name)` and return true/false/unknown. They are queried only when the Union meets the relevant original-Confederate state's threshold. Both conditions must hold. A known undestroyed positive-value resource proves the resource condition false; a provider claiming true in contradiction to that actual state blocks. Unknown required conditions block without retaining earlier Border State changes. A known false condition disproves conversion even if the other condition is unknown; unknown is never silently treated asfalse.

The Mississippi predicate receives the changing state and returns true/false/unknown. A real Confederate fort or ironclad in a listed port is a direct12.8 denial witness and needs no speculative negative oracle. If none is known, the actual positive naval-control answer is still required. No missing graph edge or missing callback is promoted to a success.

## Exact political rules implemented

All14 threshold/SW pairs are transcribed from2024 section12.1.4: MO7/10, KY7/10, WV4/5, TN13/10, AR6/5, TX3/7, LA6/7, MS10/7, AL9/7, GA12/15, FL5/5, NC10/7, SC9/7 and VA14/15. Each Union-controlled Shenandoah space counts twice toward Virginia's threshold under8.43.

The first side gaining a Border State receives its own actualSW value. The opponent does not lose that value merely from first control. Enemy PC markers are removed except where protected by enemySP or forts. As an explicit bot choice the optional friendly fill is made in all literal empty spaces; it does not place a marker for an occupied cavalry brigade. Friendly occupied infantry spaces should already have resolved their supplied conversion in step1. The current handler preserves this empty-space distinction.

An explicit `WorldState.border_first_control` remembers the first winner independently of current control. A Union-first Border State stays Union-controlled permanently. After CSA-first control, a later Union threshold converts it and causes the actualUnion gain/CSA loss; it receives no repeat first-control fill and does not become an originalUnionState for17.3 cancellation purposes. Original Confederate states require the threshold and destroyed-resource/closed-port predicates; capture causes only the actualCSA SW loss and is irreversible.

OriginalUnionState penalties use exactly the originalUnion states, not converted Confederate or Border States. Three or more actualConfederate-controlled spaces cause5UnionSW loss and5ConfederateSW gain per qualifying state eachturn. No immediate reinforcementSP is removed here; the state-capital reduction belongs in the actual reinforcement step.

The24 source-listed Mississippi ports are checked. The real one-time gain is10UnionSW, with normal12.4 direction arithmetic. Hunley and torpedoes are not invented naval-control denials. The award flag prevents repeat farming and remains earned after later Confederate recapture. Foreign Intervention has no special cancellation of this bonus.

Step2SW effects are collected for each affected faction and ordered under12.4. The bot compares the two ordinary legal sign-group orders through the actual known laterFall weariness/guilt tail, rather than maximizing only the intermediate step total. The104(+) with+5/−5 witness chooses loss-first in Summer, ending103(+); inFall it chooses gain-first, ending101(−) atstep2 and96(−) after actualweariness, instead of the alternate95(−). No extraSW is invented by these choices. ActualCampaign17.21 step2 endings stop before step3; resource-victory completion still needs its fullterminal adapter.

## Save/history contract

`border_first_control` has explicitUSA/CSA/neutral values for allthree Border States. It appears in policy views because first-control history ispublic. Loading a legacy state with allthree stillneutral safely creates neutral history. Loading an already-controlled Border State without the history raises a migration blocker. It is not inferred from current owner: a presentUnion state may have been CSA-first. A Union-first state cannot be loaded as currentlyConfederate, and controlled states do not silently become uncontrolled.

## Validation and correction

Run:

```sh
python3 -m unittest discover -s tests/simulation -p 'test_state_control.py' -v
```

**18 tests passed**. They cover the complete14-row table and24-port list; first Union/CSA Border capture; enemySP protection; literal empty-space/cavalry behavior; permanent Union-first control; later Union conversion after CSA-first; true/false/unknown resource/port conjunctions; irreversible original-Confederate control; Virginia weighting; repeated originalUnionState penalties; exact mixed-SW ordering throughFall; Mississippi proof/unknown/one-time behavior; Hunley/torpedo versusironclad; actual step2Campaign zero ending; and history-safe save migration.

A self-audit found that an initial predicate-only implementation could accept `resources_clear=True` while the actualstate still contained undestroyedMarshall orRichmond. The guard now rejects that contradiction. Positive constructed fixtures explicitly mark the already-destroyed resource rather than pretending its earlier PC/destruction effects occurred through a boolean. These fixtures supply currentSW values and do not claim prior played histories.

The35 state/card tests also passed after adding the historyfield. An independent review subsequently passed13 targeted numeric/full-world tests against the final resource guard. It independently read the printed39 table, all14 threshold/value rows, the24-port list, history/migration, mixedFall ordering, actualstep2 endings and predicate rollback. Its separate report and receipt are `research/simulation_state_control_review.md` and `evidence/simulation/state_control_review_receipt.json`. This is bounded phase review, not complete-game validation.

Primary source: [GMT2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), sections3.42step2,8.43,12.1–12.4,12.8–12.9 and17.3. Local sourceSHA4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4. Exact physical map/card equivalence remains the declared separate source-profile limit.

## Current limitations

The resource/port/naval predicates are explicit dependencies, not a complete rules engine hidden behind a boolean. The liveSupplyResolver and its actual completeness limits must be used for game runs. Complete controls must be reached through real previous actions and phases; setting up a boundary position does not become a simulated game. The handler does not replace earlier capital flight/PC capture/resource effects, laterfort-return timing or unimplemented reinforcement/strategic movement. Full-game count and empirical competitive strength remain unestablished.

## Source hashes

- `src/simulation/state.py`: `425ca7d89ea945438ea726660fc80b5863c0d062d08ed39617a4304bb3623a88`
- `src/simulation/state_control.py`: `a683d9fb545304378e8f384a38536765c5df8e41df05f5b9afdb91058380b780`
- `tests/simulation/test_state_control.py`: `13cef5677770b10e00d0e3f137e3fe23fa2ca531f23ea0b2fdedd717c9c904b4`
