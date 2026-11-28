# Dispatch helper validation - development 0.1.0

The offline companion draws the original 24-card faction Dispatch deck, remembers its current card and objective note, provides Undo/save/load, and looks up original bot policy for the 130 real Strategy card numbers. It does not deal or conceal Strategy hands, inspect the board, decide legal moves, resolve events, or evaluate battles. It requires the physical game and the actual Strategy cards.

## Verified

- The shipped HTML rebuilds byte for byte from `src/helper.template.html`, `data/dispatch_decks.json` and `data/event_policy.json`.
- Three focused Python checks pass: independent-build byte parity, shipped/source parity, and all 130 event/selector identities.
- `helper_dom_harness.cjs` executes the actual shipped JavaScript handlers in Node with a minimal DOM. All 151 checks pass, including an independently implemented BigInt shuffle reference, 24-card conservation, empty-pile reload, reshuffle, full RNG Undo, file-payload import, Import Undo, bounded repeated imports, malformed-save rejection, all 130 lookup rows, objective persistence and invalid-seed handling.
- Exported saves contain one flat deck state. Autosave retains at most 40 prior states; 50 repeated imports produced 13,562 characters in the recorded fixture, without nested history.

The exact recorded HTML fingerprint and detailed check results are in `helper_dom_results.json`. Rebuild or rerun after source data changes rather than treating an old receipt as current.

## Not verified in a real browser

A runnable real-browser script is retained as `helper_browser_smoke.py`, but it did not complete here. Playwright's bundled executable was absent. The system Chromium launcher points through a broken link to the missing `/opt/codex/browsers/chromium`. One browser-install operation failed because its download server returned HTTP 403; no further installs were attempted. Root also attempted the cloud-browser file URL, which was blocked by its HTTP/HTTPS-only URL policy; no protocol workaround was attempted.

Consequently native file picker/download behavior, localStorage behavior in actual browser file contexts, keyboard/focus interaction, mobile layout, screen-reader output and rendered visual quality remain unverified. The Node harness cannot establish those properties. No screenshots are included in the development package.

## Reproduction

```sh
python3 scripts/build_helper.py
python3 -m unittest discover -s tests -p test_helper_metadata.py -v
node evidence/helper_dom_harness.cjs
```

On a machine with Playwright Chromium installed:

```sh
python3 evidence/helper_browser_smoke.py
```

The browser script saves temporary desktop/mobile screenshots under `tmp/` for inspection; those are not distributable project artifacts. Relative download links expect the six generated PDFs beside the HTML file. This validation does not establish complete bot rules fidelity, campaign performance or tabletop usability.
