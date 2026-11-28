# Pass24 — CSA011 Army creation precheck

**Accepted actual48 matches the frozen Army-creation precheck; the independent actual review is appended below.** The reviewer executed no game operation. The precheck's only game-position input was the frozen own-CSA public wrapper `evidence/pass23/public_CSA_before048.json`, exact view hash `e40ee5d595b539fbcb1266ce1fa3fa1635ccdfabc464dadc9fe87af73da043cb`, plus the frozen `CSA_011.json` choice and static rules/source. No private state, journal, opposing hand, unplayed Union choice or future random value was read.

The [precheck script](../evidence/pass24/CSA011_legal_precheck.py) and [bound receipt](../evidence/pass24/CSA011_legal_precheck.json) record eighteen checked contracts and exact input/source hashes. They perform arithmetic, AST inspection and a positive physical-board LOC query only. They do not construct a private game state, call `play_create_army`, spend a card, run a test or modify source/tests/packages. At the precheck freeze, actual48 remained planned pending root's separate verification/save requirements.

## Planned legal operation

| Requirement | Frozen own-public evidence | Finding |
| --- | --- | --- |
| Real normal Strategy round | Named1861 turn3, phase `strategy`, CSA current, no resolving card, no terminal result | Correct actual action window. |
| Pay one2-or3 OC (4.1B,5.21) | Held76, Great Sioux Uprising, has2 Ops and a Union event |76OC pays exactly the minimum adequate value. The Union event is not implemented by this OC use. No own mandatory Special takes precedence. |
| Available same-side Army marker | Army of Northern Virginia is in the declared CSA marker set, absent from actual public Armies and Army return track | Available within the declared component profile. Richmond currently contains no Army. |
| Controlled supplied creation space with general and at least5SP | Richmond CSA control,11 CSA infantry, Stuart's1-SP cavalry, no enemy force, positive actual LOC |12 supplied SP meet5.21; cavalry counts toward this requirement. |
| Highest local political commander (5.22) | Smith6; Van Dorn5, Beauregard5, Pemberton3; Stuart is cavalry with no political rating | Smith uniquely qualifies. No tie or free relief decision is involved. |
| Legal Army organization (5.29) | Five existing generals, including Stuart, and12SP |5 is at most12+3. All12SP fit the15SP Army movement cap, with no excess SP. |
| One card function | Payload only names Richmond, Army of Northern Virginia and Smith | Creation does not activate a force, move, place PCs, construct a fort, add SP, relieve a commander or implement an event. |

The supply resolver was given only the public physical board, turn, cavalry, destruction and public event facts, with no hand/deck/random/general-pool fields. It finds a positive Richmond LOC with a paired intact Confederate resource source under8.1/8.2. The query leaves that public physical material unchanged. This is a positive source witness; it is not a claim that the incomplete graph can establish every negative LOC result.

The existing `military.play_create_army` matches the needed branch: real minimum2OC; available marker and empty Army slot; at least5 friendly SP; highest local regular commander; known positive LOC; one normal OC payment; one Army structure; one applicable political-precedence transaction. No Army-movement or normal-event executor is invoked in that function. This source review does not substitute for actual execution and its eventual receipt.

## Exact SW price and scenario relevance

The public higher-political regulars outside Army displays are A. Johnston10 at Nashville and J. Johnston8/Bragg8 at Manassas. Section5.22 charges **one flat2-SW penalty** because at least one such general exists, regardless of the count. It does not charge2 per higher general. Smith is not being promoted over a higher local general or relieving an existing Army commander, so those different command-change costs are not added.

Current CSA SW is103 plus. Under ordinary12.4, this loss changes plus to minus and adds3 to the loss: **103−2−3=98 minus**. The expected operation therefore costs five actual SW, changes the future fortunes direction, and leaves Union SW unchanged. Those are material costs in the short scenario; Army creation is not a free defensive bonus.

Section13.2's Union SW branch is Confederate SW **strictly below80**. Projected98 does not satisfy it, but spends five points of CSA's buffer. The public border-control flags are Missouri uncontrolled, Kentucky uncontrolled and West Virginia CSA; neither current border-control combination satisfies a scenario victory branch. These are checks of the current/proposed predicate inputs, not an outcome forecast. The actual Fall endpoint still follows all remaining legal plays and mandatory end phases. Future SW changes must use their real directions and ordering; no early13.2 result or guaranteed final score is inferred here.

## Material defense, bounded claim

The creation leaves the eleven infantry, Stuart's existing cavalry and Richmond's existing fort in place. It changes their command organization. Under7.44 the current non-Army force normally uses Smith's defensive rating1 alone. As a Confederate Army,7.42C/7.43 permit Smith1 plus two eligible subordinate ratings, at most one cavalry general: Stuart2 plus Beauregard1 is a legal example, producing an ordinary general contribution4. The same example may use Pemberton1 in place of Beauregard1. The existing fort's ordinary+2 remains; it is not newly awarded by Army creation. Stuart also satisfies the Army cavalry-intelligence requirement under7.52.

This is a concrete improvement under ordinary command/subordinate/cavalry rules, so the defensive benefit is material. It does not establish a certain defense, a battle result, best overall strategy, universal superiority over every other held-card action, or the eventual scenario winner. Opposing responses, legal force participation, supply and battle conditions would require their own actual later checks. No future activation or additional action is bundled into this precheck.

## Precheck frozen boundary

No confirmed legal blocker was found for this exact planned76OC Army creation. The precheck predicted98-minus SW conditionally on execution from the bound view. Its original frozen evidence remains unchanged; the actual receipt was separately reviewed only after root notified acceptance.

## Accepted actual48 — independent public/receipt review

Root subsequently accepted this same76OC choice. The independent [actual review script](../evidence/pass24/CSA011_actual_review.py) and [actual receipt audit](../evidence/pass24/CSA011_actual_review.json) use only the prior own-CSA public wrapper, `public_CSA_after048.json`, the played `CSA011_actual_receipt.json`, the named frozen choice/precheck, and unchanged static sources. Sixteen bounded actual contracts pass. Both public wrapper hashes validate, the before view is exactly the prechecked hash, and all precheck input/source bindings still match. No private snapshot, journal, opposing hand or random state was opened. The operation was not executed again and no broad tests were rerun.

| Actual contract | Confirmed after accepted48 |
| --- | --- |
| Marker and command | Army of Northern Virginia exists at Richmond, CSA, Smith commander, Stuart/Van Dorn/Pemberton/Beauregard subordinates, Stuart cavalry, elite0. No old Army is removed or changed. |
| Physical strength/location | Richmond still has11 infantry plus Stuart's1-SP cavalry and the same five generals, fort, PC and resource. The **complete spatial diff** is only its new Army reference; no unit moves or conversions occurred anywhere. All general and cavalry records are unchanged. |
| Exact creation price | The actual receipt lists higher map generals A. Johnston, Bragg and J. Johnston and **one base−2** political-precedence transaction. CSA103 plus becomes98 minus, including the ordinary3-point fortune loss. Union SW remains103 plus. |
| Supply | The actual positive LOC receipt exactly matches the independently witnessed precheck LOC, including Richmond's paired intact resource connection. |
| One normal payment | Exactly held76 leaves the own hand,5→4 cards;76 is appended to ordinary discard. Removed cards, draw count and opposing card count are unchanged. No76 event or movement occurs. |
| One normal play | CSA normal count1→2, Union remains1, Strategy round2→3, and USA is next. This is one operation, not a Campaign or extra activation. |
| Old public data preserved | Every other own-public field remains equal, including phase/turn, all resources, PCs/state and first-control flags, destruction history, event flags, capitals, pools/tracks, own face-up Dispatch and Dispatch counts/history, and terminal fields. |

Exactly eight own-public fields change: Richmond's containing `spaces` map, `armies`, `sw`, `own_hand`, `strategy_discard`, `normal_round`, `strategy_round` and `current_side`. Their complete expected values/diffs are checked. This scope proves the public material/accounting effects; it does **not** claim an independent private-deck or random-state check that the permitted inputs cannot supply.

The material Army-defense explanation above now applies to the actual organization under the stated ordinary conditions. It remains a conditional rule benefit, not a certain-defense, future battle, optimal-play or scenario-win claim. Actual48 remains turn3 Strategy, nonterminal, with CSA98 minus; no13.2 ending is applied early. This actual review stops at accepted48 and supplies no advice based on an unplayed Union action.
