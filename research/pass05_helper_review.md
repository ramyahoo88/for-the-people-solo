# Independent objective-clock review

Reviewed `src/helper.template.html` and exercised the generated candidate `/tmp/ftp-pass05-helper-clock.html` with an independently written minimal-DOM transition script. No browser access was attempted. This review does not establish layout, native file/download behavior or physical usability.

## Result

No confirmed objective-clock defect found. Ten independent transition checks pass; `evidence/pass05/helper_review_results.json` records the exact candidate SHA256. Re-run `research/pass05_helper_review.cjs` with the final shipped HTML path after integration; a candidate hash alone does not certify later bytes.

The UI explicitly starts at two before the selection play and instructs the operator to count that play as play1. Completing it leaves one, and a second normal completion expires at zero. The hint correctly includes forced normal plays and excludes responses/Campaign submoves. Counter updates are manual; revealing a Dispatch does not infer completion. This avoids a false decrement on setup draws, Undo/repeated reveals or response handling.

Old schema1 state and history lacking `objectivePlays` migrate to `null`, preserving the objective note without inventing elapsed turns. The new field accepts only null or integer0..2, with a nonblank objective required for tracked counts. Expired zero remains visibly expired through reload; explicit reselect can restart two, with Undo restoring the expired state. Changing or clearing the note makes its age unknown. Saving the identical note leaves its known clock unchanged.

Invalid-clock file imports preserve current state, Undo history and saved-local bytes. File Import validates before committing. Response and Campaign guidance lookups preserve the complete state/history. Legacy-note draws leave its clock unknown. Existing save/load/Undo/new-deck behavior remains covered by the worker's37 checks and the previous general151-check harness, subject to rerunning those against the final artifact.

## Limits and optional wording

The app cannot decide whether an objective was achieved, whether a normal play was actually completed, or whether a reselect is tactically permitted. It appropriately tells the operator to check priorities. No automated board inference should be claimed.

A changed note without starting its counter is intentionally untracked. An operator can edit an unsaved note and then press another state-changing button, which rerenders the saved text; this is existing note-editor behavior and not a new clock regression. A future usability study could assess whether a dirty-note indication is worthwhile, but no extra confirmation flow is required for this change.

The manual counter adds optional button presses in exchange for externalizing the two-play memory burden. No elapsed-time improvement or novice usability claim has been measured.
