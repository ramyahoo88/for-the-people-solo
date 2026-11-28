# Pass09 independent paper-design readthrough

## Result

One new confirmed deterministic instruction conflict in ordinary event play: Costly Mistake's card-specific advice and its assigned target routine select different legal enemy Armies. This is a policy contradiction, not a demonstrated violation of the human rules. The original physical card permits either target; the problem is that two operators following the published bot procedure can make different choices from the same public position and actual bot hand.

No main files were changed by this reviewer. The frozen source texts, hashes, exact witness and a rating-first control are in `evidence/pass09/design/source_and_witness.json`.

## D09-1 — Costly Mistake has two target hierarchies

`data/event_policy.json` card4 says to rank eligible Armies by the highest offensive/defensive-rated subordinate, then the number of such subordinates, then proximity to the active objective. Its assigned `ENEMY_ARMY_ROSTER` routine instead ranks highest vulnerable subordinate offense+defense, **then cavalry present**, then vulnerable-subordinate count, then proximity. The cavalry tie-break is absent from the card-specific hierarchy. Neither the main rules nor the guide establishes that these conflicting card/routine instructions override one another.

Both hierarchies are visible in the actual delivered Event Guide: card004 on its opening page, and routine17 in the target-routine appendix. The helper likewise displays card guidance followed by the named target routine, so switching from paper to helper does not resolve the conflict. The extracted PDF text is retained at `evidence/pass09/design/event_guide_text.txt`; that extraction is evidence of output content, not a claim of rendered-page inspection.

### Named public witness

Constructed Fall1863 Campaign Game position, optional abilities off. It is the Confederate normal Strategy round, face-up Dispatch **CSA-06 Political Endurance**, whose first purpose is EVENT. Actual Confederate hand is **4 Costly Mistake, 68 Lincoln Declares Southern Blockade, 69 Admiral Foote**; the other two are Union-only events. Opponent card count is3. There is no live objective, mandatory instruction, immediate win/defeat, capital/Army/LOC emergency or expiring gain. Both named Union spaces are Union controlled and supplied; no movement or map-edge assumption is used in this event.

| Public enemy Army | Commander | Infantry | Vulnerable subordinates | Highest offense+defense | Vulnerable count | Cavalry present |
| --- | --- | ---: | --- | ---: | ---: | --- |
| Army of the Cumberland at Cincinnati, OH | Grant | 6 | Meade1/2, McPherson2/1, Curtis0/1 | 3 | 3 | No |
| Army of the Potomac at Columbus, OH | Hooker | 6 | Pleasonton1/2, Stoneman1/1, each an existing cavalry brigade | 3 | 2 | Yes |

Both meet the actual card's two-subordinate prerequisite. Cincinnati has4 generals and6SP; Columbus has3 generals and8SP, including its two real cavalry SP. Both meet5.29 and the15SP cap; commanding generals satisfy political hierarchy. These are already-existing organizations, so no creation, general transfer or cavalry creation occurs for free. The official1863 setup independently demonstrates an Army containing both Pleasonton and Stoneman. This constructed Campaign position does not claim to be the historical scenario setup or a played campaign.

Following the card-specific hierarchy selects **Cincinnati**: the highest-rating comparison ties, and its vulnerable roster is larger. This still holds if “such subordinates” means only those sharing the highest rating: Cincinnati has two score3 regular generals; Columbus has one score3 cavalry general. Following routine17 selects **Columbus** because cavalry presence precedes count. The two choices generate different legal random-victim pools. The bot still must randomly select the actual subordinate and then resolve the printed kill/wound roll; it never chooses an individual victim by preference.

Actual supplied face4 was independently displayed and confirms both the eligibility rule and random victim. Actual Meade, McPherson, Curtis, Grant, Hooker, Pleasonton and Stoneman counter faces were displayed for this review. Original source images were temporary and removed; their observed hashes are retained. General ratings in the receipt otherwise use the existing module transcription and do not assert a separate2024 physical-counter certification.

### Smallest repair

Make card4's hierarchy agree with routine17: **highest eligible vulnerable subordinate offense+defense; then cavalry subordinate present; then more eligible vulnerable subordinates; then nearest current objective; then ordinary Dispatch theatre/name ties.** Explicitly preserve the two-subordinate prerequisite and random actual victim. The existing routine can remain canonical; changing the row does not require changing human permissions, event quantity or resources. A single brief reference to the routine in the row would also remove duplicated ranking text, but an explicit matching summary is easier to read on the paper entry.

The choice to prioritize cavalry is original bot policy. This report does not establish that it is strategically stronger than prioritizing roster count.

### Purposeful control

Replace Meade in Cincinnati with actual Sherman, who is absent elsewhere in this constructed position. Its highest subordinate offense+defense becomes6 under the retained counter metadata, exceeding Columbus's3. Both hierarchies then select Cincinnati before their disputed tie-break. This control verifies that the reported divergence arises specifically from cavalry-versus-count ordering, rather than from a generally different highest-rating comparator. This is a static policy-comparison calculation, not execution of Costly Mistake or a campaign simulation.

## Coverage and limits

Read the current checkpoint and continuation, complete main specification, force procedure and response procedure, Dispatch metadata, selector definitions, and relevant event rows. Reviewed earlier design/usability/event/response/Campaign/endgame/Special reports before declaring this new conflict; the old reports do not identify this row4/routine17 discrepancy. Confirmed both contradictory instructions survive into the Event Guide and helper's display contract. Reviewed actual card4 and relevant counters against the narrow named witness.

This review adds no full game, campaign-strength result, physical timing, real-browser result, full-map validation or broad event-effect execution. The already-recorded limits on those topics are not recast as new defects. No new substantive planning or administration defect beyond D09-1 is confirmed by this readthrough; that bounded conclusion does not certify every ordinary-play decision.

## Final postfix review

Root aligned card4 with the existing routine17 hierarchy and rebuilt the delivered outputs. Independent final review accepts the correction: the row now explicitly requires at least two actual subordinate generals including cavalry, ranks highest vulnerable subordinate offense+defense before cavalry presence/count/objective proximity/global Dispatch ties, and leaves the actual victim random. Routine17 is byte-for-byte unchanged from the frozen baseline receipt.

The original named Cincinnati/Columbus witness now selects **Columbus under both instructions**. Replacing Cincinnati's Meade with actual Sherman still makes both select Cincinnati by the higher rating before any disputed tie-break. No permission, extra SP, card, action, die advantage or chosen-victim authority is added.

`evidence/pass09/design/postfix_review.json` freezes final source, helper and PDF hashes separately from the preserved original receipt. Fourteen focused checks pass: complete130-row helper/source and selector parity; unchanged canonical routine; matching row hierarchy, minimum eligibility and random-victim text; actual delivered Event Guide row/routine text; both named-position comparisons; and the final fallback cross-references in all130 rows, Event Guide introduction, helper UI, main procedure and quick reference. The cross-references now explicitly include other useful eligible held events before permitted discard. This accepts that textual parity cleanup; the other auditor's substantive fallback finding remains separate evidence.

PDF review here uses extracted delivered text and helper review uses actual embedded data plus its display contract. No new rendered-page, real-browser or broad event-effect execution is claimed. Main files were changed only by root; this reviewer appended owned evidence and this report. Original baseline receipt and its source texts remain intact.

Reproducibility amendment: the final review script now freshly opens the actual delivered Event Guide PDF through `fitz`, joins each page's `get_text(sort=False)` and normalizes whitespace. It does not rely on the retained text cache. All14checks still pass against the frozen final artifacts; the original layout-column false-negative history remains in the receipt. Source/output hashes were refreshed from the actual files, and the original baseline receipt remains unchanged.
