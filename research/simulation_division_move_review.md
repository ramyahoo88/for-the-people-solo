# Independent bounded Division-move review

**Pass within the declared ordinary, unopposed land-Division scope.** Eight independently written actual-WorldState tests pass against final `src/simulation/division_move.py` SHA-256 `5a568cc94793ffdb78a485a4dd7e78748593abe456e6e3254221794a78ba444d`. The author suite separately passes10 tests. No remaining confirmed game-effect defect was found in these reviewed branches. No full legal-menu, general response/interception engine, complete history, scenario, campaign or win-rate claim follows.

## Source basis and actual review

I read the2024 source at5.11–5.15,5.34,5.41–5.44,5.81,5.91–5.93 and6.24–6.26, and reviewed the frozen executor, its typed passage contract and normal-card integration. The independent tests use actual module-space identities, reviewed map records and the actual WorldState/TurnDriver; they do not import the author's test fixtures.

Positions are explicitly constructed, not reached by simulated prior turns. Infantry transfers preserve19Union/13Confederate SP, real fort-pool totals are retained, and all normal-card zones preserve the130 real identities. Hands are declared late-turn one-card/zero-opponent positions with the appropriate total4/7-card deal accounting, not claimed random deals or observed campaigns. General/Army identities are retained in their actual initial positions; the independent passage provider checks their public road/rail adjacency to every entered space and conservatively blocks any adjacent potential interceptor. It never inspects an opposing card identity, assumes an interception failure, or equates absence of an implemented response engine with peace.

## Material API clarification confirmed from6.26B

The first stable adapter accepted a naval-control callback `(work,port)`. The author raised a genuine source-contract ambiguity: overall port naval control is not always the naval control over the crossed blue bar. Section6.26B explicitly permits Dover's overall Cumberland port to remain under Union naval control while its west Tennessee blue bar is denied Union naval control by a Confederate fort at Paducah. Reusing a generic whole-port fact could reject the legal Confederate McKenzie–Dover crossing.

The final callback is `(work,port,edge_context)`. The context preserves the exact source edge ID and endpoint bars and adds ordered movement_from/movement_to, crossed_endpoint and entry/exit direction. Unknown answers still block. This is a more precise external fact contract, not a newly invented naval-pressure engine. The independent Dover case confirms the callback receives the actual west-bar entry context and allows the source-supported crossing even though the overall port status is different. The same test also preserves Cairo–Paducah's two separate land routes.

## Independent concrete checks

| Boundary | Observed result |
| --- | --- |
| Actual3OC card12 carries2infantry Cincinnati–Falmouth–Lexington | Origin2→0, intermediate spare1 stays1, endpoint gains2. No pickup, general movement, PC change, SW, replacement draw or extra normal action. A1OC payment cannot move2. |
| Entire friendly rail | A real seven-edge northern rail path receives exactly+2, for allowance7. Eight edges are rejected. Making the origin neutral removes the bonus, even with the later rails friendly. |
| Division5.42 | Enemy-PC Falmouth is forbidden while Kentucky is neutral; entry is allowed after Kentucky is actually Union-controlled. Union entry into enemy PC in original-Union Baltimore is allowed; Confederate entry into enemy-controlled original-Union Frederick is forbidden. Movement does not itself flip either PC. |
| Cairo–Paducah6.26 | With Cairo's crossed bar denied Union control and Paducah's under Union control, the north road entering Paducah's bar blocks; the distinct south road crossing Cairo's bar succeeds. It leaves the fort and PC intact and records the actual checked endpoint. |
| Dover6.26B | Actual Paducah-CSA-fort/no-Dover-fort layout supports west-bar DUNC despite overall Dover port UNC. McKenzie–Dover uses the exact edge context and moves the one paid infantry successfully. |
| Spring1864 rail date | Meridian–Demopolis still works as a one-step road in turn9, but a seven-step route through it gets no premature rail bonus. The same actual corridor to Mobile uses all rail in turn10 and receives allowance7. |
| B&O/NortheastAlabama | Neither restricted connection becomes an ordinary Division shortcut. A3OC without the required general does not grant the special Alabama permission. |
| Organizational consequences | Butler may remain at zero infantry in friendly coastal FortMonroe when its last infantry moves to friendly Williamsburg; no general is picked up. An Army's last-SP detachment is explicitly RulesBlocked for its unsupported real elimination/SW consequences, rather than falsely declared a free legal move or a universal human-rule ban. |
| Response/uncertainty | Missing provider, generic Boolean safe=True and a still-held enemy card all block atomically. Actual Johnston in Winchester is adjacent to the entered Strasburg road and yields a nonempty potential-interception certificate; the move blocks until real response/roll/battle handling exists. |

These are eight test methods with multiple source-grounded boundary subcases, not eight games. Every failed-action check compares the complete original state hash, including card zones/counters/RNG, before and after the attempted unsupported or illegal execution. No prefix movement or payment leaks out.

## Fixture corrections and remaining limits

One early independent Kentucky fixture set the current state controller without setting the required first-control history. The upgraded WorldState validator correctly rejected that incomplete fixture. I supplied its explicitly constructed Union-first history, then tested the actual5.42 branch. A later checker used the callback-context field name where the output receipt correctly calls the same field `direction`; the assertion was corrected to the documented output. Neither was reported as a production game-effect defect.

Run `python3 evidence/simulation/division_move_review_assertions.py`. The script requires the exact reviewed executor hash before writing a receipt and retains8 passing tests, output and source bindings for the executor, author tests, state/turn/graph code, real-card metadata, all three map partitions and independent script. It repeats those selected contracts; it does not reopen the commercial source or certify a later changed implementation.

The executor remains deliberately partial: no intermediate drops/pickups, loops, battle/overrun/capture consequences, actual response/roll handling, hidden-card response decisions or candidate generation. A typed external passage certificate is required, and any actual enemy card or possible interception blocks this bounded path. Endpoint weapons/capital/fort/general consequences that are not implemented also block. Naval pressure is supplied as the exact crossed-bar fact, not inferred by this component. Initial map/current physical-art parity limits remain those of the declared profile. Full games0; physical playtests0; competitive strength unmeasured.
