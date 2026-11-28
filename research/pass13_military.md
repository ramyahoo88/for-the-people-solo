# Pass 13 — real land-operation adapters

The new `src/simulation/military.py` executes explicit named ordinary Army,
Corps and Cavalry Brigade plans, plus paid Army creation and fort construction.
It supplies mechanical effects for the continuing simulation effort. It does
not generate the paper bot's decisions or establish a complete game.

## Actual verification

The author suite currently contains **40 passing methods** in
`tests/simulation/test_military.py`. These are constructed source contracts and
integration cases. They are not 37 games, physical playtests or strength data.
The post-audit result is in `evidence/pass13/military_cavalry_rank_postfix_tests.txt`.

The first 27-method run passed. Subsequent integration added the real battle,
response and Campaign adapters. One new Quaker Guns fixture was initially
illegal: it tried to attack a Nashville fort across the Clarksville river bar.
The military crossing rule correctly rejected it before either card was paid.
That fixture failure is retained in `military_quaker_fixture_failure.txt`; the
accepted fixture instead uses the printed Murfreesboro–Nashville rail without
a river bar. No engine permission was weakened to make the fixture pass.

Independent battle-author review then reproduced two actual implementation
errors: the source Cavalry General counters have no political rating (`None`),
but Army second-in-command and off-Army political-precedence comparisons had
included them. A legal Army with cavalry and a regular Corps joining a default
Army while unrelated cavalry was elsewhere could raise TypeError. All relevant
political comparisons now use regular generals only. The reviewer preserves
the original source-bound failing witnesses; two new author regressions pass.
These were engine defects, distinct from the rejected Nashville test fixture.
The reviewer also identified a real scope mistake: a whole general-only rail
move was being rejected under the Corps eight-plus-two allowance, although
5.65/5.91 allows unlimited independent general rail movement and any OC. Such a
whole general-only plan now explicitly routes to the separate reorganization
adapter with RulesBlocked, rather than being declared illegal. Temporary
general-only steps in the source 5.32 Corps pickup example remain supported.

## Source and interfaces

Authority is the locally retained GMT 2024 rulebook, especially 4.1, 4.25,
5.1–5.10, 6.24–6.26, 6.81–6.87, 11.22 and 12.2/12.6/12.11. The explicit
2014-reference graph supplies exact named edge records and end-specific bars;
full 2024 physical art parity remains unverified.

`prepare_military_move(state, graph, side, card_number, *, kind, commander,
infantry, steps, cavalry=(), companions=None, army=None,
second_in_command=None, elite=0)` binds an actual normal OC plan to its current
state and graph. The kind is `ARMY`, `CORPS` or `CAVALRY`. `MilitaryStep` records
an exact land move, Army conversion, cavalry PC removal or a named pickup/drop.

`play_prepared_military_move(driver, graph, plan, loc, *, crossing, response,
battle, context)` pays one actual OC through TurnDriver and commits all effects
atomically. Missing or materially unknown systems stop with the card, board,
logs and RNG unchanged.

`prepare_campaign_military_move` instead requires the already-reserved actual
Campaign EC. `execute_prepared_military_activation` executes that one activation
without another Strategy payment or normal-clock increment. The outer Campaign
ledger owns its real slots and used components. Any Campaign pickup requires a
caller-provided `context['campaign_pickup']` claim against unused actual pieces;
the outer adapter must report every infantry token relocation and loss.

The response callback receives `(work, formation, origin, destination, edge,
context)`, with explicit `activation`, `before_expenditure`, `entry` and
`battle_start` windows. For activation or a non-displacing conversion/removal,
origin equals destination and edge is None. Its actual paid results can cancel,
limit MPs, change the remaining formation or add `battle_context` (including
typed paid response effects). The bridge's `after_battle` hook is supported.
Mutable caller reaction state is copied; the full bridge records durable
reaction usage on the work state for rollback. The battle callback composes
with `battle.resolve_land_battle`; its explicit formal winner governs capital
flight. The supplied LOC callback is passed to battle unless context supplies
its purpose-specific LOC implementation.

## Verified behavior

- Exact actual OC costs; one normal play; all real card identities conserved.
- Army six MP, Corps eight, cavalry ten; only the latter two gain the real
  two-MP wholly friendly rail bonus. No rail doubling or Army rail bonus.
- Active commander cannot be dropped. Army command and changing
  second-in-command constraints are checked. Origin Corps companions cannot
  outrank their active general; the explicit 5.32 Burnside return/pickup example
  remains mechanically legal after departure. Actual Corps SP/companion caps,
  Cavalry Brigade indivisibility and inactive-general support are enforced.
- Named zero-cost pickups and drops keep exact board counts. Army conversion
  costs one MP and needs actual LOC before 1864. Independent cavalry's lawful
  home/Border PC removal has no invented extra MP cost (5.53 does not state one).
- B&O is unavailable for ordinary Strategy movement. The actual dotted
  Northeast Alabama paths require a Confederate general and real 3 OC, or the
  actual outer Campaign permission. Dated graph modes and every exact bar apply.
- Neither faction crosses a river into an enemy fort. Confederate crossings
  additionally require the real exact-bar naval answer; unknown is not allowed.
- Real land overruns bypass the CRT and qualify an actually held Emancipation
  card. Empty counterfort entry removes an actual fort counter to its return
  track and applies real SW. Empty land coastal-fort entry uses 6.81 capture.
- After a real successful battle occupation, a counterfort is removed only
  after all retreats. A previously garrisoned coastal fort retains its PC until
  an actual conversion; the explicit ungarrisoned land shortcut is not extended
  to that branch. Confederate coastal recapture is still blocked pending its
  specific shared SW adapter.
- Real capital flight composes with the administration adapter. A formal
  attacker loss which nevertheless occupies under 7.33 does not receive an
  invented 11.22 battle victory. A still-present capital reached by that unusual
  branch blocks a later conversion until its actual displacement ruling exists.
- Resource destruction uses the actual printed value once; Union occupation
  and PC conversion remove actual Confederate naval weapons as 6.7 requires.
- The complete Nashville battle adapter case has real casualties, retreat and
  a forced stop; its planned extra conversion is not performed. Actual Empty
  Haversacks cancels before board changes, Mud March counts an initial Army
  conversion, and Quaker Guns pays/removes #130 and draws its printed one-card
  replacement without a second normal play.

## Explicit remaining scope

The initial adapter is still partial. A complete autonomous response policy,
all-board legal candidate generation and policy replanning after a changed
battle/interrupt remain integration duties. A trusted response provider is not
replaced by an all-clear assumption merely because the opposing hand is empty;
public interception can still occur. Unit fixtures that deliberately decline
optional human reactions state that limited constructed choice.

Army transit through another Army, compulsory two-Army merger and last-SP Army
detachment repair remain blocked by this adapter. A Corps can finish at a
friendly Army and join it; a single incoming regular general can replace a
default commander with actual political-precedence SW, while simultaneous
multiple-general first-entry ordering remains unsupported. Full general
reorganization/relief, naval movement, actual retreat topology, arrivals and
every relevant event remain in their separate adapters. No completed scenario,
campaign, win rate or physical trial is claimed here.
