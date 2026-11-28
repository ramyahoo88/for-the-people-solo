# Simulation event adapter: real payment and atomic execution

This milestone integrates the supported normal-event effect builders with the new actual `WorldState` and `TurnDriver`. It is bounded event execution, not a full-game simulation. Unsupported OC, movement, Special Event, Campaign, placement and response paths still stop; complete-game counts and win-rate claims remain zero.

## Interface and transaction

Call `play_normal_event(driver, side, card_number, choices=None)`. It accepts only EC use. It reads the actual pre-payment hand and the faction's redacted public view, prepares the supported event effect, and then invokes the normal card driver. The driver enforces actual side/phase, hand payment, qualified Emancipation precedence and committed Confederate Campaign initiative. Printed event-only removal comes from the actual card metadata. No replacement is requested, and #130 remains blocked because that battle response is not implemented here.

The driver reserves the real card in a cloned work state before applying its effects. The callback copies only the prepared SW, blockade or amphibious changes. Its receipt binds the supplied source-face SHA, event plan, actual discard/removal and rule/card references. Normal alternation, per-side play counts, Strategy play counts and final card zones are committed by the same driver transaction.

For #116, the event choice contains no future die. The callback draws exactly one d6 from the cloned game's stored dice RNG after payment is reserved, resolves the actual greater-than comparison and records the result. Failed effect execution discards the clone, including its advanced RNG; it cannot leave a spent card, shifted log, changed track or consumed random result in the original game.

Preparation occurs before reservation because the builder checks the actor's real hand. Application validates only its prepared touched inputs, phase and actor. It does not incorrectly demand the old hand after the paid card has moved to the resolution zone.

The adapter explicitly refuses ended games and any OC/discard request. It does not replace an unsupported card with an easy event or a pass. It now checks the narrow Campaign17.21 immediate Confederate-SW ending after each supported normal event. When that real effect makes Confederate SW nonpositive, it records the actual USA result at `after_effect`; the driver finishes the real card, counts that one normal play, clears the next side and enters `game_over`. A pre-existing unresolved Campaign terminal condition blocks another card atomically. The same low SW in the named1861 short scenario does not import Campaign automatic victory: its actual13.2 end-of-Fall scoring remains pending. No resource/port17.22 or other missing victory/phase system is inferred from unknown data.

## Validation

`python3 tests/simulation/test_event_adapter.py` passes fifteen tests using the exact section2 physical board and controlled real hands, with all130 identities conserved. The hands are declared fixtures, not sampled deals or full earlier game histories.

A three-play sequence gives two real alternations: Union #68 raises blockade and is removed; Confederate #12 reduces actual Union SW and is discarded; Union #67 raises amphibious rating and is discarded. The current side, per-side counts, overall count, remaining real hands and resolution zones agree, with no extra Strategy draw, SP, movement or activation.

Other assertions cover unsupported #61 without dropping its coastal-fort effect; wrong actor/phase; missing card; blocked OC execution; mandatory #81 precedence; committed Campaign initiative; Union/Confederate #26 branch distinction; and rejecting further play after an ending.

Two cloned pre-event states reproduce #116 exactly. The test observes the paid card in the actual resolution zone, absent from the remaining hand, when the resolved effect is applied. The future die cannot be supplied to the event-choice API. A deliberately injected error after that die has been drawn verifies complete rollback of board, actual card zones, log and RNG. The resulting tests establish this bounded transaction contract only.

## Remaining complete-game blockers

This integration executes the existing normal SW/naval-track builders and the single source-defined immediate Campaign SW ending. It does not add the remaining98 blocked card identities, unsupported branches, full legal-action generation, graph/LOC/naval movement, battles and responses, whole phase administration or complete-game scoring. Those still need faithful implementations and independent validation before campaign win rates exist. Production paper rules, Dispatches and player helper are unchanged by this adapter.

## Independent immediate-ending correction

The initial adapter left all victory checking unadjudicated. Independent review produced a concrete defect within its newly integrated scope: Campaign USA#18 against Confederate1− resolved its real−2 effect but could hand the next normal round to the Confederacy after the actual17.21 ending. That continuation was unsafe even while the broader engine remained incomplete. The final adapter now calls the existing Campaign instant-checkpoint predicate after supported effects and hands the genuine terminal result to the driver's independently checked stop behavior. The pure effect builder remains unchanged.

Three additional tests bind this fix: Campaign Confederate1−→−1 pays/discards#18, counts exactly one normal play and ends despite remaining hands; the same event/SW in1861 remains pending until the actual short-scenario ending; and an already-unadjudicated Campaign zero cannot receive another healing or track event. This is an actual constructed terminal-boundary test, not a completed campaign or campaign win sample. The adapter header, docstring and receipt now state this narrow supported checkpoint rather than claiming all endings are unadjudicated.
