# Unattended bot-versus-bot autoplay

`src/simulation/autoplay.py` plays complete games with both A House Divided bots and no operator. It joins pieces that already existed: the proposal constructor (`planner.py`), the live rules services, the phase handlers and the response policy. On top of them it adds the assessments, choices and conventions the paper procedure leaves to an operator.

```
python3 scripts/autoplay.py --scenario 1861 --start 1 --count 20 --workers 2
python3 scripts/autoplay.py --scenario campaign --seeds 7 8
```

Each game writes a JSON record under `tmp/autoplay/`: seed, result, every normal play, final Strategic Will, state control and infantry, a deviation log and source hashes. The runner also writes one summary per scenario and mode.

## Modes

- **strict** keeps the project's fail-closed contract. A normal round halts when an option the engine cannot assess could outrank the chosen play. Any execution failure also halts the game.
- **approximate** (the default) treats every option the engine cannot assess or execute as unavailable and plays the best remaining legal choice. It logs a deviation whenever an excluded option could have outranked the chosen play. These games are labelled approximate and are never pooled with strict results.

## What is automated, and how

| Decision | Method |
| --- | --- |
| Normal round | `plan_normal` with the face-up Dispatch. Purpose order, target tiers, ties and the payment ladder all come from `src/policy.py`. |
| Movement legality | The real `prepare_military_move` / `prepare_division_move` (source pieces, payment, edges, allowance) and the 6.24–6.26 river-crossing rules. Movement may not pass through an enemy force or fort before its target. The engine's 5.29/5.34 stationary floors are checked at the origin and the endpoint before execution, for normal moves and Campaign activations. |
| Battle prospect | The real `prepare_land_battle` inputs and a 36-pair forecast before any die exists. ATTACK uses the Dispatch gate on capture-and-survive. A 10:1 entry is a 5.72 overrun, with no CRT battle. |
| Usefulness of a move | Enters enemy-controlled ground; or supports an Army or the objective; or reaches a tier ≤ 4 target; or reinforces a threatened space. |
| Safety screen | Force Procedure F.4: the endpoint must have a real LOC once the mover holds it (the mover is placed there, since a Union force in a coastal fort is itself a sea source); a cavalry raid that removes a PC is exempt. F.5: no endpoint next to an enemy stack ten times the mover. F.6 for naval landings (below). |
| Politics | The real `prepare_political_oc` on the constructor's supplied/Border State targets, at the full OPS value. |
| Fort, Army creation | Executed on a private clone (deterministic, no dice). A fort counts as useful only at a threatened space, the capital or a tier ≤ 5 target. |
| Naval movement (`autoplay_functions.naval_specs`) | Union: from a Union-controlled port with infantry, up to 3 SP and one general (6.11–6.12), paid by a 3-OPS OC or the Foote, Porter or Strategy Board event. Confederacy: one infantry on a riverine route. Destinations are any port the real `NavalResolver` route reaches. A landing on enemy or neutral ground is a NAVAL proposal (Union) and also ATTACK or MANEUVER; a port-to-port move into friendly ground is SUPPORT, and only to an Army, the objective or a threatened space. Packages follow Force Procedure D: the best attacking general with the most infantry for an opposed landing, the most infantry when an enemy force is within five spaces, otherwise one infantry. The real `prepare_naval_move` checks legality. An opposed landing is forecast as an amphibious battle (`naval=True`), discounted by the chance of running the guns. F.4, F.5 and the 5.29/5.34 floors apply, and so does F.6: conditional on the largest legal interceptor reaching the landing space, the battle must still meet the Dispatch gate. |
| Relief (5.61–5.64) | Only for a checkable gain (COMMAND: the present command cannot do it): no held card can activate the Army under its commander while another held card can under the replacement, or a whole-Army attack on an adjacent enemy force fails the Dispatch gate under the commander and passes under the replacement. Political rank is obeyed, so no general is promoted over a senior (no 5.64 penalty). The SW cost must leave more than 5 SW. Executed on a private clone. |
| Reorganization (5.65–5.66) | Sends a spare regular general (never an Army commander, the 5.36 second or the only leader of a large stack) to a leaderless Army or to a stack of 4+ infantry with no general. Route: friendly-controlled rail, else road of at most 10 spaces avoiding enemy control, SPs and forts. Best attacking general first. Executed on a private clone. |
| Strategic movement (Step B, 10.21–10.23) | Force Procedure I: needs are a threatened capital, threatened Armies, then other Armies up to 15 SP. Donors are lower-priority locations, keeping the 5.29/5.34 floors and the capital's soft guard, largest surplus first. Routes come from the engine's `strategic_route` (friendly rail, Union port-to-port, or the 10.21 Army-LOC receipt), within the 15/7 capacity. |
| Campaign cards | Greedy activations from the live position after each one: Dispatch purpose order, ATTACK only at its gate, then tier, theatre and name. Components are never reused (named as the Campaign ledger names them). Any general may activate. At most one activation is an ordinary naval move (4.32), chosen and screened like a normal naval play. Planned activations feed the ranking as `campaign_moves`. |
| Priority scan | Heuristic, public only. A capital is threatened when the adjacent enemy SP is at least its own SP (+2 for a fort). An Army is threatened when the adjacent enemy SP is at least 1.5× its own. Moves that add infantry there get urgency 2 (capital) or 3 (Army). A political play at ≤ 2 bot cards and ≤ 1 opponent card gets urgency 4. Union (0.3): a political placement or infantry entry in a Border State with no first controller gets urgency 3 while the Union's controlled spaces there plus its held OPS reach the threshold, closest state first; an infantry entry into a Confederate-held space of an original Union state where the Confederacy holds two or more gets urgency 3 (Design Specification 3, items 4–5). There is no certified immediate-win scan (urgency 1). |
| Doctrine (0.3–0.8) | Design Specification 4–5 and Force Procedure E. Tier 3 for both bots: every space of a Border State with no first controller (the race, with urgency 3 while the side's control there plus its held OPS reach the threshold). Union: a Confederate-held space in an original Union state, or in a Union-first Border State, where the Confederacy holds two (an infantry entry there is urgent in an original Union state, and in the last three turns in a Border State); in the Campaign, the conversion target (the Confederate state with the fewest outstanding 12.1.1 conditions). Confederacy: a space it does not hold in such a state where it already holds two. Armies of both sides spend unused movement converting the spaces they pass (the conversion march; never a coastal fort for the Confederacy). A Union attack at 1.5× the defender's SP or more uses the press gate (18/36). Union Army drives (0.8.0, Campaign): an Army with 8+ field infantry marches on the nearest undestroyed Confederate resource or the Confederate capital that it outweighs 1.5 to 1 (holders and the largest stack next to it), as tier 3, stopping short of any enemy stack its own size. |
| Objective clock | Starts with a chosen play whose target is tier ≤ 5 when no objective is live. Cleared once the target is friendly and free of enemy infantry. The engine counts the two plays. |
| 3.31 initiative | A Confederate bot goes first only by committing a held Campaign whose planned activation answers a public capital or Army threat, or secures its expiring objective (one play left, tier 3 or better, a Union force within two spaces). No Confederate victory under 17.2 is instant, so the immediate-win branch never applies. |
| Responses | The existing `ResponsePolicy`: interception, retreat before battle and interrupt decisions use the printed defense limit. |
| Phases | Engine defaults for arrivals, general placement and attrition; strategic movement as above. Confederate state conversion gets its 12.1.1 facts: no undestroyed resource space and no open (10.52) blockade-runner port in the state. Capital replacement takes the first legal site: the Union in the printed 11.23 order, the Confederacy by highest resource then name. |
| Execution fallback | If the engine rejects the chosen play, the state is restored and the next-ranked play is chosen (logged). |

## Approximate-mode conventions (each one is logged or documented)

1. **No adapter, no option.** These options are excluded:
   - the events with no effect adapter (including the naval events other than Foote, Porter and Strategy Board);
   - special-Army naval moves (6.15), cavalry-only naval moves and transfer relief (5.62);
   - battles whose prospect the engine cannot compute.

   Deviation `unsupported_option_could_outrank` records when one of them could have outranked the chosen play. The deviation rows list the option kinds.
2. **LOC.** No positive LOC through the transcribed map counts as out of supply; the engine itself answers "unknown" until the map is certified complete. Deviation `loc_uncertain_link_assumed_blocked` records cases where a specific link was uncertain, not just the global map certificate.
3. **Washington's northern rail (10.31).** An unproved connection counts as blocked: East gets 4 arrivals, not 8. Logged as `north_edge_unproved_assumed_blocked`.
4. **Confederate coastal-fort recapture.** The fort changes sides with no SW change, because 12.11 states SW effects only for removal of a Confederate fort and capture of a coastal fort. Logged as `coastal_recapture_without_sw`.
5. **Union Red River (#14).** When no executable OC plan exists, the card's OC is spent without an operation. Its printed test then applies: −5 Union SW unless a Union SP is on or adjacent to Grand Ecore. The optional PC conversion is not taken. Logged as `red_river_oc_without_operation`.
6. **Owner choices the engine leaves open.**
   - A tied defending-Corps commander: highest political rating, then the owner's Dispatch name order.
   - A loss larger than the stack's infantry: surviving cavalry are lost only after all infantry, the engine's own default.
   - A tied second-in-command when a stack over its general limit must shed generals (5.34 density repair): highest political rating, then the owner's Dispatch name order; the excess generals are the engine's default choice.
7. **Blockade-runner ports (10.52).** A port with no proved LOC to another resource through the transcribed map counts as closed (convention 2 applied to 10.52), both for the 12.1.1 state conversion and for the Confederate blockade-runner reinforcement. Logged as `blockade_port_without_proved_loc_counted_closed`; strict mode keeps it unknown.
8. **Credible interception (F.6)** is screened for naval landings only. Land moves still rely on the live response policy at execution.
9. **Interceptions at 10:1** are not attempted. 5.72 describes a moving force only, and the engine has no CRT battle for that ratio.
10. **Returned Cavalry Brigade SP (5.54).** The SP of a killed Cavalry General returns at the next Reinforcement Phase; the engine stops there. Autoplay places it after the side's Step A arrivals (or just before the general reveal on a turn with no Step A), following the settled ruling below. An SP with no legal site at all is logged as `returned_cavalry_sp_without_legal_site`.
11. **Execution retries.** A play the engine rejects at execution is undone and the next-ranked play is chosen, up to 12 times. A move rejected for a 5.29/5.34 general-limit reason excludes every move of the same force for the rest of the round. If the retries run out, the bot takes a legal discard instead of halting. Logged as `execution_rejected` and `retry_budget_discard`.

## Settled rulings

The rules leave these three points open. The project owner asked for them to be settled from the surrounding rules, so autoplay treats them as rulings, not deviations.

1. **A returning Union Cavalry Brigade SP (5.54) arrives as an ordinary Union infantry arrival.** 10.42 adds a former Cavalry Brigade SP to the Confederate reinforcements and places it under 10.43. 10.3 has no Union counterpart, so the symmetric reading adds it to the Union arrivals. It goes to a legal Union arrival site: any region's arrival space, or Washington when its northern rail LOC is proved. Within those, it uses the engine's arrival order: objective, then capital, then an Army, then the largest stack, then name. The Confederate SP follows the 10.43 exception as printed: one SP per state where possible, otherwise any Confederate-controlled space with a LOC.
2. **A blockade-runner port with no LOC to another resource is closed (10.52, for 12.1.1).** 10.52 makes that LOC one of the three conditions of an open port, so a port that lacks it is closed and does not stop the Union from taking the state. As with every LOC question (convention 2), approximate mode treats "no LOC found on the transcribed map" as no LOC. Strict mode still waits for the map to be certified complete.
3. **Relief needs a gain the present command cannot deliver, and it obeys political rank.** COMMAND allows a command change only "when that allows an objective which existing command cannot execute adequately", and pays the "normal OC and SW costs" while obeying "political rank". So relief happens only when one of two tests passes. Either no held card can activate the Army under its commander while another held card can under the replacement, or a whole-Army attack on an adjacent enemy force fails the Dispatch gate under the commander and passes under the replacement. The bot never promotes over a more senior general; it would pay the 5.64 penalty for that, and political rank rules it out. The SW cost (the relieved general's political rating) must leave the side above 5 SW.

## Engine changes made for autoplay

- `planner.plan_normal(..., approximate=True)` ranks the known plays while still reporting unresolved options that could precede them. Strict behaviour is unchanged.
- `planner.generate_proposals` asks the rules service for `function_proposals(view, dispatch)`. A service that answers replaces the relief, reorganization and naval placeholders with concrete proposals; one that does not keeps the placeholders, as before.
- Emancipation (#81) proposals carry no selector, as its effect needs none.
- Cavalry generals without a political rating no longer crash the formation constructor.
- `response_policy`: 10:1 interception forecasts return the 5.72 outcome instead of raising.
- 17.3 Campaign final adjudication at the end of Spring 1865 (`administration.campaign_final_counts`, `WorldState.validate_terminal`).

## Reading the results

These are bot-versus-bot games under the conventions above. They show how the two bots fare against each other and where the engine still lacks rules. They do not measure difficulty against a human, and they are not paper-procedure parity. Compare games only within the same autoplay version, scenario and mode.

## Results (approximate mode, November 2026)

### 1861 scenario: seeds 101–120, autoplay 0.2

20 of 20 games completed: **19 draws and 1 Confederate win** (seed 112). Seeds 102–120 ran on 0.2.0; seed 101, the only game with a relief, was rerun on 0.2.2. The 0.2.1 and 0.2.2 changes alter only games with a relief or a state conversion.

| Measure | Union | Confederacy |
| --- | --- | --- |
| Final SW, mean (range) | 95.8 (90–103) | 105.0 (97–120) |
| Final infantry, mean | 26.6 | 22.2 |
| Attacks per game | 0.85 | 2.05 |
| Naval moves per game | 2.95 | 0 |
| Reorganizations per game | 0.2 | 0 |

An option the engine could not assess could have outranked the chosen play in 8.3% of plays (37.1% on 0.1.0), mostly events with no adapter. On 0.1.0 the same 20 seeds also gave 19 draws and 1 Confederate win (seed 109). A game takes about 2.5 minutes.

### Campaign, autoplay 0.2

| Seed | Build | Result | Final SW (USA–CSA) | Union states at 17.3 | Union naval moves |
| --- | --- | --- | --- | --- | --- |
| 201 | 0.2.2 | CSA, 17.3 final count | 55–108 | 0 of 10 | 21 |
| 202 | 0.2.2 | CSA, 17.3 final count | 69–105 | 1 (Missouri and West Virginia, one cancelled) | 19 |
| 203 | 0.2.1 | CSA, 17.3 final count | 60–96 | 1 (West Virginia) | 20 |
| 204 | 0.2.2 | CSA, 17.21 at the end of Turn 11 | 55–112 | — | 16 |

Seed 203 had no relief, so 0.2.2 would play it identically. Excluded options fell to 6–13% of plays (43–54% on 0.1.x). A game takes 32–47 minutes.

Where the SW went (the `sw_steps` record, seeds 201, 202 and 204):

- Union losses: War Weariness every Fall (−20 to −23), a destroyed Union Army (−10, seed 201), Foreign Intervention (−10, seed 201), Confederate events (−13, seed 202), Army creation (−4, seed 202), the political phase (−8 in seed 202; in seed 204, −5 in each of Turns 6–11 because three or more Confederate PCs sat in an original Union state, 12.1.2) and the Red River test (−5).
- Union gains: none in seed 201, +19 in seed 204 (a Border State step, politics, events). Seed 202 gained +22: first control of Missouri and West Virginia (+12), a destroyed resource (+5) and an event (+5). No Confederate state converted and no large battle was won in either game.
- Confederate gains: +22 to +29 from first control of the Border States.

The Union lands about 20 times a game, mostly at blockade-runner ports (Morehead City, Sabine City, Pensacola, Norfolk, St. Marks). It often lands again at the same port after the first force has been driven out. These landings do not turn into state control: a Confederate state needs its threshold of spaces, no undestroyed resource and no open blockade-runner port (12.1.1). The Campaign is decided by the Border State race and by the Union never converting a Confederate state.

### Union priorities: autoplay 0.3.0 against 0.2.2, Campaign seeds 201–210

0.3.0 adds the Union Border State race and the Union-state pressure rule (Design Specification 3, items 4–5; tier 3). Strategic movement and naval packages also keep the last garrison in exposed Union-state spaces. Both arms ran the same ten seeds.

| Measure | 0.2.2 | 0.3.0 |
| --- | --- | --- |
| Confederate wins | 10 of 10 | 10 of 10 |
| Ended early by 17.21 (Confederate SW over twice the Union's) | 3 | 0 |
| Mean final SW, Union–Confederacy | 65.3–105.8 | 92.5–78.9 |
| Union ahead on SW at the end | 0 of 10 | 9 of 10 |
| Final Union control: Kentucky / Missouri / West Virginia | 0 / 2 / 5 | 9 / 9 / 8 |
| Florida converted to the Union | 1 | 4 |
| Union effective states at the 17.3 count (10 needed) | 0–2 | 1–3 |
| States cancelled at the count | 0–1 | 1–3 |
| Political-phase SW per game: Union gains / losses | +4.8 / −5.3 | +24.1 / 0 |
| Political-phase SW per game: Confederacy | +27.3 | +1.4 |

Paired by seed, final Union SW rose in all ten games (+11 to +42, mean +27.2), and Confederate SW fell by 26.9 on average.

The Union still loses every game, because 17.3 counts states, not SW. It needs 10 and reached at most 3, and each 25 SW of lead adds only one. Two levers remain:

- **Cancellations.** The Union now first-controls the Border States, but the Confederacy keeps three or more PCs inside them, and each such state cancels one Union state at the count.
- **Confederate states.** Only Florida converts. Every other Confederate state needs its threshold of spaces, no undestroyed resource and no open blockade-runner port.

Game lengths (54 and 73 minutes on average) are not comparable, because the arms shared two CPUs unevenly.

### Clearing Confederate PCs: autoplay 0.3.1 against 0.3.0, Campaign seeds 201–210

0.3.1 adds Border State clearing: a Union-first Border State's Confederate-held spaces are tier 3 once it holds two, and an infantry entry there is an emergency in the last three turns.

| Per game | 0.3.0 | 0.3.1 |
| --- | --- | --- |
| Confederate wins | 10 of 10 | 10 of 10 |
| States cancelled at the 17.3 count | 1.5 | 0.5 |
| Confederate states converted (Florida) | 0.4 | 0 |
| Union effective states (10 needed) | 1.5 | 2.0 |
| Union naval moves | 13.3 | 8.1 |
| Mean final SW, Union–Confederacy | 92.5–78.9 | 85.9–82.5 |

Clearing works and nets half a state per game. It pulls Union infantry away from the coast, though: naval moves fall by 40% and Florida stops converting.

### Conversion target: autoplay 0.3.2 against 0.3.1, Campaign seeds 201–207, 209, 210

0.3.2 adds the Union conversion target (Design Specification 4, tier 3): the Confederate state with the fewest outstanding 12.1.1 conditions. Seed 208 halted on 0.3.2 at an attrition tie the engine then could not bind; that case is now settled (Approximate-mode conventions), and the comparison uses the nine seeds both builds finished. From here on, *effective states* are the 17.3 count's own total: controlled states, less cancelled ones, plus one for each 25 SW of Union lead. (The 0.3.0 and 0.3.1 tables above leave out the SW term.)

| Per game | 0.3.1 | 0.3.2 |
| --- | --- | --- |
| Confederate wins | 9 of 9 | 9 of 9 |
| Union effective states (10 needed), mean (range) | 2.2 (1–4) | 3.2 (2–5) |
| States controlled / cancelled at the count | 2.6 / 0.6 | 2.9 / 0.2 |
| Confederate states converted | 0 | Texas twice, Florida once |
| Union naval moves | 7.9 | 10.9 |
| Mean final SW, Union–Confederacy | 87.0–81.4 | 95.0–70.1 |

A single named target brings the naval effort back to the coast and converts a Confederate state in three games of nine. It is the best Union build of the 0.3 line.

### Union conversion march and mass attack: autoplay 0.4.0 against 0.3.2, Campaign seeds 201–203

0.4.0 changes the Union only: its Armies spend unused movement converting the spaces they pass, and a Union attack at 1.5× the defender's SP or more uses the press gate of 18/36. Three games:

| Per game | 0.3.2 | 0.4.0 |
| --- | --- | --- |
| Confederate wins | 3 of 3 | 3 of 3 |
| Union effective states | 3.0 | 3.0 |
| Mean final SW, Union–Confederacy | 96.3–76.3 | 90.0–83.7 |
| Union Army moves | 0 | 0 |

Neutral: the march has almost no Army to work with, because Union Armies stay put. It is kept as the doctrine both bots share from 0.5.0.

### Confederate doctrine: autoplay 0.5.x against 0.3.2, Campaign seeds 201–207, 209, 210

0.5.0 gives the Confederate bot the Union's doctrines: the Border State race, the Army conversion march (never into a coastal fort), and tier 3 for a third Confederate PC in an original Union state or a Union-first Border State. 0.5.1 adds only robustness fixes (Approximate-mode conventions 7 and 11, and a screen for Army moves through another friendly Army). Seeds 202–204 and 206 ran on 0.5.0. Seeds 201 and 205 halted on 0.5.0 (spent retry budget; an unproved blockade port at the 10.42 arrivals), so they ran on 0.5.1 together with 207, 209 and 210; all five finished. Seed 208 is left out because 0.3.2 halted on it.

| Per game | 0.3.2 | 0.5.x |
| --- | --- | --- |
| Confederate wins | 9 of 9 | 9 of 9 |
| Union effective states (10 needed), mean (range) | 3.2 (2–5) | 1.7 (0–4) |
| States controlled / cancelled at the count | 2.9 / 0.2 | 2.0 / 0.4 |
| Final control of Kentucky, Union / Confederacy | 9 / 0 | 3 / 6 |
| Final control of Missouri, Union / Confederacy | 8 / 1 | 5 / 4 |
| Final control of West Virginia, Union / Confederacy | 6 / 3 | 5 / 4 |
| Confederate states converted to the Union | 3 (Florida 1, Texas 2) | 5 (Florida 3, Texas 2) |
| Political-phase SW per game, Union / Confederacy | +24.3 / +1.2 | +13.3 / +11.1 |
| Mean final SW, Union–Confederacy | 95.0–70.1 | 81.6–85.8 |
| Union ahead on SW at the end | 9 of 9 | 4 of 9 |
| Union naval moves | 10.9 | 12.2 |

The Confederate bot now races for the Border States and takes Kentucky in two games out of three. The SW the Union used to collect there is now split between the sides, and the Union's lead, worth a state per 25 SW at the count, is mostly gone. The Union bot still does what it did (it converts more Confederate states, not fewer), so the drop measures a stronger Confederate bot, not a weaker Union one.

### Withdrawn candidates: 0.6.0 and 0.7.0

Two further Union candidates were tried and withdrawn; their code stays in the history.

- **0.6.0** (`e413a0b`) ranked plays that change control of more spaces first, proposed an Army march converting two or more spaces as a POLITICS play, and checked F.4 with the move's own conversions applied.
- **0.7.0** (`0101d50`) added **Union Army drives**: an Army with 8+ field infantry marched its field force along the shortest land path to the nearest undestroyed Confederate resource or the Confederate capital, stopping short of any enemy stack its own size.

Against 0.5.0 on the three seeds both finished (202–204):

| Per game | 0.5.0 | 0.7.0 |
| --- | --- | --- |
| Union effective states | 2.7 | 0.7 (one game lost by 17.21 on Turn 9) |
| Mean final SW, Union–Confederacy | 90.3–80.7 | 65.7–104.7 |
| Army moves, Union / Confederacy | 0.7 / 0.7 | 9.0 / 9.0 |
| Confederate resources destroyed | 1.0 | 0.3 |

The Armies of both sides now moved constantly, but the Union's only roamed. The drive on Richmond stops next to it, never meets the attack gate, and the POLITICS marches pull the Army away across Virginia. The Union lost large battles (−5 SW each) and its Army's absence let Confederate pressure grow. 0.8.0 keeps the drive but only on objectives the Army outweighs, and drops the POLITICS marches (below).

### 1861 scenario: autoplay 0.5.1 against 0.2, seeds 101–120

20 of 20 games completed with no halt: **18 draws and 2 Confederate wins** (seeds 104 and 111; 0.2 had 19 draws and 1 Confederate win).

| Measure | 0.2 | 0.5.1 |
| --- | --- | --- |
| Final SW, mean, Union–Confederacy | 95.8–105.0 | 98.9–109.1 |
| Missouri: Union / Confederacy / undecided | 0 / 1 / 19 | 7 / 5 / 8 |
| Kentucky: Union / Confederacy / undecided | 0 / 5 / 15 | 3 / 6 / 11 |
| West Virginia: Union / Confederacy / undecided | 6 / 8 / 6 | 4 / 16 / 0 |
| Attacks per game, Union / Confederacy | 0.85 / 2.05 | 0.55 / 0.20 |
| Union naval moves per game | 2.95 | 0.45 |
| Plays an unassessable option could have outranked | 8.4% | 3.1% |

Both bots now race for the Border States, so far more of them are decided by the end of 1861, and the fighting gives way to politics. West Virginia, the cheapest state, goes to the Confederacy in 16 of 20. The 13.2 conditions are harsh (all three Border States, or the enemy's SW below 80 or 85), so a decided race still ends in a draw. A game now takes about 6.5 minutes, because six games shared two CPUs.

### Union Army drives: autoplay 0.8.0 against 0.5.x, Campaign seeds 201–206

0.8.0 is 0.5.1 plus the Union Army drive, restricted to objectives the Army outweighs 1.5 to 1 and without 0.6.0's POLITICS marches (Design Specification 5, MANEUVER). The Confederate bot is unchanged, and the drive is Campaign-only, so the 1861 results above stand for 0.8.0.

| Per game | 0.5.x | 0.8.0 |
| --- | --- | --- |
| Confederate wins | 6 of 6 | 6 of 6 |
| Union effective states (10 needed), mean (range) | 2.2 (1–4) | 2.5 (1–4) |
| States controlled / cancelled at the count | 2.7 / 0.7 | 2.2 / 0 |
| Confederate states converted to the Union | 5 | 3 |
| Confederate resources destroyed | 0.7 | 0.8 |
| SW from battles and moves, Union / Confederacy | −2.8 / −1.7 | +4.2 / −4.0 |
| Union Army moves | 1.2 | 6.5 |
| Mean final SW, Union–Confederacy | 85.0–79.8 | 88.5–82.8 |
| Execution rejections | 3.7 | 0.8 |

Seeds 201 and 205 are the 0.5.1 games, the rest 0.5.0. Paired by seed, the Union gains 0.33 effective states (−1 to +2): small, and within the noise of six games. Union Armies now move six or seven times a game; one took Memphis, another Nashville. Battles and captures now net the Union +4.2 SW a game and cost the Confederacy 4.0, where before both sides lost SW in them. No Union state was cancelled at the count (0.7 a game before). Fewer Confederate states converted (3 against 5). Excluded options rose to 10.5% of plays (5.7%); the cause was not broken down.

### Recommended build: autoplay 0.8.0

Use 0.8.0, the build on this branch: the 0.3.2 Union doctrine, the 0.4.0 Union march and mass-attack gate, the 0.5.0 Confederate doctrine, the 0.5.1 robustness fixes and the 0.8.0 Union Army drive. In bot-versus-bot play the drive is neutral on the 17.3 count. It ships because a Union bot whose Armies never leave Washington is easy for a human to exploit, while one that takes weakly held resources is not, and the six games show no loss for it. All Campaign games on 0.5.1 and 0.8.0 finished, including the two seeds that halted on 0.5.0 (they took a different course before the halting position, so neither new convention was exercised in a game), and so did all 20 games of 1861. The remaining weaknesses:

- **The Union cannot reach 10 states.** Its best game reached 5. Fall War Weariness costs it about 27 SW a game, and a Confederate state converts only with its threshold, every resource destroyed and every blockade port closed.
- **Strongly held objectives are never attacked.** A drive stops short of Richmond under the Army of Northern Virginia. There is no siege or concentration doctrine to build a 1.5:1 force.
- **Confederate Armies still rarely move**, for the original reason: movement ranks the fewest infantry exposed first.
- **Events with no adapter** are still excluded (convention 1).

### Earlier builds (0.1.x)

40 games of 1861 gave 39 draws and 1 Confederate win. Five Campaign games were all Confederate wins: three at the 17.3 count and two by 17.21 at the end of Turn 12, with final Union SW 50–77.

### How far to trust these numbers

- Excluded options remain in 4–11% of Campaign plays and 3% of 1861 plays on 0.5.1: mostly events with no effect adapter, then naval events other than Foote, Porter and Strategy Board, special-Army naval moves and the odd politics or naval move the engine cannot assess.
- The Union landing policy is the printed one: NAVAL prefers a gate, port or resource, and F.5 only forbids a 10:1 overrun. It does not look ahead to whether a small landing can hold, so the Union keeps feeding 1–3 SP detachments into the same ports.
- F.6 is screened for naval landings only.
- Execution rejections: none in 20 games of 1861 on 0.5.1; 0–13 per Campaign game (mean 4). Each one is undone and the next-ranked play chosen (convention 11), and logged.
- These are bot-versus-bot games. They do not measure difficulty against a human player.
