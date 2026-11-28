# Targeted independent review of the two-turn example ledger

Scope: five critical Summer1861 checkpoints, final totals and Strategy-card disposition in `evidence/pass02/turn_trace.json`, independently compared with printed GMT2024 examplepp7-8 and the actual supplied card11face. This is a partial JSON/source audit, not a whole-board legality engine, an independent replay of all95worker assertions, a bot-choice trace, or campaign-strength evidence.

## Result

No wrong state was found in the reviewed entries. Ten explicit comparison assertions passed. The canonical ledger correctly remains an official-example reconstruction with explicit published dice and no seed; it does not claim that the bot chose these plays.

| Checkpoint | Independently expected | Observed ledger |
| --- | --- | --- |
| Fort Pulaski assault |2UnionSPvs0SPfort, dice1+4and2+2, printed1/1, actual1/0; oneUnionSPoccupies, PC/SWcredit notyetapplied |Matches; afterU2#83 SW96-/96-, oneinfantry infort, noUnionPC |
| First Manassas/interception |6vs7SP, dice5+1and3+4, printed2/2; CSAwins unstarredtie;4UnionSPretreat andjoinFrederick1 |Matches; afterU3#84 USAFrederick5, CSAManassas4infantry+Stuart1; #102spent andCSAownnormalround retained |
| McDowellrelief |Mediumdefeat gives nohalf-cost; USA96(-)-6=90(-) |MatchesU4#56 |
| Politicaleffects |Pulaski1+fortune2 putsUSA90(-)->93(+), thenWV5/MO10->108(+); CSA96(-)-fort1->95(-) |MatchesPCstep1 andstep2. The printedexamplegroups the sum; the ledger's stepwise placement gives the same proper result |
| Attrition |USA5->4Frederickand7->5Cairo lose3; CSA5->4Nashville,5->4Manassas,3->2Springfield,3->2Columbus lose4 |Matchesall six locations, andStuart remains oneSP counted once |

The preattrition ledger totals34USA/24CSA reconcile to final31USA/20CSA after those losses. Summing the final infantry maps gives31USAand19CSA; adding the oneCSA cavalrySP gives20, matching the header. FinalSWis108(+)/95(-), blockade2 andbothhands empty. No numerical miracle, extraStrategycard or doubledcavalry was found at these checkpoints.

## Card11 and reshuffle

I visually inspected the actual provided module's `images/011.png` face, SHA256 `7348647e44b1ae9c128f73993c01284cb48fabf018451e6d7a1511f1338d83cb`. It has the Missouri placement/flip event and no remove-from-game instruction. The module metadata independently identifies the CardDiscarded prototype. The canonical ledger rightly records NathanielLyon#11 played as EC and discarded, not removed. There is no unresolved #11edition conflict in these sources.

The final removed set is exactly29,42,43,44,68,91. Thus the eligible deck contains130-6=124uniqueIDs. Card11 andForeignIntervention82 are both included;82wasusedasOC and triggersreshuffle rather thanpermanentremoval. Metadata for all six removed cards identifies their removal prototype. This is the declared130-card profile; do not substitute a110-card deck or silently preserve the retracted#11misread.

## Executed comparison checks

1. Pulaski printed/actual casualty arrays.
2. Pulaski occupant without prematurePC/SWcredit.
3. Manassas tie result andFrederickmerge.
4. Actual#102handspending and nextnormalroundretention.
5. FullMcDowellreliefcost.
6. Separate factionSWdirections afterpoliticaleffects.
7. Sixactualpostattritionstacks.
8. Finalinfantrypluscavalry totals.
9. Sixremovedcards/124eligibleIDs/#11discard disposition.
10. Honestledgerheader with no randomseed and explicitnotbot-generatedscope.

The `turn_trace` worker retains its complete95checkreconstruction and runnable `scripts/pass02_trace_check.py`. This targetedreview neither duplicates nor replaces its full quantity ledger. Source citation: GMT, *For the People, Rules of Play,2024Edition*,pp7-8, rules3.42,4.21,7.31-7.34,9.1 and12.4; physicalcardprofile from the user-supplied VASSALmodule.

Reviewed canonical ledger SHA256: `4d92581e64df1ed64bf0463c489940af64f69c8fdf6d3f33fd4d77b6ef063231`.
