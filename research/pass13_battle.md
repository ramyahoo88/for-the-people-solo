# Pass 13 — executable battle and casualty transactions

Implemented `src/simulation/battle.py`, with 36 author unit methods in `tests/simulation/test_battle.py`. The accepted author run at 2026-11-25T15:57:30Z passed all 36 in 1.735 seconds. These are bounded component checks, not completed games or evidence of bot strength.

## Actual interfaces

- `prepare_land_battle(state, formation, origin, destination, context)` derives the real commander/subordinate, cavalry-intelligence, force-ratio, fort, interception, supply, elite and paid-response DRMs before either battle die. Its `PreparedBattle.inputs` is the existing conditional CRT model; `.forecast()` retains that model's stated omissions.
- `resolve_land_battle(...)` resolves actual seeded battle/general-casualty dice, losses, surviving units, compulsory retreats, command succession, elite losses, Army removal and return, large-battle SW, held Emancipation qualification and known immediate Campaign zero-SW victory. It clones and commits only after every consequential dependency succeeds.
- `resolve_amphibious_battle(...)` adds the Union 6.41 net amphibious category capped at three, actual empty-fort CRT/casualties, 6.42 failed-invasion return, 6.32 extra loss after passing a fort, one-use Hunley removal and 6.7 naval-weapon destruction by surviving Union occupation. Ordinary leader/ratio/supply modifiers remain outside the net category. It does not place a PC marker.
- `remove_destroyed_force` and `apply_force_loss` are mutating helpers for a caller's uncommitted clone. They supply actual casualty administration, not permission to impose a loss. The enclosing Strategy/phase/event adapter supplies atomicity and authority.

Formation dictionaries use the military adapter's actual `kind`, `side`, `commander`, `army`, `infantry`, ordered `generals`, ordered `cavalry` and optional committed `elite` fields. Attacking pieces remain physically at their approach until the battle resolves. The defender is the whole actual battle-space stack; inactive Corps commander ties require an owning choice. Army detachment can leave a supported subordinate but protects the commander and second-in-command.

The context accepts the real LOC resolver, paid `BattleResponseEffects`, the response adapter's state-bound `RetreatChoices`, and callbacks receiving only the legally choosing faction's public/own-hand view. Unknown supply or retreat completeness is an explicit stop. Unsupported branches restore board, card zones, logs and dice state in the atomic battle adapter; low-level loss helpers must be enclosed by their caller's transaction.

## Source-based checks that actually ran

The tests reproduce the official Gettysburg DRMs (Confederate four, Union eight) and printed four-versus-six CRT losses, the selected Nashville Army-versus-Corps operation (nine versus four, actual SP losses and retreat, no invented PC/SW), and the Little Rock resource-protected tie. They also exercise:

- cavalry intelligence and the Union one/two-subordinate rule;
- three/four/five-to-one ratio thresholds and the high-ratio general-casualty exemption;
- genuine regular-general death, protection of an Army commander with subordinates, active Corps-general death stopping movement, and elite loss;
- 5.54's separate cavalry-general return and replacement-SP return, contrasted with ordinary cavalry-SP elimination, which grants no replacement SP;
- Army elimination before retreat and before the subsequent large-battle SW transaction, including an actually destroyed Army that nevertheless wins the large battle and receives its gain after removal;
- actual qualification only while Emancipation is held;
- the mandatory attack approach for battle supply, the forbidden defender LOC through that approach, and coastal OOS immunity without inventing an actual LOC;
- source-derived second-in-command protection during enemy-selected excess-general removal;
- real empty coastal-fort assault losses, failed assault into an otherwise empty mainland space, and actual naval category cancellation/capping;
- an actual land battle followed by the new 7.62 whole-force naval retreat executor, with live supply and naval-route resolution: Burnside and one surviving Union infantry retreat from Nashville to Alton, while Johnston's three surviving Confederate infantry occupy Nashville without an invented PC flip or card payment;
- exact rollback when a later supply/retreat dependency is unsupported.

The supply distinction is essential: a land attacker must trace through its approach. An enemy-controlled approach blocks that battle LOC even if the unit was supplied while stationary there. A naval attacker uses its actual origination port's LOC under 8.12. Defending SPs in a coastal fort and a lone independent Cavalry Brigade are immune to battle OOS effects under 8.3; that immunity is not a reinforcement, conversion or strategic-movement LOC certificate.

## Corrections and evidence honesty

The first test run failed on fixture spellings (`Clarksville` versus the actual `Clarksville, TN`, `Hill` versus `A. P. Hill`, and `Pleasanton` versus `Pleasonton`). A later detachment negative test excluded Thomas rather than the actual higher-P Sherman; its expectation was repaired. These were fixture errors, not observed engine defects.

Root review required actual highest-P noncommanding protection rather than trusting an absent cached `second_in_command` field. The implementation and two adversarial density tests now enforce it. The land adapter identified its supported 5.66 subordinate-drop branch, which the initial battle contract had unnecessarily blocked; support now checks real stationary SPs and protected command positions.

Independent response review identified a material source question in card 105. The card's commander-rating minus two does not expressly repeat 7.52's zero floor. The initial implementation clamped to zero. A below-zero result now stops explicitly as `card105_rating_floor`; reducing a rating of three to one still executes. No primary ruling has been invented, and no pre-fix file hash is asserted where it was not retained. The independent review has its own witness and receipt.

The naval reviewer subsequently identified a source-Army roster defect when a detachable Corps won its assault and moved out of an Army space: the general was correctly moved physically, but remained listed as an Army subordinate. The battle author reproduced the real invariant failure and atomic rollback at source `34e4918a…`. Relocation now refreshes the origin Army's actual subordinate/cavalry links. The new regression moves Sherman and two infantry from a Washington Army commanded by McDowell, with Burnside protected as second and Pleasonton remaining, to an actual empty-Fisher amphibious battle. The surviving Corps lands with one infantry and the source Army correctly retains its other leaders, Brigade and three infantry. The initial witness is retained in `battle_source_army_roster_before.json`; the former 34-method receipt is retained separately at its historical hash.

## Remaining integration limits

This component requires the actual paid operation, entry legality, interception/retreat-before-battle, and response adapter. The ordinary/Army naval permission and route remain external. Military/naval entry code must finish actual counter-fort removal/return and 12.11 SW, and capital-flight consequences under the correct formal-win requirement. Occupation alone never flips PC. All such dependencies are stated in each battle receipt.

Retreats into another Army, missing naval-retreat executors, incomplete retreat topology, material absent choices and the unresolved card-105 floor stop explicitly. Selected naval retreats now invoke the actual `naval_retreat_executor` callback built by the naval adapter; the battle layer does not imitate its route rules or impose the ordinary naval-action capacity/payment. The earlier land-fort mutual-elimination profile remains a declared inference. Conditional `.forecast()` does not claim to enumerate later leader death, retreat loss or operation-wide survival. A full game must integrate those consequences and every encountered rule before it is countable.

The author fixtures are manually specified component positions; their selected LOC/retreat certificates do not certify autonomous whole-board route generation. The parent owns independent integration checks, complete-game evidence, shared state and package metadata. No full scenario, campaign, physical game or win rate is reported here.
