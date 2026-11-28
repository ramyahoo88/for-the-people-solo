# Independent Dispatch/controller and attempt-boundary review

This review covers the new simulation controller's actual Dispatch lifecycle, private replay/public information boundary and fail-closed attempt reporting. It does not certify full legal-action generation, movement, Campaign or response execution, a complete game, or campaign strength.

Five independent cases currently pass in `evidence/simulation/controller_review_assertions.py`; `controller_review_receipt.json` records the exact stable source epoch and observations. The physical rules/Dispatch documents are unchanged. The review used main paper sections1,2,4 and7 as the expected policy contract.

## Setup, normal reveals and resources

An independent Python shuffle calculation using the published24 identities per side and the controller's declared faction salts reproduces the setup response face and next normal face. Setup consumes one Dispatch for each faction's response choices. The first actual normal Strategy round reveals the next card, rather than reusing that setup face. Strategy deck zones, dice RNG, SP and normal action counts remain unchanged by these reveals.

A controlled sequence of real paid normal events—Union68, Confederate12, Union67—produces two faction alternations. Each pending normal round prepares exactly one fresh faction Dispatch. Re-entering the same pending round leaves the private deck, current card, log and full canonical state unchanged. No reveal draws a Strategy card or grants an operation.

The fixture is a declared real-card deal on the full section2 board with all130 identities conserved. It is not a sampled full game or a claim that the paper bot chose these actions from the whole map.

## Confirmed objective-clock seam and independent postfix

The initial integrated state exposed a live objective counter but did not decrement it on normal completion. With Union Kentucky commitment2, actual events68/12/67 left that Union commitment at2 throughout, even after two Union normal plays. `controller_review_before_objective.json` preserves that exact behavior and source hashes.

The model owner corrected the shared driver. The same independently run normal-event sequence now gives Union TTL2→1 after68, remains1 through the Confederate12 play, and clears the target at0 after Union67. Preparing or re-entering a normal Dispatch never advances the counter. This repairs the stored-clock contract only; no target selection, usefulness, achievement or emergency override engine is inferred.

A separate raw-reservation fixture places actual83 and89 in normal/response resolution zones to check the controller guard. It cannot reveal another Dispatch while the outer Campaign or its response is unresolved; finishing only the response still does not unlock a new normal reveal. Those low-level reservations test lifecycle gating and card conservation. They are not a complete Campaign, a verified Quaker Guns target/window, or a newly implemented response effect. A reinforcement-phase reveal is also refused unchanged.

## Replay and information boundary

Private JSON round-trip preserves the exact Dispatch pile/current/discards/RNG and pending-round token. Re-entering the restored pending round is idempotent. Recursive inspection of the public policy view finds no seed, future draw pile, RNG state or private Dispatch-state structure. Replacing concealed enemy identities with actual undealt cards while conserving all130 identities and the same public count leaves the actor's policy view unchanged.

The attempt JSON and controller documentation now explicitly disclose the replay scheme: Python `random.Random`, with separate salted faction streams. The overall engine seed is for this engine/private snapshot; entering that seed in the JavaScript helper does not reproduce its Dispatch order.

## Genuine seeded-attempt stopping

Seeds1 and2 set up the physical state, deal normal4/4 hands, take forced-default Union initiative when no Confederate Campaign is held, prepare its first normal Dispatch and stop at missing full-board candidate generation. Seed7 instead has actual Confederate Major Campaign84 and stops at the unimplemented Confederate initiative-policy decision. It does not silently give Union first move to avoid that assessment, and it has no normal Dispatch reveal yet.

All three attempts retain zero completed normal plays, real4/4 hands,122 undealt cards and no discard/removal/resolution. Their hash-chain journals validate. Restoring either already-prepared pending normal round causes no extra reveal. The summary reports three incomplete attempts, zero complete games, zero draws and null win rates. This audit's three controlled attempt starts are boundary checks, not campaign results or additions to any claimed win-rate sample.

## Recovery findings and independent postfix

A malformed private Dispatch snapshot could replace one draw-pile identity with another existing identity, leaving only23 distinct faction Dispatches. `WorldState.from_dict` accepted it, and controller preparation revealed normally. `controller_review_duplicate_snapshot_before.json` preserves the original reproduction. The underlying shared `DispatchDeck.restore` overwrites raw zones without independently conserving the24 identities.

Root added controller-side `validate_dispatches` before both the same-pending-round shortcut and public policy access, and after complete initialization. It validates both faction entries, proper side, integer seed, exactly24 unique own identities across draw/discard/current, valid current face, reshuffle counter, nonfuture prepared-round token and a restorable RNG. Generic `WorldState.from_dict` continues to defer this bot-specific validation until controller access; access now fails closed before any reveal or exposed bot face.

The independent postfix covers duplicate identity, wrong side, enemy current face, future token and malformed RNG. Every variant is refused without changing the canonical state through both preparation and public-view access. These controls are included inside the fourth of the five independent cases rather than presented as separate games.

A follow-up accepted-shape seam was also found: validation permitted `(1,1)` as a tuple prepared-round marker, while the shortcut compared it to list`[1,1]`. That accepted same-round state could reveal a second Dispatch. The original seed1 USA18→USA08 observation is retained in `controller_review_tuple_token_before.json`. Root normalized the comparison. The independent postfix now round-trips that accepted tuple state, re-enters the same round and obtains the same face and canonical hash, preserving the intended list/tuple support.

## Final scope verdict

Pass within the reviewed controller/attempt boundary. Five independent cases pass against one stable source epoch after both corrections. The pre-objective, pre-snapshot and tuple-token observations remain separately retained. The new attempt JSON/controller documentation explicitly disclose Python replay streams versus JavaScript helper seeds. No additional defect is outstanding from this review.

This does not certify the generic shared DispatchDeck for unguarded consumers, the completeness of legal-action generation, full objective selection/achievement logic, actual Campaign/response effects, full game results or campaign strength. The runner's current incomplete attempts remain excluded from every win-rate denominator. Future source changes require their own assessed scope; this report's manual conclusions bind the current receipt, not unseen later implementations.
