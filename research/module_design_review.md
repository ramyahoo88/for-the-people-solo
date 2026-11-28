# Independent narrow review of the initial bot specification

Reviewed the initial `docs/DESIGN_SPECIFICATION.md` and `data/dispatch_decks.json` snapshot. This review does not edit those files, certify a campaign engine, or claim tabletop playtesting.

- Specification SHA-256: `c9c9d43a3cf2cdb098ec94f98442a567971a40277d5aa38ac461a82018c6c3f1`.
- Dispatch data SHA-256: `659c4115e8e319bab5f3266fd49daf4ab8686d3c1275e49c0231777cd4c5adb4`.
- Line references below describe that snapshot; subsequent fixes may move them.
- Official rules baseline: GMT 2024, especially 3.31, 4.1, 10.61 and 11.21-11.23. The rules auditor independently confirmed findings MDR-02 and MDR-03.

## Verified strengths and boundaries

Both factions have exactly 24 Dispatch cards, all with five recognized purposes, a complete three-theatre order, a defined 18/24/27 attack threshold and a deterministic final name direction. The Strategy deck is correctly specified as 130 cards, matching both the provided module and GMT's product inventory. Optional rules are explicitly disabled for the initial profile.

The action-economy wording correctly requires a real held Strategy card for a normal action, prohibits free concentration or command changes, limits Campaign reuse, and distinguishes ordinary enemy events from their OC use. No passage claims fully simulated campaigns, proven balance or optimal play. The release-gate paragraph expressly limits the decision harness to externally validated candidate actions; that limitation should remain in any research report.

The principal release obstacle is that several normal human decisions still depend on the operator's strategic judgment. These gaps are manageable, but must be closed before describing this as a complete paper opponent.

## Findings requiring correction or explicit resolution

### MDR-01 — High: Confederate Army creation is absent from its Dispatch deck

**Evidence:** `COMMAND` appears on 6 Union cards and **zero Confederate cards**. Every Confederate card contains `SUPPORT`; 21 contain `MANEUVER` and 21 contain `POLITICS`. Main specification lines 28-29 use the first useful purpose, reaching fallback only if those purposes fail.

**Player impact:** A Confederate bot can continue concentrating or moving Corps indefinitely without choosing an available, valuable Army creation or proactive commander change. `SECURE` can include command in an emergency, and fallback can reorganize, but neither guarantees proactive command development. This particularly affects the 1861 opening, where building Armies is a normal human operation under 4.1B.

**Reproduction:** Read every CSA purpose list and count `COMMAND`; result 0. Give CSA an in-supply, friendly-controlled stack of at least five infantry with an eligible general, an unused Army counter, a 2/3 OC, a valuable achievable Army objective, no emergency and a useful support move. None of the 24 Dispatches directly requests Army creation; useful support prevents fallback.

**Smallest proposed fix:** Add `COMMAND` early enough on selected Confederate profiles to be reached, with a concrete objective-based usefulness test. A universal preparatory check may instead select a paid Army-creation action when it enables the selected objective. It must consume the same real OC and promotion/SW costs; it must never be a free pre-action.

### MDR-02 — High: arriving-general placement appears to use information not yet available

**Evidence:** Specification line 92 says: "Assign newly arriving generals to an eligible command where their actual ratings improve the highest-ranked objective."

**Expected rule:** Under 10.61 the placement space is announced before randomly revealing the arriving general. The rules auditor also verified the official June 2013 clarification about separate blind regular-general and cavalry-general pools. Mandatory leaderless-Army placement and cavalry conversion remain binding.

**Player impact:** Choosing a destination after reading the general's ratings grants the bot a placement advantage humans do not receive.

**Reproduction:** Two eligible spaces have different needs, one needing a strong attacker and one a defensive general. The quoted procedure allows selection based on the identity just drawn; legal procedure fixes the destination first.

**Smallest proposed fix:** Select an eligible destination from public command needs and the known general pool/type before revealing identity. Then reveal randomly, apply the automatic commander/cavalry effects, and repeat. Use actual ratings only for later decisions where those ratings are public.

### MDR-03 — Medium: normal-round capital relocation is an unsafe suggested response

**Evidence:** Turn priority line 25 offers "relocate lawfully" among responses to an approaching capital threat.

**Expected rule:** National capitals may never be repositioned voluntarily (11.21). Enemy occupation/battle triggers government flight under 11.22; replacement occurs during the Political Control Phase under 11.23. It is not a normal OC defense action.

**Player impact:** An operator could move the capital preemptively and avoid its capture consequences. The word "lawfully" does not supply a legal voluntary relocation window.

**Smallest proposed fix:** Remove relocation from the normal Strategy action list. Add a separate forced-replacement choice: first avoid the extra relocation-site SW penalty where possible, then prefer a supplied location with the greatest publicly assessed safety, then the printed target-name order. Preserve all mandatory penalties and legal-site restrictions.

### MDR-04 — High for paper readiness: force selection and the safety screen are undefined

**Evidence:** Lines 35, 56, 58, 62 and 64 refer to "plausible affordable local forces," a "safety screen," "sufficient force," a "viable force," necessary garrisons and "adequate survival prospect." These terms have no operational definition in this snapshot. The target ordering supplies a target, not a moving stack, SP count or pickup/dropoff plan.

**Player impact:** Two operators can choose substantially different moves from the same Dispatch and position. The player must still decide which general/force activates, how many SPs travel, how many remain, what to pick up or drop off, and whether to continue after a battle. Those are core human decisions the requested bot should make.

**Reproduction:** A target is legally reachable by two friendly formations with different leader ratings, by several possible SP commitments, and by a route passing friendly SPs. The target-tier list produces the same target but no unique legal operation. "Select sufficient force" cannot distinguish the alternatives without a criterion.

**Smallest proposed fix:** Add a compact universal movement procedure with explicit choices for (1) protected capital/gate garrisons, (2) force/leader ordering, (3) smallest SP commitment meeting the chosen combat/hold screen, (4) pickup and dropoff rules, and (5) continuation/stop conditions after a changed board. Apply the same voluntary-combat screen to attacks reached through MANEUVER, SUPPORT, RAID, NAVAL or CAMPAIGN, not solely to the ATTACK purpose. Forced events retain their official override.

### MDR-05 — Medium: Confederate initiative choice is not specified

**Expected rule:** Under 3.31 CSA may choose to act first when holding a Major/Minor Campaign, but must then use that Campaign as its event. Otherwise Union plays first.

**Player impact:** This is a missing strategic capability, not an illegal-action finding. Always yielding is legal, but loses opportunities to launch a necessary or strong Campaign before Union can respond.

**Reproduction:** Give CSA a real Campaign and two profitable compatible legal moves that will disappear after the next Union action. The policy does not decide whether to take initiative or yield, or which Dispatch supplies the pre-first-play decision.

**Smallest proposed fix:** Before deciding first player, use the current setup/previous Dispatch and the real hand to check an explicit initiative condition. Take initiative for an immediate win, prevention of an immediate catastrophe, or a sufficiently valuable legal multi-force Campaign; then consume that actual Campaign. Otherwise yield. Clarify whether the first normal Dispatch reveal happens before this choice.

### MDR-06 — Medium: response timing needs more than a check before activation

**Evidence:** Line 82 tells the operator to check before every enemy activation; the subsequent interception and retreat rules do not explicitly instruct checks at each eligible movement entry or at the combat-card window.

**Player impact:** An operator following the listed timing literally can miss an interception or retreat-before-battle that becomes relevant several spaces into the move, or reveal/play a combat response at the wrong point. Checking only once per activation is not a complete response procedure.

**Smallest proposed fix:** Provide a short timing strip: activation-declaration interrupts; eligible entered-space interception; prebattle retreat; combat-card/elite decisions at their actual windows; battle and retreat resolution; continuation checks. Each card's exact window overrides the strip. Retain the single interception-attempt limit per enemy move.

### MDR-07 — Medium: attack thresholds and the current research aid measure different things

**Evidence:** Specification line 58 requires 18/24/27 of 36 *favorable outcomes*, where the objective is achieved and a viable force remains. `research/design_prospect_tables.md` instead describes 12/18/24 raw CRT wins and explicitly excludes survival, occupancy, retreats and interception. The cautious 27 threshold is absent from that table.

**Player impact:** The proposed aid cannot directly implement the printed policy. Counting a raw CRT win can admit a battle where the attacker cannot survive to occupy the objective. Additional casualty or naval rolls also cannot be silently folded into the same 36 outcomes.

**Smallest proposed fix:** Agree one final measurable combat gate. Either compute the specified surviving/occupying outcomes with the necessary state, or use a clearly conditional raw-CRT threshold plus separate explicit survival and occupancy screens. Align all printed threshold names/numbers with the actual helper and record omissions. This is a policy/tool mismatch, not evidence of a faulty full campaign simulation.

### MDR-08 — Medium: lowest-OC-first spending can defeat reaction retention

**Evidence:** Line 76 takes the lowest eligible OC before assessing event usefulness. Line 78 describes within-turn retention, but does not give held interrupts, combat cards or Campaigns an explicit spending-protection status.

**Player impact:** The bot can repeatedly burn a useful 1-OC response for routine PC while preserving an unimportant 2-OC enemy event, leaving the event matrix's hold advice ineffective. It is a strategy weakness, not a rules violation.

**Reproduction:** The bot has a useful but not currently playable interrupt, a 2-OC enemy event, and a useful one-PC action. The printed OC procedure spends the 1-OC response regardless of its expected defensive value.

**Smallest proposed fix:** Define the per-card matrix's retention/hold result before ordinary OC selection. Spend unreserved payable cards first; break a reservation for a higher priority emergency or when required to finish the real hand legally. Then use the current lowest-OC and event-value order within the selected availability class.

### MDR-09 — Low: the three-target bound can be applied before reachability

**Evidence:** Lines 35-46 limit each purpose to three targets and order resource/port/gate targets before approach positions, without explicitly filtering the list for the current operation's reachability/usefulness before truncation.

**Player impact:** Three unreachable high-tier targets can hide an actionable lower-tier target. The operator must decide whether unreachable targets count toward the bound, causing inconsistent fallbacks.

**Smallest proposed fix:** State whether the three candidates must already be reachable/progressable by the current purpose and real held card. Discard ineligible candidates before counting the three. Never count an illegal first route as proof that the target itself is ineligible.

## Missing normal-choice coverage to track explicitly

Before a paper release, use a decision checklist that includes initiative; blind general placement; command formation/relief; force size and pickups/dropoffs; voluntary movement stopping; retreat and interception timing; elite and event-card commitment; forced capital replacement; and discretionary SP strategic movement. The present specification covers many of these by intent, but "use the actual rules" establishes legality rather than choosing among several legal human options.

## Verdict

**Sound research scaffold; hold a claim of complete paper playability.** Card counts, baseline profile, one-card action economy and honesty about limited testing are in good shape. Fix the blind-general information error and capital wording, give CSA proactive command coverage, and operationalize the remaining common decisions before testing whether the bot plays strongly. Keep verified component/decision tests separate from complete-game evidence until a separately validated full model exists.
