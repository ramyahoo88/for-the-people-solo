# Complete-game simulation acceptance audit

This audit defines what must happen before a trace may count as a completed **For the People: A House Divided** game and before its outcomes may support a win-rate table. It is a source-grounded implementation inventory, not a game simulation. The accepted baseline still has **zero complete games, zero full campaigns and zero physical playtests**.

The machine-readable contract is `data/simulation/rules_coverage.json`. It inventories 33 systems: four bounded components have direct implementation evidence, nine have partial evidence, and twenty do not yet have an accepted end-to-end implementation. New state, graph, turn-driver and event files were being built while this audit was written; a file's existence does not certify its rules. Those work-in-progress modules must be accepted by their tests and integration review before the inventory is promoted.

## Exact baseline and source precedence

The declared profile is GMT's 2024 core rulebook with all 130 real Strategy-card identities and normal hands. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off for both sides. The bot receives no additional cards, SP, actions, movement or SW. Source SHA-256 is `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`.

The supplied module contains 2014 map artwork. Its 244 space identities/coordinates are useful source metadata; they are not a verified 2024 map graph. A missing edge/property remains unknown, rather than evidence that a route is illegal. The existing land-fort mutual-elimination inference, coastal-forage ambiguity and card78 interpretation remain declared boundaries. They must be resolved or explicitly classified if a played position makes them material.

Primary source: [GMT 2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf). Relevant sections read for this audit include 2–4, 5.1–5.10, 6.1–6.8, 7.1–7.10, 8–12, 13.2 and 17.1–17.3. Existing independent rule/table reports and code were inspected as evidence, not accepted as a substitute for reading those contracts.

## Earliest unattended-game blockers

The first blocker is not statistical sample size. The current accepted program cannot derive a normal legal move, resolve every relevant event/response, trace general LOC/naval control, or complete turn2 reinforcements and subsequent political phases from the whole board. `src/policy.py` explicitly ranks **externally supplied legal candidates**. `src/combat.py` explicitly takes final DRMs/participants from its caller and omits retreats, surrender, general/elite casualties, SW, PC and movement allowances. `src/phase_math.py` supplies arithmetic after a caller decides eligibility and order.

An honest first seeded attempt is still useful: start the official state/deal, follow the actual paper policy, and stop with the exact state/card/decision when a required contract is absent. That record is an **aborted attempt**, not a game, legal draw or win. The engine must not discard an unsupported useful event, ignore a potentially higher-priority move, or treat an unverified route as illegal merely to keep playing a convenient subset.

A full move generator need not enumerate every legal action in the game. It must reproduce the actual paper bot's priority overrides, eligible purposes, bounded target/formation/package/route search, safety checks and payment choices. A manually adjudicated full trace can be a complete game if every actual decision and consequence is independently validated. It must be labelled an adjudicated game rather than unattended simulation. The existing restricted opening provider cannot establish the strength of the actual paper bot.

## Mandatory acceptance details

| System | Required boundary before a complete-game claim |
|---|---|
| Setup and real deck | Entire official1861 position, generals/Army/forts/capitals/PC/tracks; every real Strategy identity conserved across draw/hand/resolving/discard/removed zones. |
| Deal and turn schedule | **4/5/6/7** cards on turns1/2/3/4+; no Reinforcement Phase on turn1, A/B/C on turn2, B/C only on turn3. |
| Initiative and responses | CSA first only with committed held Campaign EC; alternation and unequal hands; paid interrupt retains ordinary round; finish each Campaign component and responses before the next. |
| Movement and command | Actual OC/general costs, budgets, organization/companion/density rules, pickup/drop limits, legal routes, conversion costs, actual stops and command/Army SW consequences. |
| Naval rules | Dynamic river/coastal control, forts/ironclads/guns, actual caps and special Army permissions. No-general naval movement may enter an enemy port under5.43; ordinary Division restrictions apply after entry. |
| Battle | Derive actual participants/final DRMs, then CRT; finish prebattle/forced retreat, surrender, leader/elite casualties, command change and continuation before another action. |
| LOC | Actual graph and purpose-specific supply, blocked origin, Confederate two-source condition, coastal-port exceptions and Shenandoah attrition-only case. OOS immunity is not a generic LOC. |
| Reinforcement | Actual regional/state/port arrivals, blockade rolls/SW, strategic15/7 capacity and legal paths, blind general destinations and simultaneous reveal. |
| Events | Actual held card/faction/window/targets/quantity/effects/disposition; Specials and UnionRedRiver restrictions; no silent unsupported-card fallback. |
| Political phase | Capital replacement; sequential supplied infantry conversions; real resource/fort effects; state/port/resource tests, Mississippi once, weariness/guilt and actual SW checkpoints. |
| Terminal result | Actual scenario/campaign condition at the legal time, after all preceding mandatory effects; independently recompute from terminal state and trace. |
| Reproduction | Version/source/input hashes, RNG states/rolls, private card zones retained for replay but redacted from decisions, every payment/effect logged, invariants after atomic transitions. |

### Map topology needs more than undirected adjacency

Sections6.24–6.26 and the original diagrams distinguish entry into a river space from river crossing. Dover, Paducah/Cairo and Manassas–Washington need endpoint/direction-specific blue-bar and fort restrictions. A single undirected `naval_control_crossing` Boolean cannot replace that information. Parallel road/rail/river routes must remain separate where their crossing permissions differ.

Navigation and naval-control pressure also need distinct topology. The publisher-linked historical primary Q&A confirms that a non-navigable upstream continuation can transmit pressure even when it is not a navigable movement connection. B&O special strategic use and dated Confederate rail construction likewise cannot become ordinary always-open movement edges.

### The 1861 endpoint

Section13.2 ends the scenario after Fall1861. Union conditions are control of MO/KY/WV or Confederate SW strictly below80. Confederate conditions are MO/KY control or Union SW strictly below85. With neither condition true, the result is a legal draw. Exact80/85 do not cross those SW thresholds.

The source does not explicitly order simultaneous fulfillment of Union and Confederate13.2 conditions. This should halt as `unresolved_ruling` if actually reached, unless a verified ruling or clearly labelled sensitivity profile supplies the adjudication. It is not automatically a draw, and the unresolved possibility need not prevent every otherwise decisive scenario from being tested.

Campaign automatic victory/checkpoint rules and the general sequence's reference to17.2 must remain explicit rather than being omitted because the first target is the short scenario. A source-profile decision about scenario applicability must be documented before adjudicating a material case.

### Campaign extension

The full Campaign runs Spring1861 through Spring1865 unless a legal automatic ending occurs. It additionally requires all later general arrivals, the Fall1864 UnionSW<50 test, real resource/closed-runner ending, and final ten-state adjudication with the correct original Union/Union-first-border cancellations and full25-point positive SW equivalents. A three-turn1861 result is not a full-Campaign result.

## Termination classification and denominators

| Code | Completed game? | Required handling |
|---|---|---|
| `victory` | Yes | Official win at its actual checkpoint, with all preceding required effects resolved. |
| `legal_draw` | Yes | Actual scenario endpoint with neither13.2 win condition; never a timeout substitute. |
| `unsupported_required_rule` | No | Preserve card/state/decision and missing contract; do not discard/downgrade it silently. |
| `unverified_map_or_legality` | No | Preserve unknown edge/crossing/LOC/participant branch; unknown is not false. |
| `unresolved_ruling` | No | Preserve material ambiguity and profile; sensitivity runs need distinct labels. |
| `policy_undefined` | No | Preserve the action/choice the paper instructions cannot currently supply; no invented pass. |
| `engine_error` | No | Invariant, transition, identity, replay or unexpected-exception failure; retain the seed and failure. |
| `resource_limit` | No | Time/memory/ply limit before a legal endpoint; retain continuation state. |

Report attempted seeds, completed wins/losses/legal draws and every abort category. Do not remove failures from the denominator and present the surviving easy seeds as general bot strength. If only completed games are summarized, label that percentage conditional on completion and show the abort fraction beside it.

For each measured configuration, retain faction, scenario, exact engine/policy/rules version, all assumptions, purposeful opponent policy and seed list. Report confidence intervals and actual sample size. Paired development seeds may compare a focused change; fresh confirmation seeds are needed after tuning. Bot-versus-bot and heuristic-opponent results describe those policies, not human win rates. No universal target win percentage is assumed here.

## Practical acceptance sequence

1. Accept full-state setup and actual Strategy-card/phase driver against independent setup/schedule ledgers.
2. Merge the source-traced map while preserving unresolved facts; accept legal route, dynamic naval control and purpose-specific LOC behavior.
3. Execute a logged seeded attempt until the first genuine missing contract, then implement that contract rather than relabeling the abort.
4. Complete one independently audited1861 scenario with both sides' real cards/actions and actual terminal adjudication.
5. Run a pilot matrix against distinct purposeful policies, investigate stalls/illegal decisions and then expand sample size and the Campaign scope.

The machine-readable inventory can be updated as new modules pass their contracts. This audit makes no claim that any of these acceptance gates has already produced a complete game.


## Bounded foundation refresh

After the new modules stabilized, independent review accepted their stated component contracts while keeping broad systems partial. Current status is4 bounded components implemented,18 systems partial and11 blocked. Source setup/deck/turn scaffolding, graph queries,27 complete/5 partial event-effect builders, pure victory predicates and private replay/reporting infrastructure now exist. Their relevant full-game contracts remain partial: effects, derived legality, LOC/naval control, full phases, bot choice generation and actual whole-game terminal evidence are still missing. All full-game/win-rate readiness flags remain false.

The fresh integration run passes79 simulation component tests with source hashes stable across the run. Seventeen additional independent kernel assertions pass. The latter review found and confirmed three state-invariant corrections, including preserving legal excessSP at an Army location; see `research/simulation_core_review.md` and its before/after evidence. No completed game, campaign, physical trial or win-rate observation was added. The original4/9/20 baseline is preserved in `evidence/simulation/coverage_audit_baseline_manifest.json` and `coverage_audit_baseline_report.md`.


## Positive supply and bounded endphase refresh

The new supply/PC/attrition review accepts17 independent source fixtures and49 author component tests. It fixes two positive-supply proofs that had incorrectly converted missing metadata into free coastal access, and a cavalry-before-infantry PC dependency. Current broad status is4 bounded components implemented,22 systems partial and7 blocked; all complete-game readiness flags remain false. Prior inventory is retained in `coverage_audit_pre_supply_manifest.json`. The earlier17 core assertions remain historical at their source hashes. New state-control/Mississippi code is under a separate review and is not promoted here. No game/turn was completed and no rate established. See `research/simulation_supply_phase_review.md` for exact before/after evidence and remaining contracts.
