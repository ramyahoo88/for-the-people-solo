# Pass22 — actual Fall mandatory-phase review

This frozen read-only review covers **accepted records40–45 only**, using immutable private snapshots039–045, those six journal entries, the retained failed initiative attempt, and unchanged static sources. Record39 belongs to a different reviewer; snapshot039 is used solely as record40's before-position. The independent [audit script](../evidence/pass22/fall_phase_actual_review.py) and [receipt](../evidence/pass22/fall_phase_actual_review.json) bind canonical before/after hashes, actual receipts and source hashes.

The reviewer did not execute a game action, phase, deal, random draw or replay. Route/supply queries received a physical-board facade with no hands, deck, random state, plans or general pools. Hidden cards and random states were compared only opaquely. The one committed card99 is already public at accepted initiative45; arriving general identities are used only after their accepted simultaneous reveal43. No private hand information was sent to an actor. No production source, existing test or package was changed.

## Accepted transitions

| Actual record | Reached transition | Verified actual effect |
| --- | --- | --- |
|40 | CSA strategic movement → Union general placement | Five donors transfer seven existing infantry; CSA infantry remains24. Richmond becomes7 infantry plus Stuart's1-SP cavalry; Manassas becomes2 infantry. |
|41 | Union general placement → CSA general placement | Zero scheduled Union arrivals, zero due Union returning generals, zero destinations and zero SP/general changes. |
|42 | CSA general placement → simultaneous reveal | Two regular destinations committed at Richmond, both face down. No cavalry conversion or infantry arrival. |
|43 | Simultaneous reveal → deal | Van Dorn, then Pemberton become public at Richmond in their committed slots. No command reassignment, SP conversion or due fort/Army return. Strategic ledgers reset after the completed placement/reveal sequence. |
|44 | Actual turn3 deal → initiative | Exactly **six cards each**; draw pile112→100, discard18 unchanged, removed0 unchanged, no resolving card. No reshuffle or random-state change. |
|45 | Initiative → CSA Strategy | CSA commits public Minor Campaign99 as its required first event. Both six-card hands and all physical resources remain unchanged; initiative consumes no Strategy card and adds no normal play. |

Every accepted transition's canonical before/after state equals its journal hashes. Record40's relevant source bindings match the reviewed files, and records41–45 carry the same source binding. Later mutable current-state files are not evidence for these checks.

## Actual40: movement, capacity and ordering

The official2024 rules10.1B/10.7 skip infantry StepA on Fall1861;3.1B/10.21–10.24 still permit the real strategic-movement step. The ordinary Confederate allowance is seven in-supply infantry. Generals and Cavalry Brigades cannot use it.

| Donor | Before infantry | Actual transfer | After infantry | Receiving position |
| --- | --- | --- | --- | --- |
| Mobile |2 |2 |0 | Richmond |
| New Orleans |2 |2 |0 | Richmond |
| Charleston, SC |1 |1 |0 | Richmond |
| Morehead City |1 |1 |0 | Richmond |
| Chattanooga |1 |1 |0 | Manassas |

All five donors have no general, cavalry or Army requiring a stationary SP floor. The New Orleans fort remains a Confederate fort when its infantry leave. The complete spatial diff equals these five deductions and two receiving additions; no PC, fort, capital, general, cavalry, resource or other infantry changes are hidden in the transition. All other top-level fields compare equal, including SW, both hands/deck, random states, event/control/destruction histories, counters and the existing Union strategic ledger. Seven distinct CSA infantry tokens consume seven of seven capacity without rerouting an arriving piece as a new donor.

Each recorded route was checked edge by edge for a reviewed railroad available on turn3, correct physical endpoints, friendly Confederate control, no enemy SP/fort, and permitted actual land crossing. Each source also has a positive8.1/8.2 LOC, including a valid paired Confederate ultimate source. These are witnessed positive permissions; no complete negative-map or naval-route claim is needed. No neutral rail, naval transfer, coastal-association jump, future railroad or special Army-receipt exception is used.

The actual Charleston SC route is **Charleston–Kingston SC–Florence–Marion SC–Wilmington NC–Strickland Depot–Goldsboro–Weldon–Hickford Jct–Petersburg–Richmond**. The accepted choice's explanatory note instead lists the legal Branchville/Columbia approach. The executable payload specifies origin/destination/amount/mode, not a mandatory itinerary; the performed witness was independently checked and is legal. This is a witness difference, not an extra transfer or evidence that either route is globally preferred.

Within the five selected uncommitted donors, the sequence follows decreasing removable surplus, then the stated East/Center/West and name ties. Filling Richmond's six-infantry deficit consumes six capacity; the final available infantry goes to the secondary Manassas deficit. Richmond's eight total SP prevent the public fifteen-infantry Washington Army from meeting the ordinary at-least2:1 prebattle continuation condition there:15 is below16. This is a bounded defensive improvement, not certain protection. Manassas's secondary target is not filled at record40. The review does not certify an exhaustive donor/route/threat search, globally optimal allocation, future card availability or a future battle result.

## Actual41–43: blind arrivals and reveal

Under3.1C/10.61–10.64 and the declared core turn3 cohort, the Union has no scheduled regular or cavalry arrival. Its actual public statuses also have no due returning general. Record41's empty destination list therefore performs the required zero-arrival step; it is not an invented pass over an available general. Its only differences are the phase and administrative logs: two zero-count pool-configuration entries and the actual phase-completion entry. All physical units, cards, general pools and random states are unchanged.

The Confederate cohort is two regulars and no cavalry, with no due returning general. Before record42 there is no CSA Army requiring mandatory leaderless-Army placement and no current CSA objective selecting the earlier objective category. Richmond is the unique largest infantry force:7, versus a maximum4 elsewhere. Its positive ordinary LOC is witnessed. With Stuart already there, it contains eight actual SP and one general; the two sequential arrivals satisfy capacity even after counting the first face-down placement. Both announcements remain Richmond and neither public placement receipt exposes identity. This checks the applicable destination category and capacity without evaluating future tactical moves.

Using only the identities subsequently made public by actual43, record42's exact diff adds Van Dorn and Pemberton face down at the two committed Richmond slots, initializes their actual arrival metadata, advances to `general_reveal`, and changes the general random state. The random values or selection were not inspected or replayed. All other top-level fields remain equal, including infantry, cavalry, SW, hands, other random states and the strategic ledgers.

Actual43 occurs after both factions' completed placement steps with both pools empty. Its receipt equals the committed blind arrivals in original slot order. Those two generals become face up together; their destinations are unchanged. No Army exists there to receive a free commander/subordinate assignment. No cavalry general arrives, so there is no infantry-to-cavalry conversion. No fort or Army counter is due/returned. Both used-strategic-infantry ledgers reset at this completed reveal boundary. Every other field, including the physical board, cards and random states, is unchanged.

## Actual44–45: deal, atomic halt and initiative

Section3.2 gives turn3 **six** Strategy cards per side. Actual44 starts with both hands empty and no resolving card, deals six each, resets normal/Strategy-round counters, and reaches `initiative` without choosing a side. The undealt pile prefix and all non-draw deck fields compare equal opaquely; the draw counter increases by12. The card identities and their dealing order were not inspected for this bounded phase audit. All physical game resources and nondeck random states are unchanged. The only appended log is the count-only deal entry.

The retained `halt_045.json` records a `TypeError` from a nested `action` wrapper, `completed:false`, no winner, and before-state hash `ecf8acf7b0f2fd8290439a2120479e3e7364e2772863b80cb15ecb4ecd76382c`. That is exactly immutable044 and accepted45's before-state. The accepted retry differs only by moving `kind`, `first_side` and `campaign_card` from that wrapper to the required top level. The journal has one accepted index45; the halted attempt adds no accepted transition, play or result. Its retained file does not provide a separate after-state hash; persisted rollback is supported by the unchanged044 binding and the successful retry's identical before-state.

Actual45 follows3.31: publicly committed99 is an actually held Campaign and remains held; CSA is selected first and the stored commitment is99. Its complete diff is only phase, current side, initiative commitment and one initiative log. Both hands remain six, both normal counters remain zero, all random states and physical resources remain equal. The commitment requires99 as an event on the first normal CSA round; this review neither executes nor approves the proposed subsequent Campaign activations.

## Frozen finding

No confirmed rules or accounting defect was found in these six accepted transitions. The Charleston route-note difference and the corrected initiative adapter-shape halt are bounded as above. The frozen endpoint for this report is **accepted45, CSA to act in Strategy with public99 committed**. Later normal play, end phases and13.2 adjudication are outside this receipt. These mandatory-phase records do not constitute a completed scenario, automated game or strength sample.
