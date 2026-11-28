# Independent design audit of the decision prototype

Scope: `src/policy.py`, `docs/DESIGN_SPECIFICATION.md`, true 1861 opening and selected hand/deck contracts. Main files were read while the parent was actively fixing them. Findings below distinguish the initially observed defect from the latest assertion outcome. This is not a complete route, event or campaign audit.

## Reproducible assertions

Run from the project root:

```
python3 research/design_policy_assertions.py
```

The first run had eight assertions: four passed and four failed. After the parent's live corrections, the final rerun passed **all eight assertions**. The latest specification also corrects blind arriving-general placement, adds an active-objective follow-through check and gives the CSA an initiative procedure. The findings below retain their exact original reproduction as regression evidence; A-D are now fixed by those passing assertions, and E is corrected in the current wording. Re-run against the final release revision before treating these statuses as current.

## A. Compulsory action can be vetoed by strategic safety

- **Impact:** the bot can return no action instead of implementing a compulsory special event in a dangerous position.
- **Expected:** rule 4.41 and specification section3.1 take precedence over an optional policy safety screen.
- **Reproduction:** own USA hand `(81,)`, mandatory IDs `(81,)`, one verified-legal Emancipation EC candidate with `urgency=0`, `event_legal=True`, and `leaves_immediate_defeat=True`.
- **Observed:** `choose` returns `None`; the rejection is the voluntary-action safety guard.
- **Source:** `rejection_reason`, the `leaves_immediate_defeat` test.
- **Smallest fix:** apply the voluntary safety restriction only to voluntary choices. At minimum a verified compulsory `urgency=0` instruction must bypass it. Already committed forced-event movement likewise needs an explicit representation rather than pretending the player may cancel the event to remain safe.
- **Assertion:** `test_compulsory_event_cannot_be_rejected_for_unsafe_position`.

## B. Unavoidable defeat can cause an illegal pass/deadlock

- **Impact:** if every action leaves the same unavoidable loss exposed, the safety filter can reject even the only legal ordinary discard. The bot must still finish its legal hand.
- **Expected:** rule4.23 requires play or legal discard when holding cards; a hopeless position does not create a pass option.
- **Reproduction:** own USA hand `(1,)`; supply the sole otherwise legal discard candidate, with `leaves_immediate_defeat=True`.
- **Observed:** no accepted candidate.
- **Source:** same hard safety rejection plus `choose`'s no-candidate result.
- **Smallest fix:** separate legality from policy safety. Prefer safe candidates when any exist; when none exist allow the best legal compulsory/fallback action and explicitly record that defeat could not be prevented. Do not silently alter the flag to make the test pass.
- **Assertion:** `test_no_pass_when_defeat_is_unavoidable`.

## C. Equal-cost own-useless and enemy events are not ordered as printed

- **Impact:** the bot may unnecessarily spend one of its own future events where the written hand rule says to spend an enemy event.
- **Expected:** specification section6 says to prefer an enemy event before an own event without a currently useful target, after the adequate OC comparison.
- **Reproduction:** USA holds #1 Empty Haversacks (own event) and #15 Mosby's Raiders (enemy event), both1OC. Provide identical legal POLITICS proposals targeting Grafton, neither with current event usefulness.
- **Observed:** both cards receive retention0; the ascending number tie spends #1.
- **Source:** `rank_key`, retention category calculation.
- **Smallest fix:** use three explicit ordinary retention classes: enemy event, currently useless own/shared event, currently useful own/shared event. Keep the expressly protected urgent-command exception distinct. Make the comparator order match the final printed wording.
- **Assertion:** `test_same_cost_enemy_event_precedes_useless_own_event`.

## D. Empty campaign payload bypasses the actual-card type guard

- **Impact:** the documented Campaign contract accepts a non-Campaign event labelled CAMPAIGN if its move payload is empty. This is an input-contract weakness rather than proof that a faithful external candidate generator would construct the bad action.
- **Expected:** a Campaign purpose requires an actual held Major/Minor Campaign EC, irrespective of payload shape.
- **Reproduction:** actual USA card #1 as verified EC, purposeCAMPAIGN, no `campaign_moves`.
- **Observed:** `campaign_error` returns early before checking event title; candidate accepted.
- **Source:** `campaign_error` early return.
- **Smallest fix:** check requested Campaign purpose/event type before the empty-payload return. Also require nonempty component sets for represented activations and consistent `special_army_naval`/`naval_activations` metadata if these are part of the harness's promised checks.
- **Assertion:** `test_campaign_purpose_requires_campaign_event_even_with_empty_moves`.

## E. Newly arriving leader placement uses information not yet available

- **Impact:** the paper procedure can deterministically place a desired arriving general in its ideal command, instead of announcing a placement space before random selection.
- **Expected:** 10.61 announces the legal space before selecting an unrevealed arriving general, with simultaneous reveal after both sides finish placement. Leaderless-Armies-first requirements remain binding.
- **Reproduction:** two eligible placement spaces and an unrevealed arriving pool containing differently rated generals. Apply specification section8's instruction to assign arriving generals where their actual ratings improve the objective.
- **Observed:** the instruction presupposes the identities/ratings of the still-unrevealed placements. An operator cannot follow it as written while remaining blind.
- **Source:** specification section8, sentence beginning "Assign newly arriving generals...".
- **Smallest fix:** rank legal placement spaces from public force needs, announce a space, randomly choose and place the next unrevealed general, repeat, and reveal at the common point. Known returned generals and rule10.62 need explicit handling under their actual rules. Any later reassignment pays its ordinary cost.
- **Metamorphic assertion to add once that subsystem exists:** permute the unrevealed pool while keeping public placement eligibility identical; the first announced space must not change.

## Fixes observed and checked during this review

1. **Compulsory Emancipation versus Foreign Intervention.** Initially both qualified specials were accepted and descending ties could choose #82 before #81. First-opportunity #81 must precede #82. The independent assertion passed after the parent's live correction.
2. **Lowest adequate OC versus event retention.** Initially useful1OC #1 could lose a same-action choice to enemy3OC #12 because retention preceded OC value. The specification's ordinary lowest-adequate-OC rule now passes its assertion. Confirm the expressly protected urgent-command exception remains deliberately worded.
3. **Empty Dispatch draw-pile restore.** Initially restoring the snapshot after24 reveals reinitialized all24 cards while retaining the current card and23 discards. The updated restore assigns the saved empty pile after construction and passes both snapshot equality and next-reveal/RNG continuation checks.
4. **Campaign IDs in source comment.** The old comment was wrong; the title-driven implementation was the relevant authority. The live comment was corrected during this review.

## Paper-policy weaknesses requiring targeted tests

These are design hypotheses and missing decisions, not demonstrated whole-game exploits:

- **Follow-through can be displaced by each new Dispatch.** The active objective ranks only after ordinary purpose, but the next normal round draws a new purpose list. A support move preparing a specific second move can be followed by politics or a generic event until the objective ages out. Consider an explicit legal follow-through check before fresh ordinary purposes, while keeping emergencies and actual hand/safety constraints ahead of it.
- **Expiry depends on the opponent too.** With two own cards left after spending interrupts, the human may still have many normal actions remaining. A state threshold is not necessarily secured for the political check merely because the bot is nearly out of cards. Use public opponent remaining-card count and credible public counterplay, or retain ordinary priority where the gain is still readily reversible.
- **Attack gates must follow battles into every purpose.** MANEUVER, SUPPORT, NAVAL, RAID and Campaign submoves can reach combat; purpose labels cannot bypass the same attack/occupation/survival policy.
- **Deterministic moving strength and source guards are incomplete.** The operator still needs a quantitative rule for how many SP move, which SP/general are picked up/dropped off, required garrisons, and when to stop/replan. A verified legal candidate does not settle those policy decisions. The module agent's separate `module_design_review.md` covers this and other normal-decision gaps.
- **Initiative needs a CSA decision rule.** Rule3.31 is a meaningful choice before normal alternating play and needs a policy for spending a real Campaign EC to act first. An order cannot grant that option without the held card.
- **130-card profile language should be explicit.** State whether optional cards111-130 are included while optional general abilities, Logistics and Operations Queue are off. "All optional rules off" alongside130 cards should not leave the deck profile to interpretation.

## Short legal hand-worked opening, true 1861 setup

This fragment is a legality/accounting check, not evidence that the current prototype generates these plays or that an entire game has been simulated. It follows the first four normal plays of the published 2024 extensive example, using actual card IDs crosschecked against the supplied module metadata/text.

Start Spring1861 from the printed setup. Reinforcement Phase is skipped. Both SW values100, USA negative side and CSA positive side. The Union hand is #29 Crittenden Compromise, #43 Kansas, #44 Western Virginia, #68 Lincoln Declares Southern Blockade. The Confederate hand is #91 Letters of Marque, #12 Cabinet Intrigue, #50 CSS Sumter, #42 Kentucky Anarchy. No Campaign is in the Confederate hand, so Union acts first.

| Normal play | Legal card use | Board/accounting result |
|---|---|---|
| Union1 | #29 as EC | Place Union PCs in neutral, unoccupied Louisville and Lexington, KY. No free movement or second card. USA still100(-); three cards remain. |
| Confederate1 | #91 as EC | CSA100(+) ->101(+). No change-of-fortune bonus because the direction remains positive; three cards remain. |
| Union2 | #43 as EC | Place the event's one infantry SP in neutral Kansas City, MO, free of CSA SP. Occupation does not immediately grant a PC; two cards remain. |
| Confederate2 | #50 as EC | USA100(-) ->99(-), with no extra momentum penalty because the direction remains negative; two cards remain. |

At this stop the Union still holds #44/#68 and the Confederacy #12/#42. The original armies and leaders have not moved. Kansas City's one SP is an event-created unit; it is not a general reinforcement, free strategic move or extra bot resource. The future Political Control Phase has not been resolved. This opening is valid under the paper rules even though it does not exercise military decisions; movement, responses, command and naval operations require additional position-specific traces.

## Verdict

A useful policy research prototype with honest external-legality boundaries. The concrete harness regressions identified here now pass, and the leader-placement wording is corrected. It is not yet a self-contained paper opponent: unresolved force/guard/response/target procedures, full event decisions and broader legality/strategy validation still need completion before calling the printed deck an autonomous rules-complete bot.
