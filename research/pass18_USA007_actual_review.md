# Accepted USA007: actual Medium battle and accounting review

The accepted action at journal **record 28** passes **67 bounded contracts,
zero failures**. One isolated replay of the same frozen choice matches the
entire actual receipt and saved after-state
`7fe9a7849894ffbd91915fd749ec6af9aaa571af48ad04416d515db5a97e4d93`.
This verifies the historical action; it adds no play or game. The pilot now
contains thirteen normal plays, one completed Spring turn and **zero completed
scenarios/Campaign Games**.

Only immutable after-027/028 snapshots, the frozen record-28 row, USA's frozen
own-public input/choice and rules/components were used. No current view or future
Confederate choice was read. The one normal Dispatch reveal was reconstructed
on a clone to bind the after-027 snapshot to the actual before-state and USA's
already frozen input. It was not another historical reveal or action.

## Actual rule result

| Item | Independently checked result |
|---|---|
| Payment/force | Actual card 13, two OC, activates Pope with six existing infantry as a Corps, no companion, cavalry, Army marker or elite. Its Confederate event does not fire. |
| Route | Washington, DC → Frederick → Harpers Ferry → Winchester, VA; exact ordinary road/rail/road edges, three MP within eight, no rail bonus, pickup, drop or conversion. |
| Battle size and modifiers | Six versus one is Medium, not a 10:1 overrun. Pope offense one plus the actual 5:1-or-greater ratio bonus four gives USA five; the supplied leaderless defender has zero. |
| Dice and printed CRT | Natural 5/6 becomes modified 10/6. Rendered 2024 and supplied 2014 page 34 give **3\*/1** on the correct Medium Def/Att columns. All twenty Medium numeric entries agree with the separately transcribed legacy table. |
| Actual loss and result | One infantry lost per side: the defender cannot lose more than its one SP. The **raw** 3 versus 1 CRT result determines a Union victory; the capped 1/1 casualties do not turn it into a defender win. Pope occupies with five infantry. |
| General casualty | Modified ten opens the generic possible window, but actual prebattle 6:1 invokes 7.72's attacker exemption. The defender has no general. **No general-casualty die is rolled**, and Pope remains in play. |
| Continuation/stop | The prebattle 2:1 condition permits Corps continuation, but the recorded three-step plan ends at its named objective. No additional advance or conversion is executed. |

Primary rules were read for battle size, raw-result victory, casualties, ratio,
general exemptions and supply timing. The actual card-13 face was inspected and
its hash matched the supplied module registry. Rendered CRT and 7.72 source
pages are retained with the actual audit evidence. The legacy conditional
`combat.py` was checked against the literal primary columns and actual pair;
the expected result was not taken solely from `simulation/battle.py`.

Both sides have independently traced positive battle LOCs. The Union approach
is friendly Harpers Ferry → Chambersburg → Harrisburg's northern rail source.
The Confederate path is Winchester → Strasburg → Culpepper → Gordonsville →
Hanover → Richmond, excluding the attacking origin Harpers Ferry. Richmond
is connected onward through Drewys Bluff, Suffolk, Weldon and Goldsboro to
the second undestroyed Fayetteville, NC resource. These are actual friendly
nonriver land paths, not the Shenandoah attrition-only exception. After
occupation, Winchester can trace through Harpers Ferry to the same Union
source although its own PC remains Confederate.

## Responses, conservation and timing

All **eight actual response windows** occur in order: activation, expenditure/
entry for each of the three steps, then battle start. Each records an implemented
source-backed service. Frederick already contains Union infantry and prevents a
Confederate interception there. Neither later entry has an adjacent actual
Confederate general force that can intercept. No response card or modifier is
used. The target-entry ledger records a rejected retreat evaluation toward
Strasburg with `success:false` and `die:null`; the leaderless Division cannot
make the discretionary Army/Corps retreat. This is not a rolled retreat failure
or an extra die.

| Conserved account | Actual change |
|---|---|
| Union infantry | 35 → 34; Washington 11 → 5, Winchester 0 → 5. All other spaces unchanged. |
| Confederate infantry/cavalry | Infantry 27 → 26, solely the Winchester loss; the existing cavalry brigade and its SP are unchanged. |
| Generals/Army | Only Pope moves to Winchester. Washington retains McDowell, McClellan and the other three generals; its roster removes only Pope and retains five infantry, fort and Army. No general dies or returns, and no Army marker is removed. |
| Strategy cards | One actual 13 leaves the Union hand and enters the discard. Other own cards, the opposing hand, draw pile, removal/resolution zones, draw count and deck RNG are unchanged. No replacement draw or enemy event occurs. |
| Randomness | The saved dice stream advances exactly two d6 calls, yielding 5 and 6. General-placement and Strategy RNG streams are unchanged; the Dispatch is unchanged throughout the action. |
| Clocks/memory | Summer normal counters become USA three/CSA two, next side CSA. The new Winchester objective retains one normal play for any actual later political follow-through; the opposing objective is unchanged. |
| Political/SW | Every PC, fort, resource, capital and state-control field is unchanged. Both SW remain 103 plus. No Medium-battle large-battle award, premature Winchester conversion, valley benefit or state-control award occurs. |

The checker constructs the complete expected nonlog after-state by applying
only those manual deltas, including the exact two-roll RNG state. It matches
the entire saved nonlog state. The previous log prefix is intact; new records
are only nine response-state snapshots, one battle commitment, one Medium battle
and one normal completion. The battle correctly belongs to USA's third normal
play while its resolving-time counters still show two/two; the normal counter
advances only when the whole action completes.

## Independence and limits

**I authored `military.py`.** The movement/source portion is therefore an
overlapping-author rules/accounting audit, not an independent algorithm audit
of my own executor. I did not author `simulation/battle.py` or the legacy
`combat.py`. Their actual output was checked against primary printed rules,
literal table values, independent positive paths, whole-board conservation and
the saved RNG states. The isolated replay uses the current shared engine and
is not an independent rules engine.

This is the first accepted actual Medium land combat in this pilot, with one
particular force, unchanged modifiers and die pair. It does not test actual
paid battle responses, successful interception/evasion, leader death, forced
retreat, Army consolidation, fort mutual elimination or every casualty branch.
No exhaustive strategic optimality, complete autonomous policy, full game,
win rate, balance or physical playtesting is established. The initial audit
checker passed without a hidden failed run. Source and pilot files were not
changed, and historical choices were not rewritten.

Reproducer: `python3 evidence/pass18/USA007_actual_check.py`.
The executed audit used exactly one same-choice replay. Evidence and all hashes:

- `evidence/pass18/USA007_actual_review.json`
- `evidence/pass18/USA007_actual_check_output.txt`
- `evidence/pass18/USA007_actual_row28.json`
- `evidence/pass18/USA007_actual_rules2024_p33.png`
- `evidence/pass18/USA007_actual_rules2024_p34.png`
- `evidence/pass18/USA007_actual_rules2014_p34.png`
- `evidence/pass18/USA007_actual_card13.png`

Primary baseline: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
