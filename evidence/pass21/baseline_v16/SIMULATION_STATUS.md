# Complete-game simulation development

**There are zero completed scenarios, campaigns or automated games, and no win rates.** The engine executes substantially more real rules, but full autonomous paper-bot decision construction remains incomplete. Passes13–15 do not change the printable rules, decks or draw helper.

## Actual results

| Measure | Evidence |
| --- | --- |
| Complete bot-played1861 scenarios / campaigns | 0 / 0 |
| Automated games / purposeful-opponent matchup games | 0 / 0 |
| Original automatic starts | Seeds1 and2; both stop before board play |
| Earlier human-scripted kernel turn | One Spring1861 turn using seed1; not a bot game |
| Operator-driven paper-bot pilot | Same seed1 continuation: twelve paid normal plays, one completed Spring turn, actual Summer reinforcement/deal/initiative |
| Current pilot position | Summer1861, USA2/CSA2 normal plays; USA007 attack planned, not executed |
| Current infantry / SW | USA35 / CSA27 infantry plus1CSA cavalrySP; both103(+)SW |
| Current-source pilot replay | All27 records reproduce exact receipts, private state hashes and continuation |
| Current unit run |711 unit methods pass:605simulation and106legacy; raw output retained |
| Full package/artifact verification | Fresh isolated run:711unit methods;7PDFs twice byte-identical; helper rebuild,97scoped review methods and24-record exact replay pass |
| Independent new actual reviews |308 Summer phase/deal/initiative contracts;40 Campaign plan and61 actual Campaign contracts, separately scoped |
| Subsequent actual Summer reviews |36Stuart,56UnionPCfollow-through,36Johnston reorganization contracts; same recorded actions, not extra games |
| Physical playtests / real-browser helper verification | 0 / unverified |

The operator pilot is **not another independent seed, an unattended simulation or a complete scenario**. Separate faction operators receive only their own public position and hand. Private snapshots preserve both hands and RNG for audit, never actor inputs. The selected Division stopped without payment until its real response/movement handler existed, then the unchanged choice executed.

The first Union choice's rejected-combat comparison and target-shortlist notes contained mistakes. Original notes, corrections and independent legality/accounting checks remain preserved; exhaustive conformity of that target construction is not claimed. Summer CSA arrivals used legal New Orleans rather than the prescribed ascending-name Monroe feeder, an explicit operator-policy deviation. A rejected-interception explanation before84 used the wrong Bragg defense; its corrected counts still reject that alternative and leave the selected route unchanged. A one-SP field package exposed a policy weakness: a supplied foothold can face a certain public counterattack while passing the current sacrifice screen. Fifteen controls support a proposed additional guard. **The guard is not adopted**; baseline choices are preserved.

Actual84 uses three live, sequential, own-view/used-ledger-bound choices: Burnside/Buell with6infantry from Washington to Wheeling/Grafton,1unused Cairo infantry by Ohio naval movement to Parkersburg, then2unused Harpers Ferry infantry by Division to Washington. Only one Strategy card, one normal play and one objective-clock tick are consumed. At that card's completion the nine distinct moving infantry are conserved, the three new occupations retain CSA PCs and no SW is awarded. Those actual moves are unopposed and do not test battle/interrupt/failed-gun branches.

The three later actual plays are Stuart's one-OC relocation to Richmond, Union101OC3 flipping Wheeling/Parkersburg/Grafton, then CSA63OC2 general-only Johnston reorganization to Manassas. Union now has four West Virginia PCs, but the state flag and SW remain unchanged pending the actual phase and retention. No infantry changes in these three plays. The initial Johnston-plus-infantry alternative was corrected to Stuart before execution; this is not proof of exhaustive best-plan construction. A potential zero-SP general-only alternative is an unverified future frontier witness, not a proven superior plan. Achieved delivery objectives can remain stale in the research runner; fresh operators explicitly abandon them before subsequent priorities. The shipped helper already allows manual clearing. No official resource is affected, and the old recorded choices/states are retained.

## Supported profile

GMT2024 core rules and all130 actual Strategy-card identities; module3.5's2014 map and card faces. Full2024 physical map/card-face parity remains unverified. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off. Core6.15 and dated5.93 permissions remain core rules. Hands, payments, movement, SP, actions and SW use human resources without bonuses.

## Executable components and limits

| System | Current support | Remaining dependency |
| --- | --- | --- |
| State/cards/Dispatches |244spaces, actual setup,130-card lifecycle, normal hands, private RNG, real reveals/objective clock | Complete histories and continuing boundary review |
| Map/naval logistics | Road/rail, pressure/navigation network, headwaters, directional bars, coastal guards, positive LOC and real running guns | Full2024 artwork parity, negative proofs and special routes |
| Events | Scalar registry27 complete/5 partial;55 board-event identities with one or more branches; paid responses | Overlapping inventories do not mean all cards complete; relevant branches still block |
| Land/naval | Paid Army/Corps/cavalry/Division operations, allowed pickups/drops, PC, forts/capital; ordinary naval/Foote/Porter; already-paid Campaign Division/naval activations | Army transit/merger, temporary organization repairs, Farragut/special Army naval branches |
| Battle/reactions | Actual DRM/CRT, casualty/leader/Army effects, interception, prebattle/forced/naval retreats, real130 replacement | Named source questions/organization choices; bounded tactical policy conventions |
| Campaign | Real outer payment, live per-slot land/Division/naval decisions, distinct-component tracking, cancelled slots and explicit stop | Full autonomous activation policy, special Army naval/organization branches; card-event support remains partial |
| Reinforcements | Actual regional/state/blockade arrivals, strategic infantry, dated cohorts, blind placement/simultaneous reveal | Full paper phase-choice policy, mixed routes, killed-cavalry SP-return allocation |
| Administration/phases | Relief/reorganization, capital flight/replacement, PC/state/SW, actual attrition and Spring closure | Material unknown branches, final Campaign adjudication, full histories |
| Policy | Own-public-view proposal frontier, ranking and explicit unknowns | Whole-board priorities, complete legal target/route/force packages, staging and all selectors |

The earlier narrow unopposed Division adapter remains separately documented. Live Divisions now use actual interrupts, interception, battle and fort consequences. Late sixth/seventh rail-entry interception behavior is tested and labelled an interpretation of5.81/5.92, not a located designer ruling.

Normal OC political placement still supports its exact-OPS target list; unsupported subsets or capture/ending branches stop. Positive-only LOC does not certify out-of-supply, Washington's northern-rail arrival test or strategic-movement legality.

Material questions remain recorded: Card78 enemy-target scope, land-fort mutual elimination, coastal8.3/9.2 forage, Card105 below-zero commander ratings and simultaneous1861 victory conditions. Unresolved material engine branches block. The paper's declared land-fort inference and conservative Card78 choice stay labelled.

## Evidence and reproduction

Current raw unit run: `evidence/pass14/all_project_unit_output.txt`. New actual audits: `evidence/pass14/operator_review_verification.json` and `evidence/pass15/operator_review_verification.json`. Fresh full integration/artifact receipts: `evidence/SNAPSHOT_VERIFICATION.json` and `evidence/pass15/clean_rebuild.json`; tested candidate SHA begins `fad58b01`. Counts are methods/assertions, never games. Saved Pass12 and Spring receipts are preserved under `evidence/pass13/baseline_v13/` and `evidence/pass14/baseline_v14/`; later checks do not replace their historical scope.

Pass16 uses the same711-tested source/player material. Its new actual-action audits and27-record replay are separate from the earlier24-record full artifact run. Exact saved version15 status/receipts remain in `evidence/pass16/baseline_v15/`. The read-only Pass17 SUPPORT-frontier specification is planned implementation work; no constructor or automatic game is claimed from it.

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
