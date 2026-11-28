# Fall 1861 Union Step B: bounded pre-plan review

**Verdict: the seven proposed transfers pass the public-position, paper-rule and independent pure-graph checks.** This is pre-execution review of the chosen concentration. No live game action was executed.

The only position input was `evidence/pass13/operator_pilot/public_USA_current.json`: turn 3, `reinforcement_B_USA`, public-view hash `f8abe2aed6db9c4aa97cfc23b4b8a52a36a613757476d74d83843fa4fb0057e9`. Both actual hand counts are zero. The frozen choice file is `evidence/pass13/operator_pilot/FALL_B_USA.json`, byte SHA-256 `66a9a48210a1efbdd491f85f358e3bbe3e394fe817ab33c93a03354eacb58209`. Full byte hashes of the public file, choice and static inputs are in `evidence/pass22/union_strategic_audit.json`. Any subsequent choice/public/static change requires rechecking the binding.

## Quantity, floors and order

The public board contains 28 Union infantry, including 4 at the existing Army of the Potomac in Washington. FORCE I.1 supplies the provisional ordinary 15-total-SP Army goal; there is no cavalry, so its infantry deficit is 11. This goal is bot policy, not a reinforcement entitlement or proof of strongest play. There is no current Union objective. The proposal identifies the public Manassas and Charleston, WV threats without assuming an enemy hand or a certain battle outcome; this review does not certify a board-wide optimum or exhaustive emergency search.

| Donor | Existing infantry | Transfer | Left | Washington after | Shortest rail edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| Urbana | 3 | 3 | 0 | 7 | 12 |
| Zanesville | 2 | 2 | 0 | 9 | 6 |
| Pittsburgh | 2 | 2 | 0 | 11 | 6 |
| Columbus, OH | 1 | 1 | 0 | 12 | 7 |
| Springfield, IL | 1 | 1 | 0 | 13 | 14 |
| Indianapolis | 1 | 1 | 0 | 14 | 9 |
| Philadelphia | 1 | 1 | 0 | 15 | 3 |

All seven donors have zero generals, cavalry and Army markers. None is the national capital or an active objective's essential gate. Their official organizational floor and applicable FORCE B soft guard are therefore zero. FORCE I.3's order is consistent with the stated lower-need rear donor class: greatest surplus first, then Dispatch CENTER/WEST/EAST and descending names. Zanesville precedes Pittsburgh; Columbus precedes the equal one-SP West donors, Springfield precedes Indianapolis, and Philadelphia is last. The named forward/coastal stacks retain their actual 13 infantry in total.

Each transfer equals the minimum of the remaining deficit, original donor surplus and remaining strategic capacity. Deficits become 8/6/4/3/2/1/0; the plan stops after 11 of the Union's 15 capacity. Each donor is used once; Washington only receives. Transit through another donor neither picks up nor deposits infantry. The resulting paper total remains 28, with 15 in the Army and five stationary generals satisfying 5.29. No general, cavalry, Army marker, card or additional SP is granted. Four unused capacity expires under 10.22.

Every chosen donor has `pc: null`, `home_side: USA`. As the final plan states, evacuation preserves Union home control; there is no literal existing Union PC counter to retain there. Empty sources remain exposed to later legal enemy occupation.

## Routes and actual rule permissions

2024 rules 10.1.B and 10.7 skip Fall 1861 Step A while permitting B and C. Accordingly these are eleven existing infantry, with no autumn infantry arrivals. Under 10.21 ordinary strategic movement uses supplied infantry through friendly rail spaces, with no neutral route, general or cavalry transfer. The proposed records contain exactly the `StrategicTransfer` fields `origin`, `destination`, `infantry`, `mode`; route metadata is not passed as an unsupported API argument.

The independent script reads the public JSON and static map records directly, importing no simulation code. All recorded edges are reviewed rail links available from turn 1, hence usable at turn 3. Every route node is Union controlled and free of enemy SPs and forts. An independent friendly-rail BFS confirms each recorded route has the shortest edge count shown above. No naval, mixed-mode, dated future-construction or neutral-rail exception is needed.

Five routes use `east:0139`, Grafton–Harpers Ferry. Its ordinary Strategy-round movement flag is false, but 10.24 explicitly permits Union Strategic Movement and Union LOC over the B&O. Wheeling, Grafton and Harpers Ferry are currently Union controlled. This permission does not create an ordinary Strategy-round connection. The only blue-bar edge on the recorded routes is Zanesville–Wheeling, `center:0117`; Wheeling has no Confederate fort. Union crossing is permitted under 6.24 without requiring a naval-control or gun roll. All other selected endpoint bars are explicitly false.

Each donor has a witnessed friendly rail path to an actual Union north-edge rail source under 8.1–8.2. Washington independently has Washington–Baltimore–Wilmington, DE–Philadelphia, ending at a Union north-edge rail exit. Emptying the donors does not remove their home control or any route PC. Thus both source supply and the supplied receiving Army have positive witnesses, in addition to the actual source-to-destination transfer routes. Neither the Army-LOC special case nor optional Railroad Logistics is invoked. Rules 10.23's naval and no-running-guns provisions are not used.

Philadelphia's final eligibility witness uses Philadelphia–York–Baltimore–Washington (`east:0007`, `east:0008`, `east:0018`), consistent with the descending-name tie preference if FORCE E is applied to Step B metadata. Philadelphia–Wilmington, DE–Baltimore–Washington is also legal and shortest. The API accepts no route field: these paths prove eligibility, not an additional movement instruction. Runtime may produce a different legal route proof without changing the chosen origin, destination, quantity or mode.

## Evidence boundary

`python evidence/pass22/union_strategic_review.py` passed and wrote `evidence/pass22/union_strategic_audit.json`. These are bounded source/graph assertions and paper arithmetic, not a live Step B receipt, game replay, new test game, RNG result or strength evidence. No private state, journal, opposing view, future hand/deck order, random state or future actor choice was read. No game source, chosen plan or position file was changed.

Reproduction after acceptance: the exact original public bytes were recovered as `evidence/pass22/public_USA_before039.json` (byte hash `678ea6982a69a3c7622882212847310aa709e4c89745408ba561dc8d93c6a6b3`, matching the frozen original input). The preserved original script is `evidence/pass22/union_strategic_review_frozen_pre039.py`. The active script now changes only its input to this immutable copy and its output to `evidence/pass22/union_strategic_recheck.json`, preserving the original audit JSON. Its assertions still concern the pre-execution public position only.

The public view does not expose the once-only strategically-used infantry token ledger. Actual phase execution must still enforce that guard and normal runtime invariants; this review does not require or claim private-ledger validation. The graph is the supplied reviewed 2014-module profile, not independent certification of full physical-2024 map parity. The reinforcement API and map facts overlap prior verification inputs, so this adds a fresh public pre-plan derivation for this exact choice, not independent broad coverage or replacement of prior full-suite/replay checks.
