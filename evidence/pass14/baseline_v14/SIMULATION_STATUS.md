# Complete-game simulation development

**There are zero completed scenarios, campaigns or automated games, and no win rates.** The engine executes substantially more real rules, but full autonomous paper-bot decision construction remains incomplete. Pass13 does not change the printable rules, decks or draw helper.

## Actual results

| Measure | Evidence |
| --- | --- |
| Complete bot-played1861 scenarios / campaigns | 0 / 0 |
| Automated games / purposeful-opponent matchup games | 0 / 0 |
| Original automatic starts | Seeds1 and2; both stop before board play |
| Earlier human-scripted kernel turn | One Spring1861 turn using seed1; not a bot game |
| New operator-driven paper-bot pilot | Same seed1 continuation: eight paid normal plays and six mandatory Spring phases |
| Current pilot position | Summer1861, before Union reinforcement StepA |
| Current infantry / SW | USA17 / CSA15 infantry; both103(+)SW |
| Current-source pilot replay | All14 records reproduce exact receipts, private state hashes and continuation |
| Full project verification |650 unit methods pass;7 PDFs rebuilt twice byte-identically;97 separately scoped current review methods |
| Physical playtests / real-browser helper verification | 0 / unverified |

The operator pilot is **not another independent seed, an unattended simulation or a complete scenario**. Separate faction operators receive only their own public position and hand. Private snapshots preserve both hands and RNG for audit, never actor inputs. The selected Division stopped without payment until its real response/movement handler existed, then the unchanged choice executed.

The first Union choice's rejected-combat comparison and target-shortlist notes contained mistakes. Original notes, corrections and independent legality/accounting checks remain preserved; exhaustive conformity of that target construction is not claimed. A later one-SP field package exposed a policy weakness: a supplied foothold can face a certain public counterattack while passing the current sacrifice screen. Fifteen controls support a proposed additional guard. **The guard is not adopted**; baseline choices are preserved.

## Supported profile

GMT2024 core rules and all130 actual Strategy-card identities; module3.5's2014 map and card faces. Full2024 physical map/card-face parity remains unverified. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off. Core6.15 and dated5.93 permissions remain core rules. Hands, payments, movement, SP, actions and SW use human resources without bonuses.

## Executable components and limits

| System | Current support | Remaining dependency |
| --- | --- | --- |
| State/cards/Dispatches |244spaces, actual setup,130-card lifecycle, normal hands, private RNG, real reveals/objective clock | Complete histories and continuing boundary review |
| Map/naval logistics | Road/rail, pressure/navigation network, headwaters, directional bars, coastal guards, positive LOC and real running guns | Full2024 artwork parity, negative proofs and special routes |
| Events | Scalar registry27 complete/5 partial;55 board-event identities with one or more branches; paid responses | Overlapping inventories do not mean all cards complete; relevant branches still block |
| Land/naval | Paid Army/Corps/cavalry/Division operations, allowed pickups/drops, PC, forts/capital; ordinary naval/Foote/Porter | Army transit/merger, temporary organization repairs, Farragut/special Army/Campaign naval branches |
| Battle/reactions | Actual DRM/CRT, casualty/leader/Army effects, interception, prebattle/forced/naval retreats, real130 replacement | Named source questions/organization choices; bounded tactical policy conventions |
| Campaign | Real outer payment, distinct components, cancelled slots, reusable land executor | Complete selected-action/adaptive activation construction, Division/naval slots |
| Reinforcements | Actual regional/state/blockade arrivals, strategic infantry, dated cohorts, blind placement/simultaneous reveal | Full paper phase-choice policy, mixed routes, killed-cavalry SP-return allocation |
| Administration/phases | Relief/reorganization, capital flight/replacement, PC/state/SW, actual attrition and Spring closure | Material unknown branches, final Campaign adjudication, full histories |
| Policy | Own-public-view proposal frontier, ranking and explicit unknowns | Whole-board priorities, complete legal target/route/force packages, staging and all selectors |

The earlier narrow unopposed Division adapter remains separately documented. Live Divisions now use actual interrupts, interception, battle and fort consequences. Late sixth/seventh rail-entry interception behavior is tested and labelled an interpretation of5.81/5.92, not a located designer ruling.

Normal OC political placement still supports its exact-OPS target list; unsupported subsets or capture/ending branches stop. Positive-only LOC does not certify out-of-supply, Washington's northern-rail arrival test or strategic-movement legality.

Material questions remain recorded: Card78 enemy-target scope, land-fort mutual elimination, coastal8.3/9.2 forage, Card105 below-zero commander ratings and simultaneous1861 victory conditions. Unresolved material engine branches block. The paper's declared land-fort inference and conservative Card78 choice stay labelled.

## Evidence and reproduction

Current reviews: `evidence/pass13/current_verification.json`. Full project/artifact check: `evidence/SNAPSHOT_VERIFICATION.json`. Counts are methods/assertions, never games. Original Pass12 receipts/starts are preserved under `evidence/pass13/baseline_v13/`; later checks do not replace their historical scope.

```
python3 scripts/run_operator_pilot.py replay
python3 scripts/simulate.py --readiness
python3 scripts/simulate.py --scenario 1861 --seeds 1 2
python3 -m unittest discover -s tests -v
python3 scripts/verify_pass13.py
python3 scripts/verify.py
```

Automatic starts still stop at complete policy construction; they are not fed a supported-only menu. Operator replay repeats the same choices/sample, not an independent engine or fresh game. Python simulation seeds differ from JavaScript helper seeds.

## Next acceptance gate

Continue Summer/Fall under actual choices, independently audit the1861 ending, then complete autonomous policies before debugging/fresh confirmation studies. The study plan is **planned, not run**. Report attempts, completions and all aborts together; selective unsupported aborts cannot establish unconditional win rates. Difficulty uses decisions, never extra resources.

The physical game remains required. The HTML helper draws Dispatches and supplies references/bookkeeping; it does not manage concealed Strategy hands or run this research engine.
