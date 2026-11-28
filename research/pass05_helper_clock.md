# Pass05 optional objective bookkeeping

## Implementation

`src/helper.template.html` adds an optional manual counter beside the existing objective note. **Save note** preserves its old role; saving a changed note clears any prior clock to unknown, while saving the identical note leaves the clock unchanged. **Start two-play objective** explicitly records two remaining normal plays before the objective-selection play. After each completed normal bot Strategy play, including a forced play, the operator clicks **Complete bot play**. Responses and Campaign submoves do not count. Revealing a Dispatch never changes the clock.

At zero the completion button is disabled and the note is visibly labelled expired, with an instruction to clear or reselect it after checking normal priorities. The helper retains the note as a record, not as a live commitment. Explicitly starting it again is a new operator choice; repeated start at two and repeated completion at zero do not grow history. No card, activation, board decision or hidden hand is automated.

The state field is `objectivePlays`, either null (untracked/unknown), 0 (expired), 1 or 2. Schema1 files and local history without this field migrate to null without guessing elapsed plays. A non-null count requires a nonblank objective. Invalid range/type or inconsistent states are rejected atomically on file import. Undo, local reload and file save/load preserve the count. New shuffled decks clear note and counter, and Undo restores both.

## Verification

New `evidence/helper_clock_harness.cjs` executes actual helper JavaScript with a minimal Node DOM. It accepts an optional HTML path as argv2; without it, it uses the shipped helper. Its37 checks cover fresh/empty state, explicit start, completion1/0, saturation, same-note idempotence, changed/cleared notes, draw independence, deck reset/Undo, file/local/history migration, export/import/Undo and invalid state rejection.

A temporary build at `/tmp/ftp-pass05-helper-clock.html` passed all37checks on25November2026. The shared `output/` artifact was not built by this worker; root should rebuild it and rerun both the existing151-check harness and this new one. This worker changed only the template, this harness and this report.

Reproduction after root's build:

```
python3 scripts/build_helper.py
node evidence/helper_dom_harness.cjs
node evidence/helper_clock_harness.cjs
```

The counter is optional manual bookkeeping. These checks establish JavaScript handler and serialization behavior within the supplied DOM stub, not browser layout, native file dialogs/downloads, physical usability, user timing, game legality or campaign strength. No browser workaround was attempted.
