# Pass04 paper procedure audit

Scope: desk walkthrough of actual source instructions and retained generated opening. No physical playtest, player timing or real-browser session was performed. No main files were changed by this auditor.

## Confirmed instruction ambiguity: objective clock

- Source: DESIGN_SPECIFICATION §4 says an objective lasts for “the next two normal bot plays.” FORCE_PROCEDURE §A and QUICK_REFERENCE say at most two normal bot plays, without defining whether its selection play counts.
- Impact: two conscientious operators can give a plan different commitment lengths. Selecting an objective on play1 can mean follow-through on play2 only, or follow-through on plays2 and3. The latter postpones a new Dispatch-led choice for one extra card.
- Reproduction: select a useful objective A on normal play1; after play2 A is still legal/useful but not achieved and no higher emergency applies. On play3 the face-up Dispatch prefers another purpose B. An inclusive two-play interpretation reselects; the literal “next two” interpretation advances A. No human-hand information or rule illegality is needed to produce the divergence.
- Existing implementation evidence: retained pilot32001 sets the new objective after play1 to `['West Virginia',1]`, demonstrating the inclusive-two intent. The helper intentionally stores only a note and asks the operator to review the commitment manually, so it does not resolve the wording.
- Smallest fix: “The play that selects the objective counts as play1. It may receive follow-through priority on only the next normal bot play; clear/reselect before the third. Forced normal plays count; interrupts, Campaign submoves and reinforcement choices do not.” Apply consistently to §4, FORCE§A and the quick reference. No new counter component is needed: record target plus one remaining follow-through when useful.

## Walkthrough of setup and a normal decision

Use the declared2024/130-card profile and physical Spring1861 setup. Shuffle the selected faction's24Dispatches and reveal one setup card for early choices. Before its first normal Strategy round reveal a new one. Those are intentionally two separate reveals; no contradiction found. The bot's actual Strategy hand is open to the operator and the human hand is excluded from bot decisions. The helper plainly states it draws Dispatches and leaves the real Strategy hand on the table.

For retained seed32001, first Union Dispatch USA-03 orders CAMPAIGN, MANEUVER, ATTACK, SUPPORT, POLITICS. The actual hand29/43/44/68 has no Campaign event, and no overriding emergency is configured. The restricted provider offers a useful Division transfer ColumbusOH→WheelingWV for the WestVirginia objective. The selected payment is actual43OC1, leaving the larger cards and costing one actual Strategy card. The move carries one infantry and no general; no Division pickup or immediate PC conversion is claimed. WestVirginia objective retains one follow-through play after this initial play. This walkthrough checks comprehensibility of the declared choice, not absence of stronger alternatives on the complete board.

## Administration findings and smallest optional improvements

The bounded search limits detailed formation plans but does not bound the initial inspection needed to recognize eligible targets, public threats, LOCs or routes. Its worst-case arithmetic is six initial formation plans per purpose, nine with every rescue trigger; two packages and two routes can multiply detailed plans. These are procedure bounds, not observed player workload or a predicted turn duration. An actual novice/experienced tabletop timing study is still needed.

A low-cost optional clarification: perform obvious hand/route/composition checks before battle prospect work; evaluate an identical force/target/final-DRM battle only once while those inputs stay unchanged, even when several actual cards can pay for it. The battle aid already permits unchanged-input reuse, and the same-action payment rule already recognizes equivalent actions. A sentence connecting those existing instructions could prevent repeated36-pair tallies without changing any decision.

The quick reference contains the required top-level precedence, target tiers, risk thresholds, special-card reminders and phase references on one page. Its target/route choices still rely on the full force procedure and official rules. It must remain explicitly a reference, not be described as a complete standalone bot.

No additional confirmed deterministic contradiction was found in this bounded walkthrough. Reinforcement/naval/source-rule correctness are separate audits; this report does not certify them.
