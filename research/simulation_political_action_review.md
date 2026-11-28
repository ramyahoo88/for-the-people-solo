# Independent normal OC political-action review

**Pass within the adapter's declared exact-OC scope after one input-order correction.** Seventeen independently written WorldState tests pass against final `political_action.py` SHA-256 `809d5b412f538eceda12dd4c180338a16cdffbf45a2c180d948d2721497e16d7`. No confirmed erroneous game effect was found in the reviewed execution branches. This does not certify all legal OC functions, all political-spending choices, candidate generation, preceding history or a full game.

## Independent expected behavior

GMT2024 section11.3 allows a real ordinary OC to place its PC markers in the specified eligible spaces, with sequential eligibility re-evaluation where earlier conversions extend a LOC. Supplied friendly infantry and the genuinely neutral Border-State exception are distinct eligibility routes. Cavalry is not infantry. An EC's separate11.3D restriction must not be applied as an OC ban on legitimate resource/coastal capture. The actual capital gate, card limits, special-card timing and real hand payment remain binding.

Sections6.7/6.84/12.2/12.4/12.11 require weapon removal, associated empty-fort effects, one-time resource destruction and direction-sensitive real SW. State-control scoring waits for its actual phase. Section17.21's instant campaign ending outside a completed PoliticalControl step cannot be postponed merely to finish further selected markers. The reviewed adapter supports the complete single/end-marker ending and explicitly blocks unresolved mid-operation ending branches atomically.

I read the actual2024 section11.3 text and17.21 timing, inspected the new adapter and shared helpers, and constructed the independent tests without importing the author's test fixtures. They use the actual244-space WorldState, actual 130-card identities, normal four-card hands, conserved19/13 infantry totals, reviewed map links and the positive LOC resolver. Constructed card hands/positions are declared fixtures, not claims that a particular seed dealt those hands or that their preceding board history was played. For a Confederate first inspected action the Union first makes an actual ordinary discard through TurnDriver, preserving normal alternation and card accounting.

## Confirmed API finding: unordered target input

Before the correction, `prepare_political_oc` tuple-converted any iterable. A set of the same three targets was accepted despite the ordered-sequence contract. Actual independent subprocess reproductions gave:

| Python hash seed | Accepted preparation order |
| --- | --- |
| 1 | Somerset, Falmouth, LexingtonKY |
| 2 | LexingtonKY, Falmouth, Somerset |

This is an API validation/determinism defect. Sequential LOC depends on target order, so accepting an unordered collection can reject a valid planned chain or select a different execution order. It was not reported as a completed illegal game. `evidence/simulation/political_action_review_unordered_before.json` retains exact pre-fix source hash and observed arrays.

The author changed input validation to require an ordered `collections.abc.Sequence`, rejecting strings/bytes, sets and mappings before payment or action mutation. The independent postfix test confirms set/mapping rejection with the complete original state hash unchanged. The author suite now has21 tests; the independent suite has17. No production file was edited by this reviewer.

## Concrete independent witnesses

- **Three-marker live LOC chain.** Four actual Union infantry are transferred within the19-SP total to Falmouth, LexingtonKY, Somerset and Knoxville. Other Kentucky approaches are closed with enemy PC. Before the operation Lexington and Somerset have unknown LOC. Actual3OC card12 converts the first three in order, and each subsequent query sees the changed clone. The fourth, now potentially supplied Knoxville garrison keeps its CSA PC because it was not selected. One real card is discarded, one normal round advances, no extra Strategy draw/SP/SW appears, and the opposing hand is unchanged. Card12's enemy event does not fire merely because it paid OC.
- **Valid-prefix rollback.** The third chain query is explicitly unknown after two supplied targets. The complete original board, hand, discard, counters and RNG hash remain unchanged; no prefix conversion leaks out.
- **Neutral Border and6.7.** Actual3OC card12 places PC at neutral Paducah/Falmouth/Lexington without querying infantry LOC. Known CSA weapons at the newly Union-controlled Paducah are removed exactly under6.7, not moved or converted into additional resources.
- **Nashville resource accounting.** Actual1OC card15 converts a supplied occupied Nashville with actual printed resource value5. Union100− becomes107+, CSA100+ becomes92−. A separately constructed already-destroyed Nashville pays no resource SW again. An unresolved counter-fort or occupied enemy capital cannot be bypassed by placing PC.
- **Direct coastal PC.** One supplied Union infantry occupies Fisher while CSA PC remains. Actual1OC political conversion captures Fisher and applies its real fort SW; an unselected occupied Pulaski remains CSA PC. Occupation is not treated as already completed political control.
- **Derived coastal effect stays local.** Actual land connections Cincinnati–Falmouth–Lexington–Somerset–Clinton–Knoxville–ClevelandTN–Dalton–KingstonGA–Atlanta–Barnesville–Macon–ColumbusGA form the constructed prior Union corridor. Intermediate resource destruction is recorded as prior state. A separately paid1OC converts only supplied ColumbusGA, destroys its actual3-point resource and flips its actually ungarrisoned associated FortGadson, removing its known ironclad. Actual combined SW becomes106+/93−. An unrelated occupied Fisher remains CSA PC and gives no free additional fort SW.
- **Correct phase boundary.** Three normal PC placements reach four Union-controlled WV spaces, but no state-control bonus/control box is awarded early. That requires the later political-state phase.
- **Native-side recovery and unsupported recapture.** A Confederate ordinary1OC removes an enemy PC from destroyed native Nashville without repairing the resource or paying SW. A CSA coastal recapture is explicitly RulesBlocked with the actual card and board unchanged, rather than guessing its unresolved source-specific effects.
- **Stale/partial input.** A changed SW state invalidates a prepared plan before effect/payment. Fewer-than-card-value placement is explicitly `RulesBlocked(partial_pc_spending)` under this initial coverage; it is not declared illegal under the human game.
- **Instant ending.** A single final resource conversion reaching CSA0 in Campaign ends the game, retains all unplayed cards, creates no next normal round and records a normal-operation reason. If that same instant ending would precede later selected placements, the unsupported branch rolls back rather than playing past the ending.

## Verification corrections and limits

One early reviewer fixture added a CSA counter-fort without removing it from the available pool. The full-state validator correctly rejected the seven-counter inventory before the political adapter ran. I corrected that fixture's pool to conserve the real six counters, then confirmed the intended `fort_capture` block. This was a test-fixture error, not a production game-effect defect. All final fixtures validate before execution.

Run `python3 evidence/simulation/political_action_review_assertions.py`. It checks the exact reviewed adapter hash before writing a receipt, then runs17 tests and retains output/source hashes for the adapter, author tests, state, card/phase/supply/graph code, card/profile data, all three map partitions and the independent script. The source bindings prevent later changes from silently inheriting this verdict. It does not reopen commercial card faces; their OC metadata was independently established earlier.

Known boundaries remain explicit: exact-OPS target lists only; no EC political events or general legal-menu generation; no campaign/history completeness; source-dependent counter-fort and CSA coastal consequences block; material LOC/resource/weapon/ending unknowns block; mid-operation instant-victory branches are unimplemented rather than rounded into an ordinary full-card result. Full games0, physical playtests0, win rates unmeasured.
