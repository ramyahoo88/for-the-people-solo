# Simulation phase components — occupation, weariness and attrition

This is the next executable stage of the complete-game validation process. It does **not** make the simulator complete and adds **zero complete games**. State-control/Mississippi scoring remains an unregistered mandatory phase, full capital replacement choices remain blocked, and material unresolved supply/casualty/ruling decisions cannot silently become successful phase completion.

## API and scope

`src/simulation/phases.py` exposes:

- `resolve_political_pc(state, loc, resource_values=None, resource_victory_status=None)` for the occupation part of Political Control step1.
- `resolve_attrition(state, loc, coastal_forage_exempt=None, shenandoah_resolved=False)` for ordinary losses with fully resolved infantry consequences.
- `resolve_weariness(state, resource_victory_status=None)` for actual Fall weariness/guilt, subject to unresolved fort-return records.
- `resolve_capital_presence_only(state)` for passing the capital segment only when no relocation is required.
- `register_phase_components(driver, loc, ...)` to register only those supported handlers. It intentionally does not register `political_state`.

A LOC callback receives the actual changing clone as `(work, side, space)`. It may return `True`, `False`, `None`, or a SupplyResult whose status is `supplied`, `out_of_supply` or `unknown`. The new `SupplyResolver(work, graph, ...).loc(side, space)` can be used directly through that wrapper. No cached initial supply mask or default all-in-supply assumption is used. The callback must have actual source/graph evidence for a negative result; unknown does not mean out of supply.

Every public mutating resolver clones the state itself and commits only after all supported consequences and validation complete. `TurnDriver.advance_phase` supplies a second outer atomic boundary. An unresolved later lookup therefore does not leave an earlier PC flip, troop loss or RNG change in the authoritative state.

## Political occupation behavior

In-supply infantry flips eligible enemy/neutral control, and home-side recovery removes the enemy marker rather than installing a redundant friendly one. The resolver repeatedly reevaluates LOC after conversions so legal PC chains extend supply. Meaningful allowed cavalry removals in friendly-home/Border spaces occur before the infantry fixed point: cavalry removes an enemy marker, never places one, and can thereby make a later infantry conversion legal. It needs no invented infantry or extra card. Cav-only positions with no enemy marker remain unchanged.

For an actual new Union resource capture, the printed value is applied once to both real SW tracks through ordinary12.4 direction rules; the destruction persists on recapture. A positive resource value from the declared component profile cannot silently be replaced by a provider's zero. Unknown original-Confederate resource identity blocks until an actual resource/non-resource answer is supplied. Coastal forts are the known separate non-resource class. Native resource recovery does not repair it or earn repeated destruction SW.

Actual Confederate coastal control changing to Union earns the real12.11±1 transaction. A new Union-controlled associated port also converts an actually ungarrisoned Confederate coastal fort under6.84; an occupied fort is not flipped that way. The eight source associations use the exact supplied space identities. A fort with unhandled general consequences or an ordinary enemy fort whose earlier battle/removal/SW has not resolved causes a blocker. This stage does not guess the SW treatment of a Confederate recapture of a Union-PC coastal fort; that source-specific path remains explicit unsupported work.

The current modeled step1 SW effects are all Union gains and Confederate losses. Consequently their within-side same-sign order is immaterial under12.4; no arbitrary mixed-sign ordering policy is introduced here. The phase checks actual Campaign17.21 SW at the end of step1 and stops before later steps when appropriate. A known remaining resource disproves17.22; otherwise complete resource/port status is required. A proven resource ending still blocks pending the full17.22 terminal adapter rather than being ignored. Campaign automatic conditions are not silently applied early to the1861 short scenario.

## Attrition behavior and explicit blocks

Normal9.1 losses use total actual SP, including cavalry. Forage9.2 is then based on the new size, not the original size. The official source examples3→2 and7→5→4 are exercised. A force of at most2SP cannot lose anything from either ordinary pass, so a supply uncertainty cannot create a fictional loss or unnecessary lookup for that size.

For material Confederate Army/Corps out-of-supply cases while all three Shenandoah spaces are Confederate-controlled, the caller must resolve8.42's one-force special supply choice; the phase does not grant it to every force. The8.3/9.2 coastal-forage uncertainty must be declared only where it changes the actual loss. A legal4SP Union Fort Monroe ends at3 if exempt and2 if forage applies; unknown blocks atomically. At3SP normal attrition already leaves2, so either reading yields2 and no extra ruling is required. The independent review also identified an unnecessary3-SP unknown-LOC abort: after normal loss leaves2, forage cannot change the result. The phase now skips that immaterial LOC lookup and records that no supply certificate was inferred.

This milestone commits fully specified infantry losses. If a loss involves cavalry-versus-infantry selection, brigade/general return tracks, Army elimination or excess/stranded-general consequences, it stops for that actual handler. It does not silently spare cavalry, remove it for free, choose the opposing player's generals, or invent immediate organizational timing after attrition. The5.29/5.34 checkpoint/timing issue remains visible rather than being resolved through a generic validator assumption.

Fall weariness removes the actual5 UnionSW; after Emancipation the actual5 Confederate guilt also applies. The normal direction change penalty is included. Summer and Spring1865 receive no Fall loss. A true Campaign ending at completed Political Control step3 stops before attrition. Any pending fort-return track record requires its actual maturation adapter, because the source timing must not be guessed.

Capital presence alone does not move a capital or award/charge replacement effects. If a capital is in its holding box, hostile-controlled or still contains an unresolved enemy force, the required flight/replacement procedure blocks.

## Validation and independent correction

Run:

```sh
python3 -m unittest discover -s tests/simulation -p 'test_phases.py' -v
```

**23 tests pass**. These tests are constructed source-grounded phase positions, not23 games. They include dynamic infantry chains, true-OOS and unknown supply, atomic rollback after an earlier certain conversion, printed Nashville5 destruction once, unknown/resource-conflict rejection, delayed coastal PC, empty-versus-garrisoned associated forts, native recovery, cavalry no-placement, exact Fall/EP direction effects, both official attrition examples, material/nonmaterial coastal ruling cases, unknown supply rollback, explicit cavalry-loss choice and missing state-control phase rejection.

The independent reviewer found a genuine initial integration defect: cavalry PC removal was being applied only after the infantry fixed point. That could leave a supplied infantry space unconverted after the cavalry opened its LOC. The correction moves those allowed removals before the first infantry LOC query. A Falmouth cavalry/Lexington infantry regression now passes with either an initially false or unknown blocked-route answer. Falmouth stays neutral; Lexington receives the actual Union marker. No paper rules changed.

LOC callbacks in the tests are explicit manually stipulated witnesses. They do not establish that all routes or every starting force's supply were independently calculated. Some fixtures preserve actual initial totalSP while redistributing positions to isolate a source rule; they do not claim a played history of those movements. No full Political Control Phase, whole turn, campaign win, balance estimate or physical playtest is added.

Primary source: [GMT2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), sections3.41–3.42,5.53–5.54,6.62/6.84,8.1–8.4,9,11.1,12.2/12.4/12.9/12.11 and17.21–17.22. Source digest4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4.

## Remaining work

Implement and independently review state-control thresholds and persistent Border-State history, actual blockade-port/Mississippi predicates, capital replacement choices, fort maturation, all reinforcement and strategic-movement steps, casualty/general repair, and their complete live-supply integration. Complete-game counting must remain blocked until the full legal-action and phase path is actually supported and a whole setup-to-ending trace has been audited.

## Source hashes

- `src/simulation/phases.py`: `2a7db1c6e4a266f6dc9d676380a5f940083b5db9c7b0308182d95047716d3e73`
- `tests/simulation/test_phases.py`: `c81db7686baa2da7a9491364293373c2f8e44db0c16b6b4d2df51a8ad43655df`


## Subsequent step2 and turn integration

A separate `src/simulation/state_control.py` now provides the conditional state-control/Mississippi step2 component documented in `research/simulation_state_control.md`. It must be registered explicitly with its real predicates; `register_phase_components` still does not silently supply those conditions. The later strict kernel smoke registers both sets and completes one declared Spring1861 human-script turn, documented in `research/simulation_turn_integration.md`. That is not paper-bot policy or a complete game. The earlier missing-step2 negative test remains useful because registering only the first component set must still block that required step.
