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
| Safety screen | Force Procedure F.4: the endpoint must have a real LOC; a cavalry raid that removes a PC is exempt. F.5: no endpoint next to an enemy stack ten times the mover. |
| Politics | The real `prepare_political_oc` on the constructor's supplied/Border State targets, at the full OPS value. |
| Fort, Army creation | Executed on a private clone (deterministic, no dice). A fort counts as useful only at a threatened space, the capital or a tier ≤ 5 target. |
| Naval movement (`autoplay_functions.naval_specs`) | Union: from a Union-controlled port with infantry, up to 3 SP and one general (6.11–6.12), paid by a 3-OPS OC or the Foote, Porter or Strategy Board event. Confederacy: one infantry on a riverine route. Destinations are any port the real `NavalResolver` route reaches. A landing on enemy or neutral ground is a NAVAL proposal (Union) and also ATTACK or MANEUVER; a port-to-port move into friendly ground is SUPPORT, and only to an Army, the objective or a threatened space. Packages follow Force Procedure D: the best attacking general with the most infantry for an opposed landing, the most infantry when an enemy force is within five spaces, otherwise one infantry. The real `prepare_naval_move` checks legality. An opposed landing is forecast as an amphibious battle (`naval=True`), discounted by the chance of running the guns. F.4, F.5 and the 5.29/5.34 floors apply, and so does F.6: conditional on the largest legal interceptor reaching the landing space, the battle must still meet the Dispatch gate. |
| Relief (5.61–5.64) | Only for a named gain: no held card can activate the Army under its commander but another held card can under the replacement, or the Army faces an enemy force and the replacement attacks better. The SW cost (political rating, +2 per bypassed general) must leave more than 5 SW. Executed on a private clone. |
| Reorganization (5.65–5.66) | Sends a spare regular general (never an Army commander, the 5.36 second or the only leader of a large stack) to a leaderless Army or to a stack of 4+ infantry with no general. Route: friendly-controlled rail, else road of at most 10 spaces avoiding enemy control, SPs and forts. Best attacking general first. Executed on a private clone. |
| Strategic movement (Step B, 10.21–10.23) | Force Procedure I: needs are a threatened capital, threatened Armies, then other Armies up to 15 SP. Donors are lower-priority locations, keeping the 5.29/5.34 floors and the capital's soft guard, largest surplus first. Routes come from the engine's `strategic_route` (friendly rail, Union port-to-port, or the 10.21 Army-LOC receipt), within the 15/7 capacity. |
| Campaign cards | Greedy activations from the live position after each one: Dispatch purpose order, ATTACK only at its gate, then tier, theatre and name. Components are never reused (named as the Campaign ledger names them). Any general may activate. At most one activation is an ordinary naval move (4.32), chosen and screened like a normal naval play. Planned activations feed the ranking as `campaign_moves`. |
| Priority scan | Heuristic, public only. A capital is threatened when the adjacent enemy SP is at least its own SP (+2 for a fort). An Army is threatened when the adjacent enemy SP is at least 1.5× its own. Moves that add infantry there get urgency 2 (capital) or 3 (Army). A political play at ≤ 2 bot cards and ≤ 1 opponent card gets urgency 4. There is no certified immediate-win scan (urgency 1). |
| Objective clock | Starts with a chosen play whose target is tier ≤ 5 when no objective is live. Cleared once the target is friendly and free of enemy infantry. The engine counts the two plays. |
| 3.31 initiative | A Confederate bot goes first only when a planned Campaign activation answers a public capital or Army threat. The win and expiring-objective branches are not evaluated (logged). |
| Responses | The existing `ResponsePolicy`: interception, retreat before battle and interrupt decisions use the printed defense limit. |
| Phases | Engine defaults for arrivals, general placement and attrition; strategic movement as above. Capital replacement takes the first legal site: the Union in the printed 11.23 order, the Confederacy by highest resource then name. |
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
7. **Credible interception (F.6)** is screened for naval landings only. Land moves still rely on the live response policy at execution.
8. **Interceptions at 10:1** are not attempted. 5.72 describes a moving force only, and the engine has no CRT battle for that ratio.
9. **Returned Cavalry Brigade SP (5.54).** The SP of a killed Cavalry General returns at the next Reinforcement Phase; the engine stops there. Autoplay places it after the side's Step A arrivals (or just before the general reveal on a turn with no Step A).
   - Confederacy: the 10.43 exception — a space with a LOC in a CSA-controlled original state, in a state that received no SP this phase when possible, otherwise any Confederate-controlled space with a LOC.
   - Union: 10.3 gives no placement for this SP, so it goes to an ordinary Union arrival site, chosen by the engine's arrival order. Logged as `returned_cavalry_sp_placement_convention`, as is any SP with no legal site.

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

### 1861 scenario: seeds 101–140

40 of 40 games completed: **39 draws and 1 Confederate win** (seed 109, Border State or Union SW condition). The batch ran on autoplay 0.1.0. Seeds 101–116 were replayed on 0.1.3 and reached the same final state hash in all 16 games, so these figures stand for the current build.

| Measure | Union | Confederacy |
| --- | --- | --- |
| Final SW, mean (range) | 94.8 (73–104) | 104.0 (85–120) |
| Final infantry, mean | 24.2 | 21.4 |
| Attacks per game | 1.2 | 1.9 |
| Leading purposes | Maneuver 26%, Support 25%, Politics 22% | Maneuver 36%, Politics 33%, Attack 13% |

Final Border State control: Missouri uncontrolled 28, CSA 9, USA 3; Kentucky uncontrolled 32, CSA 8; West Virginia CSA 20, USA 9, uncontrolled 11. A game takes about 2.4 minutes.

### Campaign: seeds 201–205

All five games completed, and **the Confederacy won all five**.

| Seed | Build | Result | Final SW (USA–CSA) | Union states at 17.3 |
| --- | --- | --- | --- | --- |
| 201 | 0.1.0 | CSA, 17.3 final count | 71–90 | 0 of 10 |
| 202 | 0.1.1 | CSA, 17.3 final count | 72–95 | 1 (2 controlled, 1 cancelled) |
| 203 | 0.1.3 | CSA, 17.3 final count | 77–91 | 0 |
| 204 | 0.1.1 | CSA, 17.21 at the end of Turn 12 | 57–126 | — |
| 205 | 0.1.1 | CSA, 17.21 at the end of Turn 12 | 50–120 | — |

The Union finished every game with more infantry (mean 86 vs 50) but made only 9–11 attacks per game and never came near the ten states 17.3 requires. A Campaign game takes 36–47 minutes. On 0.1.1, seed 203 stopped at Turn 11 on a returned cavalry SP (convention 9); the table shows its 0.1.3 rerun.

### How far to trust these numbers

- An excluded option could have outranked the chosen play in 37% of 1861 plays and 43–54% of Campaign plays. Most were relief and reorganization, followed by unassessed attacks, missing event adapters and naval operations.
- The missing pieces fall hardest on the Union: no naval OC or naval Campaign activations, no discretionary strategic movement, and the F.4 endpoint-LOC screen against deep moves. The Campaign result therefore says more about what the engine cannot yet do for the Union than about the printed Union bot.
- Execution rejections still occur (0.2 per 1861 game; 4–31 per Campaign game before 0.1.3, 5 on 0.1.3). Each one is retried with the next-ranked play and logged.
- These are bot-versus-bot games. They do not measure difficulty against a human player.

