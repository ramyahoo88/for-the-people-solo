# Independent simulation-kernel review

The current foundation passes its bounded kernel review. **Seventeen independent assertions pass**, and a separate fresh run of all **79 simulation component tests** passes with source hashes unchanged during the run. This is not a completed game, legal-action generator, full phase engine or strength result. The new runner correctly stops at its actual missing decision instead of substituting the old restricted menu.

Reviewed files are `src/simulation/state.py`, `turns.py`, `graph.py` and `victory.py`, with the source boundaries in GMT2024 sections2/3/4/5.21/5.24/5.11/10/13.2/17.21/17.3. The review changed only its own assertions/report/evidence and the separately assigned coverage inventory. Production corrections were made by the state module's author.

## Confirmed findings and corrections

### K01 — zero-SP Army accepted in a stable state

Before the author's correction, create `new_1861_state(17)`, set Washington's Union infantry to0, and call `validate()`. It accepted the Army of the Potomac marker and commander despite the Army having no infantry or cavalry. Section5.21 requires immediate Army elimination before a possible retreat can recover SP. A future effect adapter could otherwise preserve an Army and evade its actual removal/SW/return consequences.

The author added the positive-SP stable-Army invariant. The independent negative control now rejects this state, while the author's real-cavalry-only Army control remains accepted. The earlier ad hoc reproduction was reported before the formal suite existed, so no pre-fix source hash was captured for this particular gap; this limit is retained rather than inventing one.

### K02 — Army and physical-space references could disagree

Before correction, set `armies['Army of the Potomac']['space']='Richmond'` while Washington's `SpaceState.army` still points to that marker. `validate()` accepted the inconsistent state. Full-game actions could then locate or act with the same Army through incompatible references.

The author added bidirectional Army ownership/location checks and uniqueness, alongside physical general/cavalry consistency checks. The independent mismatch control now rejects. As with K01, the first ad hoc reproduction preceded the formal suite and has no retained pre-fix hash.

### K03 — fixing the Army invariant accidentally capped the entire location at15SP

The first tightened guard required all SP in an Army's space to be between1 and15. That rejected Washington with16 infantry even when15 belong to the Army and1 is an excess SP in the same space. Section5.24 explicitly leaves excess SP in the location after consolidating up to15 into the remaining Army; section5.11 places no general SP stacking cap on a space.

The exact rejected witness and source hash are retained in `core_review_army_excess_before.json`. The first17-test review has16 passing methods and one error, recorded in `core_review_pre_excess_fix.json`. Its state source hash is `5e1dbe1abc93b8ab8e6fde922649034488f9dfba0a1b39492f6592d26d8a9cf4`.

The author removed the aggregate-location upper bound while keeping the positive-SP and physical-reference checks. The seventeenth independent test now accepts the legal excess location; zero-SP and inconsistent-location controls still reject. The actual moving/assigned Army limit remains15 and belongs to the future force-assignment/movement handler. This state representation keeps aggregate infantry at the location and does not yet split Army-assigned infantry from excess; no full movement claim follows.

### Terminal-claim hardening confirmed

The review initially raised a missing-result terminal-flag risk from code inspection. The author tightened it before the fresh reproduction: setting `game_over=True` with no structured result now rejects both directly and inside a phase callback, atomically preserving the original state. This is recorded as confirmed hardening, not falsely reported as an independently reproduced current defect.

Current `validate_terminal()` checks the actual13.2 scenario/turn3/end checkpoint and non-ambiguous conditions, and the actual implemented17.21 Campaign threshold/checkpoint. Other terminal-rule integration remains unsupported and blocks explicitly. A terminal predicate or structured result does not certify a complete preceding game.

## Independent assertion coverage

Run `python3 evidence/simulation/core_review_assertions.py`. The default result is `evidence/simulation/core_review_results.json`; `--receipt` can preserve a distinct historical run.

| Boundary | Independent evidence |
|---|---|
| Official starting position | Exact Union/CSA infantry vectors,244 spaces, capitals, opposite100SW signs, McDowell Army commander, starting forts and neutral-border exceptions. |
| Actual normal hand sizes | New real deck deals4/5/6/7 and conserves all130 identities; turns1/2/3/4/13 checked. |
| Reinforcement order | Turn1 none; turn2 Union-first A/B/C plus simultaneous reveal; turn3 B/C only. |
| Saved-state reproducibility | JSON roundtrip and next Strategy draw preserve full canonical state/RNG. |
| Unsupported operation | Missing effect handler blocks without consuming the actual held card. |
| Atomic rollback | A handler changes SP/SW/log/draw state then raises; original full hash remains identical. |
| Response/card accounting | Synthetic nested response fixture spends real130, removes it, draws exactly one replacement, spends normal12 and retains the response player's ordinary round. |
| Hidden information | Exchanging equal-count enemy hand identities, changing future RNG and appending private logs does not change the policy's public view. |
| Forced Special discard | Qualified Special blocks pending real effects without spending; unqualified actual discard marks the real reshuffle. |
| Terminal flags | An unscored early terminal claim rejects and the phase transaction rolls back. |
| Army controls | Zero-SP and mismatched-location states reject; legal15-plus-excess location accepts. |
| 1861 endpoint | Strict80/85 boundaries, all-three versus two Border States, actual draw and simultaneous-condition exception. |
| Campaign automatic victory | Simultaneous zero favors Union; strictly greater than2× only at turn end; Fall1864 threshold49 versus50. |
| Campaign final arithmetic | Cancellations and full25-point positive SW steps; a negative SW differential adds no virtual states and does not subtract new ones. |
| Structural graph | A traced route remains `legal_movement_certified=False`; legal-route request and unknown construction date block. |

The nested-response and rollback callbacks are deliberately synthetic transaction fixtures. Their `EffectReceipt` values do not certify a real movement/battle/event effect. None is counted as a game or complete activation. The earlier16-test first run passed after K01/K02 were corrected; K03's later failing17-test run is preserved separately from the current passing17-test result.

The all79-component-test run is in `core_review_integrated_tests.json` and `core_review_integrated_tests_output.txt`. Source hashes were taken before and after; they match. These79 include the author's31 state/turn tests, not an extra79 games. The independent17 are separate and should not be added to the standard unit total without clearly labelling the suite.

## Source conclusions

Section13.2's simultaneous Union/Confederate conditions remain explicitly ambiguous and raise `ScoringAmbiguity`; neither an arbitrary winner nor a fabricated draw is supplied. The routine is a supplied-position predicate and is only valid after the actual Fall1861 endpoint.

The Campaign predicate's negative-differential handling is correct. Section17.3 awards equivalent states when Union SW exceeds Confederate SW; it does not impose negative equivalent states when the differential is reversed. Full25-point increments and state cancellations are tested independently. Its state counts are externally adjudicated inputs; full board/state control derivation and17.22/17.3 WorldState terminal integration remain incomplete.

The graph API is appropriately conservative: unknown properties remain unknown, parallel records survive, and structural adjacency is never returned as actual force/PC/naval-control legality. Directional crossings, dynamic naval pressure and LOC still require implementation. All244 recorded nodes do not establish a complete legal map engine.

The runner stores both hands/future randomness only in explicitly private replay snapshots; policy inputs use the redacted view. It emits incomplete attempts with no outcome and zero normal plays at the current first missing contract. No win rate or completed-game claim is supported by this milestone.

## Coverage refresh

The33-system inventory now recognizes the tested bounded foundation: **4 implemented bounded components,18 partial systems and11 blocked systems**. Every broad complete-game readiness flag remains false. The original4/9/20 baseline inventory/report are retained as `coverage_audit_baseline_manifest.json` and `coverage_audit_baseline_report.md`. New partial statuses mean components now exist, not that the full named subsystem has been completed.

Remaining critical work includes actual paper-bot candidate generation, full force/route/LOC/naval-control legality, all relevant event/response/battle/retreat consequences, arrival/strategic-movement phase effects, political control/state/SW generation and a genuinely played terminal trace. The first complete scenario must still be independently audited before sample-size or balance claims.
