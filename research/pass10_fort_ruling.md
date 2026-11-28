# Pass 10: land fort elimination and forage materiality

Research check on 2026-11-25, 12:22–12:27 UTC. This is a source review and conditional sensitivity analysis, not a complete battle oracle, full game, or physical playtest. Only this report and `evidence/pass10/fort*` are owned by this task.

## Finding

**No explicit primary-source land-fort mutual-elimination clarification was located.** Keep the declared `fort_survives` interpretation and alternate sensitivity separate. The present label in `data/rules_profile.json`, `src/combat.py`'s `INTERPRETATION`, and `docs/BATTLE_AID.md` accurately calls the land extension an inference. This pass supplies no grounds to relabel it a designer ruling.

## What the primary sources establish

GMT's 2024 rulebook, printed pp 3/16/18/29/31/35/45, was checked in searchable text; pp 31, 35, 45 were also rendered and visually read.

- General fort definitions distinguish a zero-SP fort from an absent force; zero SP still eliminates an Army (1.2,5.21,5.34).
- 7.33A addresses a victorious eliminated defender in a fort. 7.34 separately addresses both sides eliminated. 7.35 handles eliminated organizations/generals.
- Section 18 expressly excludes 7.34 in garrisoned-fort amphibious 1–1 and 1–1* cases because the fort remains. Its heading and cases concern amphibious assaults.

These provide a coherent argument for the existing land extension, but finding an amphibious example is not finding the requested explicit land clarification. Likewise, 7.33A alone does not expressly settle the overlap when **both field forces** reach zero.

The live publisher-linked [official Q&A](https://forthepeopleqa.wordpress.com/qa/) identifies itself as official. Its May 2011 answer says: **“A fort is destroyed after retreats are completed”**. That supports sequencing; it does not adjudicate 7.34's land antecedent. The page contains no 7.34 answer. Its old latest-rules statement is obsolete and must not override 2024.

No newly verified answer was found that changes Army elimination or general return under 7.35. Do not preserve a zero-SP Army merely because its fort remains. General support by an ungarrisoned fort (5.34) and displacement of an actually eliminated Corps (7.35) require distinct treatment; the scoped evaluator does not resolve identities or organizations.

## Search limits and rejected substitutes

Live sources opened: current GMT product page; GMT legacy product page; official Q&A; 2024 official PDF; designer-site URL; BGG flowchart page; BGG Survival Tactics thread. Exact URLs, retrieval notes, source hashes and representative queries are recorded in `evidence/pass10/fort_sources.json`.

The designer Tripod URL returned an inaccessible/internal-error response in this pass, not readable clarification. The BGG flowchart and Survival Tactics direct opens returned no readable lines. Search indexing exposed a designer-labelled Survival Tactics contribution, but its displayed battle is an eliminated defender **without a fort**, and its fort operation is amphibious. It therefore does not answer this task even if its attribution is accepted. A designer's general thanks for a community flowchart is not certification of every edge case. Third-party rules mirrors and unattributed forum statements were not promoted into rulings.

Searches are not exhaustive proof that no ruling exists. No message was sent to a designer or publisher.

## Forage: narrower materiality conclusion

The base profile disables optional general capabilities. A lone ordinary Cavalry Brigade is 1 SP; even an optional 2 SP brigade would be below the loss threshold. Confederate coastal forts normally hold at most 1 SP; Fort Monroe expressly allows more. Union coastal-fort capacity is unrestricted (5.12/5.51/5.67,6.83). Normal attrition precedes size-recomputed forage (9.1–9.2). Rule 8.3 says: **“Cavalry Brigades traveling alone and SPs in coastal forts are not affected by being out of supply.”** Its neighboring all-units forage sentence creates the wording question.

The following is **original arithmetic under the two proposed readings**, not an authoritative interpretation:

| Initial SP | Normal loss | Size after normal | Extra forage loss if required | Final if forage-exempt | Final if forage required |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 1 | 0 | 1 | 1 |
| 2 | 0 | 2 | 0 | 2 | 2 |
| 3 | 1 | 2 | 0 | 2 | 2 |
| 4 | 1 | 3 | 1 | 3 | 2 |
| 7 | 2 | 5 | 1 | 5 | 4 |
| 9 | 2 | 7 | 2 | 7 | 5 |

Thus lone-cavalry **forage losses** are immaterial in the selected profile. This does not erase its clear battle OOS exemption or authorize stacking arbitrary cavalry into a fictitious larger lone brigade. All-cavalry Armies are not a lone brigade.

The coastal-fort question is potentially material in this same base profile, because Confederate Fort Monroe can legally hold 4 SP. The 6.83 exception is specifically **“for stacking purposes”**; it does not reclassify Monroe as a non-coastal ordinary port. A conditional isolating position is Confederate-controlled Fort Monroe with 4 Confederate infantry, Union-controlled Williamsburg and Norfolk, no Confederate LOC. The supplied actual map was visually checked: Williamsburg is Monroe's land approach. Blocking it and the associated port prevents those exits from serving a Confederate LOC. No optional 2 SP cavalry, bot bonus, or invented coastal stacking permission is needed. This is a legal-capacity/LOC counterexample, not a replay establishing an entire historical path to that position. It demonstrates why the residual coastal-fort question should not be dismissed merely by citing the usual Confederate 1 SP cap.

Ordinary Union-held coastal forts have sea access and generally supply themselves; do not assume an isolated Union garrison just because its associated mainland port is hostile. The Fort Monroe Confederate example avoids that unsupported premise.

## Recommended handoff

`evidence/pass10/fort_materiality.json` records the arithmetic and a run of the existing conditional evaluator with both land profiles. For the 1/1 SP land-fort input at final DRMs 3/2 and dice 4/2, the formal attacker win leaves 0/0 SP and defender occupation under `fort_survives`, versus 1/0 SP and attacker occupation under `mutual_rescue`. Across 36 pairs that input captures 0 versus 18 times. Those counts establish sensitivity to the assumption; they do not independently certify either reading.

Retain the land inference and sensitivity warning. Narrow the forage ledger to say that lone-brigade attrition arithmetic is unaffected, while an OOS coastal garrison of at least 4 SP can distinguish readings, particularly Confederate Fort Monroe. Let the physical rules/operator select the unresolved reading rather than silently making a campaign claim. No implementation change or full-fort verification is certified by this pass.
