# Independent design review: For the People card driven solo opponents

Design research and proposed policy, 25 November 2026 UTC. This is not a finished rules booklet or an empirical strength claim. The parent project owns the player-facing rules and decks.

## Recommendation

Use two faction order decks to supply strategic attention, risk posture and deterministic tie direction. Keep the original Strategy Card hand and every original rule, timing window and resource cost. An order is a decision aid, never an action, activation, event or substitute Strategy Card. Each faction needs its own priorities: the Union must damage the Confederacy's economic and political structure while preserving Washington; the Confederacy must preserve viable infrastructure and make Union prosecution of the war costly. A generic attack/defend deck will miss both incentives.

A useful compact prototype is 12-18 orders per faction, with one active order and one target marker. Retain a plan for two of the bot's own normal card plays, reevaluating its safety after every changed board state. Do not redraw merely because the first requested action is unavailable: use the order's printed preparation or fallback. Completion, illegality, end of turn or the second own card play retires the order. A compulsory event still ages it. An interrupt does not give another order or ordinary turn.

## 1. Concealed hands need an explicit implementation choice

There is a real information problem, not a wording problem. A lone player cannot inspect a whole paper hand to make all compulsory-event and reaction checks while also remaining unaware of its identities. Drawing only the next card solves concealment by weakening informed hand use and can miss compulsory timing. Drawing substitute cards until something works changes the resource economy. Neither should be silently described as equivalent to human play.

Recommended optional helper: a mechanical concealed-hand dealer with no board model, opponent model, movement search or strategic evaluation. It receives the legal dealt Strategy Cards, holds their identities privately, and executes the same printed selection rule the player follows on paper. The order deck and player-facing procedures decide the action. Inputs to the dealer are requests such as "pay a 2-OC move," "check this printed response window," or "play the highest-priority currently eligible economic event." The player supplies factual legal-condition answers. The dealer returns only the card played and the remaining hand count. Its choices are reproducible from the printed comparator and a seed.

This requires the helper to implement the complete special-card and event catalogue, not merely OC values. A prototype without that catalogue should be labelled incomplete. A paper-only fallback may use a handled/open bot hand. It preserves mechanical legality but compromises the player's uncertainty and therefore needs a candid description. Do not advertise that fallback as a fully concealed opponent.

The bot never reads the human's hand. It can consider public hand count, revealed/discarded cards, available leaders and forces, and its own legal hand. Its reaction to the same public position and same own hand must remain identical when the human's hidden cards are changed.

## 2. Separate decisions from legality

Every proposed action must pass a common legality contract before ranking:

- exact Strategy Card cost and side/event eligibility;
- correct force type, strategy rating, command and subordinate restrictions;
- legal path and MP accounting, with rail/road/river distinctions;
- supply and control at the particular rule's decision instant;
- capacity of every origin, transit and destination grouping;
- compulsory timing and campaign moved-piece exclusions;
- no unavailable fort, leader, elite marker or SP creation;
- original phase order and the applicable scenario victory timing.

Reject an illegal proposal and try the next printed proposal. Do not "repair" it by granting movement, a missing general, a PC, an extra card or an unprinted event effect. A strategic guard requirement is separate: failing it means the bot declines a legal move, not that the underlying game prohibits that move.

Sources most relevant to this contract are rules 3-8, 10-12 and the scenario's victory section. In particular, cheap OCs are not divisible generic action points: the available uses and their costs remain those in 4.1 and 5.14. Optional Operations Queue and Railroad Logistics must each have an explicit on/off configuration; avoid mixing pieces of those variants into the default.

## 3. Bounded candidate generation

Do not ask the solo player to enumerate every legal route or to "choose the best" general, target or event. Generate at most these candidates for one ordinary decision:

1. A public immediate-win candidate, if there is one.
2. A capital/supply emergency candidate, if its defined trigger is met.
3. One mission candidate using the mission's first eligible target.
4. One alternate mission candidate, only if the first is blocked or a higher difficulty expressly compares both.
5. One preparation candidate: concentrate, reorganize, create an Army, improve command or fortify, chosen by the order's printed sequence.
6. One eligible event selected by the event catalogue.
7. One PC fallback.
8. A legal discard only after all above fail or are explicitly declined by policy, respecting cards that cannot be voluntarily discarded.

This bounds candidates, not the existence of legal actions. A card can legally be spent on an inferior option if that is the bot's published policy. However, fixtures must detect repeated stalls caused by an unnecessarily narrow generator.

For a mission target, keep the selected space until completion or invalidation. Use a short printed target list plus a conditional selector; avoid a universal alphabetical scan of the entire map. Select the first target on that order's list that has a legal route for one eligible force and can be reached now or by one identified preparation. If more than one qualifies at the same printed priority, choose: fewer activations required, then fewer movement points, then less exposed ending position, then that order's ascending/descending name tie direction. The necessary space and connection metadata must be verified against the actual map before software uses this.

A force candidate is the mission's eligible Army first; then the eligible Corps with the lowest OC requirement and highest relevant battle contribution; then a Division for a legal transport/occupation mission. Use a Cavalry Brigade only for a cavalry-compatible mission. Never treat cavalry as infantry occupation or create free PCs. Corps detachment must respect locked Army commander/second-in-command restrictions.

For a route, examine a direct legal route ending in the target and one legal route avoiding intermediate enemy forces. Recheck the public board after every interruption or battle. Stop if the next step is illegal, violates the safety gate, or no longer serves the target. Do not assume that Army or Corps movement continues after every victory. Count the extra movement cost of Army PC conversion; a useful preparatory move may leave an actual friendly-controlled approach so a failed attack does not cause an avoidable retreat loss.

## 4. Faction missions that address actual victory incentives

### Union

Suggested mission families and falsifiable purpose:

- **Secure the border:** reach a real state-control threshold, particularly early, rather than scatter isolated PCs indefinitely. Check the actual state-control condition and evaluation phase.
- **Open the rivers:** remove the specific fort or ironclad obstruction that changes usable naval control or logistics. This is not equivalent to occupying Vicksburg alone; the rule's complete Mississippi list is much broader.
- **Close a blockade zone:** close a zone's last open runner port, with its associated fort and LOC requirements, rather than repeatedly take a low-value port while another remains open.
- **Break the infrastructure:** destroy an undestroyed resource, then turn that foothold into state control. Recapturing an already destroyed resource has a different marginal value.
- **Develop the navy:** play legal permanent blockade/amphibious improvements early enough to benefit, subject to caps and urgent safety.
- **Fix the field command:** legally create an Army, place cavalry intelligence, position useful subordinates, or relieve a commander when the gain justifies the real SW cost. Do not make promotions free or deterministic arriving leaders clairvoyant.
- **Maintain pressure:** threaten two theaters using distinct campaign forces; do not assume a single superior field army can win before the campaign deadline.

### Confederacy

- **Preserve the government:** defend or screen Richmond and its LOC without compulsively piling every SP there.
- **Keep an artery open:** preserve an actual runner-zone opening or viable resource/supply connection; compare marginal closures, not just printed port icons.
- **Counterstroke:** attack an exposed enemy formation when the actual battle prospects justify it; an enemy Army's elimination can matter more than occupying an empty space.
- **Hold the border:** secure a legal MO/KY threshold while it remains obtainable; do not continue spending cards for an already irreversible Union state-control result.
- **Northern pressure:** produce and preserve the actual number of Confederate PCs needed for recurring Union-state penalties or deny real Union reinforcement conditions. Merely moving cavalry into a northern state does not do that job.
- **Restore the front:** reopen a broken supply connection or recover strategically useful home territory, while remembering destroyed resources remain destroyed and Union conversion of Confederate states is irreversible.
- **Exploit initiative:** spend an actual campaign card to go first only where the extra timing is useful and there are distinct legal activations.

Avoid a hard-wired "Richmond first" Union sequence or "always defend" Confederate sequence. Opponent choices, public SW, remaining turns and the actual hand should change which mission is feasible. A historical-looking route is not automatically a strong game strategy.

## 5. Public emergency and source guards

Define emergencies operationally. A useful first prototype trigger is: an enemy force has a route for an ordinary legal activation to capture the bot's capital, remove its final viable supply source, or obtain a currently applicable automatic victory, and the proposed bot move leaves no relevant blocking defense. This public threat assessment may assume the enemy could have a 3-OC, but it must not inspect whether the human actually holds one.

At minimum, do not deliberately abandon the capital to an unopposed ordinary move; do not eliminate an Army through detachment; do not knowingly strand the mission force without a legal retreat; do not merge two Armies as a casual transport shortcut; and do not strip the only protector of a mission-critical resource/port when a cheaper source exists. One SP left in a fort is not automatically an adequate guard against a large neighboring force.

The provisional order for emergency responses should be: block with an existing force; move the threatened force to a safe legal space if appropriate; reinforce/concentrate; fortify if legal and actually helpful; disrupt the approaching force with a legal event; then make the best available legal counter-threat. A desperate attack threshold is a strategy exception, never a rule exception. If the threat cannot be averted, continue the legal game rather than grant an artificial rescue.

## 6. Combat policy: use table prospects, not a 2:1 rule

The independent narrow probe in `design_combat_probe.py` transcribes the CRT and enumerates 36 die pairs. It does not model complete battles or games. It shows why a simple SP-ratio attack test is unsuitable:

| Entering SPs | Final attacker/defender DRM | Battle class | Raw attacker CRT wins |
|---|---|---|---:|
| 6 vs 3 | 0 / 0 | Medium | 6/36 |
| 6 vs 3 | +4 / 0 | Medium | 30/36 |
| 6 vs 3 | 0 / +4 | Medium | 2/36 |
| 12 vs 12 | +4 / +8 | Large | 2/36 |
| 12 vs 12 | +8 / +4 | Large | 30/36 |

These inputs are final DRMs, not general ratings alone. Command, permitted subordinate contributions, cavalry intelligence, force ratio, forts, supply, interception and committed elites all belong in the actual DRM calculation.

The compact table generator `design_prospect_table.py` creates minimum-attacker-DRM lookups for each final defender DRM 0..9+, battle class and resource/capital status. Proposed policy thresholds are Normal 24/36, Bold 18/36 and Desperate 12/36 raw CRT wins. They are starting policy hypotheses, not measured optimal thresholds. An order may call for a bolder policy without granting extra resources.

**Do not use raw CRT victory as the sole territorial capture gate.** Under 7.33 a defender may win but be eliminated, allowing a surviving attacker to occupy an unfortified space. Exact fixture: an ordinary land attack with 2 attacking SP against 1 defending SP, final DRMs +3/0, into an unfortified resource or capital space. Every attacker roll inflicts 1 SP; the attacker loses at most 1. Conditional on no intercept/response, capture is certain across all 36 pairs even though the protected-space raw CRT win rate is only 6/36. A raw-win-only bot would miss a guaranteed capture.

The practical paper gate should therefore be:

1. Handle legal overrun and ungarrisoned land-fort capture directly.
2. Apply an unfortified-defender-elimination capture shortcut if all six attacking die results eliminate the defender and the attacker survives all six defensive results plus any compulsory retreat cost.
3. Otherwise use the raw-CRT threshold plus a survival screen, or a separately validated complete capture-prospect table.
4. For small/low-SP battles and amphibious assaults, use the complete outcome table, because survival, the continuing zero-SP fort and naval retreat exceptions are material.

For ordinary land battles, a conservative survival screen is: take the largest possible defender-inflicted CRT loss at its final DRM, cap at twice defending SP, add 1 if a losing attacker's compulsory retreat is onto an enemy PC, and require at least one additional entering SP. Recompute the battle class from the actual entering forces. This deliberately rejects some worthwhile low-SP attacks. Do not call it an exact survival probability or apply it to zero-SP coastal-fort combat without its special damage limit.

The asterisk protection is for resource/capital spaces under 7.10, not forts generally. A destroyed resource still has that defensive status. Forts also have zero-SP persistence and occupancy effects; the special cases in 18 are mandatory fixtures for an amphibious evaluator. The rules auditor should independently confirm any generalization of the no-mutual-elimination-rescue principle from the printed fort examples to ordinary land fort battles.

For field-army battles sought for SW, raw battle victory and Army survival matter. For territorial missions, capture and surviving occupation matter. Report both separately; never call either one "win probability" without specifying which outcome is meant.

## 7. Card-hand policy and event catalogue

Use all cards from the actually dealt hand, consume each exactly once and retain the original deck/discard/removal rules. Choose the cheapest adequate OC, with a printed preservation order for ties: spend an enemy-only event before a useful eligible own event, then preserve uniquely required mission events, valuable campaign cards and live responses when another card can pay. The last-card rules override these preferences. Do not preserve a card forever or carry it into the next turn contrary to normal hand exhaustion.

Each Strategy Card needs metadata for number, side, OC, event category, exact legal window, all prerequisites, required parameters, persistent effects, removal and mandatory status. A coarse category is only an index; it cannot replace an individual event's instructions.

Proposed event categories and deterministic target rules:

| Category | Bot decision and target selector |
|---|---|
| Compulsory special | Enforce the actual timing, qualification history and last-card constraints; default to playing Foreign Intervention at its first legal own opportunity even though the rule permits delay. |
| Permanent naval/economic | Play before a normal mission action when at least two relevant future reinforcement phases remain, improvement is below its legal cap, and no emergency takes precedence. Later play requires an identified immediate benefit. |
| Direct SW | Compute the actual changes including marker direction. Prefer one that crosses a current victory/foreign-intervention threshold; otherwise use a printed minimum benefit and avoid sacrificing an essential mission card. |
| Free SP/reinforcement | Place only in legal spaces. Fill the active mission's first identified shortage; then defend an exposed key space; then the highest-priority legal theater. |
| PC placement/removal | First a currently reachable real state-control/Union-state penalty threshold, then a mission LOC, then order-listed neutral/home spaces. Respect the restrictions against destroying resources, displacing capitals and taking forts through ordinary PC events. |
| Operational concentration | Use only where its rail-only concentration, destination, existing general and mandatory attack requirements are satisfied, and the resulting attack passes the relevant gate. |
| Campaign | Produce 2/3 distinct worthwhile activations before committing; track every moved piece, forbid reuse, and preserve the one-naval-move rule or consume the whole event for the special Army naval move. |
| Removal/discard | Target eligible high marginal military/economic value according to the individual card; randomly select enemy hidden cards when instructed, never choose identities from the human's concealed hand. |
| Response/interrupt | Check only its own exact timing and prerequisites; use if it prevents a listed emergency or blocks/changes a gate-passing enemy move against a key target. Otherwise hold until its last useful window or release as an OC when legally necessary. |
| Other/exceptional | Provide a bespoke dispatcher entry before claiming full card coverage. An unsupported card is a documented gap, not an invented generic effect. |

At every enemy move, including every distinct campaign activation, the player needs a short reminder to check the applicable printed response window. Some responses may trigger after a displacement or decision; do not assume every interrupt is legal at the beginning. A used interrupt costs a real hand card but does not consume the bot's upcoming ordinary strategy round. If it empties the hand, that ordinary turn is simply absent. A forced discard also does not by itself skip the victim's next normal round; Forward to Richmond has its own exception and must not be generalized.

The special-event qualification checks must be owned by the hand system, not merely by the normal-turn decision routine. A forced discard can trigger a qualifying special event. Emancipation's qualifying battle must be tracked at the correct time while it is held; a qualifying result from an earlier turn cannot be reused. If both specials are held and remain unqualified, the explicit last-card ordering matters.

## 8. Reinforcement, strategic movement and leader placement

Run reinforcement/strategic movement as their actual phase, not free operations added to the order. Use this public priority list: legally fill leaderless in-supply Armies first for arriving leaders; reinforce immediate capital/LOC needs; fill the active faction posture's useful field force; retain necessary port/resource guards; leave unused movement if no useful legal transfer remains. Respect the per-state Confederate placement and each side's actual strategic movement budget.

Leader arrival is especially easy to cheat accidentally. Announce the eligible placement space before randomly drawing the unrevealed general, obey the placement capacity including generals already there, and reveal both sides only at the actual common reveal point. Do not place "Grant in the attacking Army" by inspecting which arriving counter was randomly selected and then choosing its destination. Previously known returned leaders and leaderless-Army rules need their own exact treatment.

Do not redistribute newly generated or preexisting SP with illegal naval/rail combinations. Do not move Cavalry Brigades or generals through the infantry strategic-movement procedure. Do not use the B&O connection for normal strategy-round movement.

## 9. Difficulty and exploit searches

Keep all levels mechanically equal to a human: same hand size, forces, OCs, movement, combat, phase timing and victory criteria. Change the quality or breadth of choices. A tractable design hypothesis is: Standard compares the first feasible mission target; Veteran compares two; Expert also checks one strongest public enemy reply before committing. The extra reasoning has a real administrative cost and must be measured. Do not assume greater caution is automatically greater strength.

Targeted exploit search policies should include:

- capital feints that draw all reserves away from the real theater;
- repeated supply cuts and recovery loops;
- isolated one-SP target baiting and attacks across the small/medium/large thresholds;
- fort-zero-SP, resource-asterisk and retreat-loss traps;
- northern three-PC raids and reinforcement-capital denial;
- Union multi-theater blockade/infrastructure pressure versus Confederate concentration;
- passivity followed by a late mandatory-event/tempo surge;
- repeated protected-site occupations that gain no further resource destruction;
- cycle exploitation from predictable active mission targets;
- bot hand responses exhausted early, leaving ordinary-turn tempo disadvantages;
- mission generator blind spots when a cheap division or naval move works but its Army cannot.

A full game win-rate claim requires complete rules, map and card-event coverage and purposeful legal opponent policies. Narrow tactical enumeration, abstract mission tests and an incomplete engine do not establish whole-game balance or human playing strength.

## 10. Highest-value falsifiable acceptance tests

1. **Hidden-hand noninterference:** same public position/own hand/order/seed, two different human hands -> identical bot request and decision, until a human card is actually revealed.
2. **Actual-hand dependence:** replace the bot's only adequate OC with an inadequate one -> the expensive move is no longer proposed as payable; no replacement draw occurs.
3. **Interrupt economy:** 7 dealt cards, 2 used as interrupts -> at most 5 ordinary card plays, unless the original game's explicit card effects alter this. The opponent never gains a skipped victim round merely from interrupt use.
4. **Special timing:** compulsory qualification, in-hand history, forced discard and double-special last-card ordering all match the published rule.
5. **Campaign identity:** a piece moved or activation-cancelled earlier in the same campaign is not reactivated. At most one normal naval move, or all campaign moves consumed for the special Army naval action.
6. **Combat orientation:** attacker reads defender-loss column; defender reads attacker-loss column. Raw-result winner and actual capped casualties remain distinct.
7. **The +3/0 small protected-space fixture:** 2 attacking versus 1 unfortified defending SP captures in 36/36 conditional pairs, while raw CRT wins are 6/36. The same result is not blindly used at a fort.
8. **The 6-vs-3 fixture:** 0/0 final DRMs produce only 6/36 raw attacking wins, so a generic 2:1 "good attack" label fails.
9. **Cavalry:** no creation of PCs by a lone Cavalry Brigade or cavalry-only Army; no infantry transported with a cavalry activation; cavalry is counted once as SP and once as a general where required.
10. **Command:** Army second-in-command cannot be detached to avoid its actual restriction; promotion costs, incoming placement blindness and commander continuity are preserved.
11. **Supply/retreat:** supply is checked through the correct attack origin and cannot use a forbidden Confederate river crossing; loss on retreat onto enemy PC is included; legal Union naval retreat priority is honored.
12. **PC timing:** neutral Border State OC placements are legal as specified; displaced capital prevents ordinary OC PC placement but does not invent bans on permitted Army/event placement.
13. **Phase order:** state changes, resource destruction, change-of-fortune ordering and final victory are applied at their stated windows. Do not collapse the entire Political Control Phase into one total when an earlier step already ends the game.
14. **Reinforcement blindness:** permuting unrevealed arriving-general identities while keeping public eligibility identical cannot change the bot's announced first placement space.
15. **Progress bound:** across a suite of blocked missions and 1-OC-heavy hands, the bot reaches a legal fallback and never loops, redraws for a better order or repeatedly proposes the same failed action without exhausting a bounded list.

For each test record the rule/policy version, exact position or abstract preconditions, full own hand, public opponent information, active order, seed, chosen request, actual spent card, state delta and reason code. Seeds must cover both draw and tie randomness. Candidate-selection tests should be paired with independent legality checks rather than tests that only reproduce the same comparator's output.

## Source register and limits

- GMT, *For the People, Rules of Play, 2024 Edition*, official PDF: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf . Relevant pages: 12-15 (sequence/cards), 15-23 (movement/command), 24-30 (naval/forts), 30-35 (combat/logistics), 36-40 (reinforcements/politics/SW), 41-45 (scenario/campaign), 45-46 (variants and amphibious examples).
- GMT official current product page: https://www.gmtgames.com/p-1161-for-the-people-25th-anniversary-edition-2nd-printing.aspx . Establishes product/component provenance; the bot should still bind to a specific rules/card set rather than a future printing label.
- GMT original 2006 product page: https://www.gmtgames.com/nnfp/ftp2_main2006.html . Identifies the 20 additional cards as optional in that printing. Full optional-card support needs individual coverage and must be distinguished from a base-deck-only prototype.
- GMT CDG Solo System playsheet: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/CDG_SoloSystem/Playsheets_Pack_1.pdf . Found as an existing concealed-hand facilitation approach; it was not analyzed as an autonomous opponent and this proposal does not claim equivalence to it.

The exact CRT probe and tables were run locally; no full games, tabletop sessions or complete hidden-hand app were performed by this review. Target lists, deck frequencies, risk thresholds and difficulty differences above are design proposals awaiting the parent's implementation and testing.
