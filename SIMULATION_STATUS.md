# Actual simulation and validation status

> **Current status (December 10, 2026, autoplay 0.15.3).** 0.15.0–0.15.3 fix the engine defects found by the December 10 rules audit, and strict mode no longer refuses any legal move (see "Rules audit fixes" in [docs/AUTOPLAY.md](docs/AUTOPLAY.md)); the win counts below were measured on 0.14 and have been rechecked only on six Campaign seeds and the 1861 seeds 101–140. The rules engine now executes all 130 events, the 6.15 Army naval moves, transfer relief, Army transit and mergers, and LOC on the certified map. Unattended strict-mode games run to the end: see "Results (strict mode, autoplay 0.9.0–0.14.0)" in [docs/AUTOPLAY.md](docs/AUTOPLAY.md). On 0.14 the bots are evenly matched: the Union bot wins 9 of 20 strict Campaign games by 17.21 on seeds 201–220 and 16 of 30 on fresh seeds 221–250 (14 of 20 on 0.13.0, whose Confederate bot did not defend its resources). Everything below is the historical record of the 0.1.0 operator pilot.

Historical evidence for the version 0.1.0 snapshot (`c2a90a5`). Current version 0.1.1 player and helper checks are recorded in [the audit follow-up](evidence/audit_followup_20261128/REPORT.md). No additional game or physical playtest is claimed.

**One operator-guided 1861 scenario is complete: a draw under13.2.** There are zero completed unattended games or full Campaigns. Win rates and playing strength remain unmeasured. This is the original seed1 continuation, shared with earlier development starts; it is not a fresh independent sample.

| Measure | Actual result |
| --- | --- |
| Completed operator-guided1861 scenarios |1: draw |
| Union / Confederate wins |0 /0 in that single guided scenario |
| Accepted records / lifetime normal card plays |62 /28 |
| Normal plays by completed turn |Spring8; Summer9; Fall11 |
| Cards dealt to each faction |Normal hands4/5/6:15 each,30 total |
| Completed unattended games / full Campaigns |0 /0 |
| Exact current-source replay |62/62 records match; replay adds0 games |
| Independent final ending review |139 bounded public/source checks passed |
| Final Strategic Will |Union99 minus; Confederate103 plus |
| Final Border States |MissouriCSA; Kentuckyundecided; WestVirginiaUSA |
| Final physical forces |USA22 infantry; CSA22 infantry plus Stuart1 cavalrySP |
| Current-source full and isolated checks |720 passed in81.257s; isolated720 passed in80.254s; all142 material files match |
| Printable/helper artifacts |Seven PDFs rebuilt twice byte-identically; fresh HTML identical |
| Physical playtests / native-browser check |0 /unverified |

Separate faction operators selected actual cards and legal actions using their own-hand/public views. The research engine resolved recorded choices and halted on unsupported branches. It is not a completed autonomous bot controller. The two original automatic starts still stop before board play. The planned unattended batches in `data/simulation/study_plan.json` have not run; their study count remains0 and is separate from this operator pilot.

The reporting correction now distinguishes the one completed operator scenario from zero unattended/full Campaign games, and28 lifetime normal plays from11 in Fall. Actual partial prefixes14 and38 remain incomplete. Two reporting exports give identical bytes; accepted actions, receipts, WorldState and policy views are unchanged. The exact62-record replay and fresh original61-contract legacy check pass. The fresh full verification passes720 unit methods,97 scoped integration-review methods, the same61 legacy contracts and the exact62-record replay. The final isolated package rebuild also passes720 methods; all142 material files match the actual clean candidate. The independent metrics review passes32 bounded checks. Both runs use the same implementation/runtime and add no game samples.

The actual scenario includes land battles, naval assaults with casualties, separate coastal-PC cards, Army creation with its full political/Fortunes cost, a paid Campaign interrupt with disjoint remaining units, reinforcements and strategic movement, a two-card Missouri plan, political control and attrition. Both sides used ordinary cards/hands/resources. USA13 normal plays plus one forced discard and one paid response consume its15 dealt cards; CSA15 normal plays consume its15. No bonus SP, actions, movement or SW were introduced.

Final Missouri first control and West Virginia's transfer use legal same-step SW ordering; later Fall weariness is a separate step. Attrition removes4USA and2CSA infantry without cavalry/general loss. The exact terminal hash is `d06592bfd707e058d740a2429ae8d43f4805ea1212b6d70836550f7d6f411a19`. This one guided draw is not evidence of balanced strength or a win-rate estimate. Earlier operator-policy deviations, explanation corrections, atomic halts and rejected hypotheses remain in the evidence.

## Supported profile and limits

GMT2024 core rules, all130 supplied Strategy-card identities, and module3.5's2014 map/card faces form the declared development profile. Full2024 physical component parity is unverified. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off. Core6.15 and dated5.93 permissions remain core rules.

The physical game is required. The offline HTML helper draws original Dispatch cards, supplies references and supports manual objective bookkeeping; it does not conceal/select Strategy hands or run the research engine.

Remaining work includes full autonomous policy construction and material event, Army organization/naval, route and phase-choice branches. Source questions remain for Card78 enemy-general scope, coastal forage8.3/9.2, land-fort mutual elimination and simultaneous13.2 conditions. None changed the reached nonambiguous ending. All130 event guidance rows have static coverage, not130 independently executed event effects. No physical, native-browser, publication or strength claim is made.

Read current `CHECKPOINT.json`, the newest section of `CONTINUATION.md`, and `evidence/pass25` before historical milestones.
