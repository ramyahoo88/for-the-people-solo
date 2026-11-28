# Pass 13 public action constructor

`src/simulation/planner.py` begins actual public-information action construction
instead of requiring the old hand-authored candidate menu. **It is not accepted
as a complete implementation of A House Divided's paper policy.** Every decision
reports `full_policy_constructor_ready: false` and names the remaining gaps.
Root must keep this gate when classifying any subsequent games.

## Interfaces

- `ActionProposal(kind,side,card_number,use,purpose,target,payload,...)` records
  one actual held-card operation; it grants no game function or activation.
- `Assessment(legal, reason, candidate_fields, execution_supported, details)` is
  returned by the live rule service. `legal` is true, false or unknown. Source
  rule services certify legality and public crisis/prospect facts; they cannot
  rewrite proposal identity, card, purpose, target or payload.
- `ActionDecision(proposal,candidate,diagnostics,blocked,reason)` contains either
  the chosen action or the material unresolved frontier.
- `plan_normal(view,graph,services,dispatch=None)` takes a public view, sourced
  graph and actual current Dispatch (explicit or `services.dispatch`). It never
  takes WorldState, the other hand or future RNG. `generate_proposals` exposes
  the raw construction separately.

The rules service supplies `assess(view,dispatch,proposal)`, and optionally
`loc_status(view,side,space)`, `port_open(view,space)` and
`global_context(view,dispatch)`. The latter must certify the full public
immediate-win/defeat/Army/checkpoint priority scan; without that actual evidence
the planner blocks instead of certifying an ordinary action. A known chosen
action's missing executor is **not** filtered out in favor of a weaker supported
action. Its `selected_execution_supported` result remains explicit for the
runner's stop gate.

## Current construction

The source constructor emits actual held-card PC, paid Army/fort creation,
Army/Corps/Division/cavalry land plans, scalar and common board-event choices,
legal-discard proposals, and visible frontiers for missing command, naval,
Campaign and event selectors. Forces use actual available infantry, actual
generals/cavalry, protected Army command positions, real activation values,
organizational floors, capital guards, field/light packages and actual graph
edge records. No future draw or general identity is used.

Known legal candidates are then subjected to the paper workload bound: three
targets per purpose, largest and cheapest formation initially, and one additional
formation only when both initial attack candidates fail. The rescue requires a
source-grounded full offensive total from the rule assessment; absent totals
block rather than substitute the commanding general alone. Current source
formation packages and legal-route discovery still have the limits below.

Unknown legality or policy facts are retained as optimistic frontier candidates.
If one could precede the selected certified action under the actual paper order,
the decision blocks. A later-purpose uncertainty can remain documented when a
fully certified earlier purpose already determines the choice, subject to the
separate complete public-priority scan. No unknown effect is declared useless
merely because an executor is missing.

## Confirmed correction and actual tests

The constructed Army guard test exposed an actual source mistake: treating
Manassas as a direct structural threat to Washington made the capital guard two,
even though the target-end blue bar and Union fort prohibit that Confederate
entry under 6.24. The planner now applies that known prohibition before the
guard. With a real constructed 3-OC payment, the field package is four of the
five initial infantry, leaving one at Washington. No pre-fix source hash was
captured, and none is invented.

The first seed-one test had also incorrectly expected a McDowell Army activation
from the actual 35/66/64/58 hand. Its highest OC is two, while McDowell requires
three. This was a test expectation error; the constructor correctly omitted
that Army. The separate guard fixture now replaces #58 with a real available
#12 in the deck, conserving every card identity. An intermediate fixture had
tried #61 already held by the other side; that fixture was corrected rather
than taking the opponent's card.

The accepted authored suite ran **13 methods, all passed, zero failures or
skips**. They test actual seed-one hands/payments, no enemy event use, real
Elite assignment, explicit unimplemented functions, input privacy, deterministic
opponent-identity permutation, refusal without the public-priority scan,
earlier/later unknown frontiers, unsupported-executor retention, immutable action
and public-input bindings, actual Strategy-round non-mutation, capital guard,
and unqualified Special-event/discard restrictions. These are constructor
contracts, not thirteen played games.

The actual seed-one USA-18 public input generated **4,054 raw proposals** in
about 0.36 seconds: four discards, 92 PC, 188 fort, 3,758 land movement, four
events, four relief and four reorganization. These are raw source proposals
before live assessment and the paper workload sieve, not 4,054 legal actions.
The original repeated per-target graph-path approach was interrupted while
running and produced no accepted result. A cached two-prefix graph traversal
removed that repeated work. Reusing a read-only public copy for assessment also
avoids thousands of full-board copies, with bindings checked before a decision
can be returned.

## Remaining acceptance gaps

1. Two structural route prefixes are not proof of the two shortest **legal**
   routes. A rejected prefix may hide another legal route. Missing paths do not
   certify unreachable targets.
2. Intermediate pickup/drop and staging operations, exact support deficits,
   source-to-target progress and dynamically needed Army LOC conversions are
   not fully constructed. Their absence can change the paper choice.
3. Several event selector envelopes remain visible unresolved proposals;
   command relief/reorganization, ordinary naval moves and compatible Campaign
   activation plans need their complete prescribed choice constructors.
4. Further public light-package interception/next-activation screens and exact
   formation preference parity require the live rule service and independent
   audit. A structural neighbor alone is not a certified threat.
5. Constructed event allocations can still require alternate allocations after
   live illegality or a changed LOC; complete sequential selector coverage is
   not certified.

These gaps are material. No complete paper-bot turn, 1861 scenario, campaign,
strength or win-rate acceptance is established by this file. Root's live rules
integration and an independent review must close them before counting complete
policy games. Paper rules, 48 Dispatch cards and the helper were unchanged.
