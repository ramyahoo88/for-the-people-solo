# Reproduce the current playtest

Use the pinned Python packages in `requirements.txt`, Node and DejaVu Sans fonts at `/usr/share/fonts/truetype/dejavu`. `evidence/runtime.json` retains the original printable runtime fingerprints. The Codex primary runtime already provides the required Python packages and Node.

From the repository root:

```sh
python3 scripts/make_decks.py
python3 scripts/build_helper.py
python3 scripts/build_printables.py
python3 -m src.simulation.events
python3 scripts/verify.py
python3 scripts/package.py
```

The verifier needs a real Chromium browser. Install Playwright's browser with `python3 -m playwright install chromium`, or set `FTP_BROWSER_EXECUTABLE` to an installed Chrome, Chromium or Chrome Headless Shell executable. `CODEX_PRIMARY_RUNTIME_PYTHON` and `CODEX_PRIMARY_RUNTIME_NODE` identify the bundled runtimes when needed. The November 28 check used Chrome Headless Shell 136.0.7103.25 through Playwright; this browser is not part of the project package.

`verify.py` runs the complete unit suite, independent policy/combat/retention and SW examples, JavaScript bookkeeping and objective-clock checks, and real-browser file/Undo/reload/recovery tests. It then builds seven PDFs twice to separate temporary paths and compares them to the shipped bytes; rebuilds the HTML separately; checks card/routine inventories and PDF text bounds; compares all copied packet pages' text, geometry and rendered pixels; and executes one supplied-policy political play with seed 28761. Results go to `evidence/audit_followup_20261128/`. Rendered-page review is recorded separately in `LAYOUT_REVIEW.json` and is not implied by a text-bounds check.

These are component and artifact checks. They add no complete game, full Campaign, physical playtest or strength measurement. Retained original game/research records are historical; the revised paper choices are not claimed to reproduce or validate those earlier decisions.

`scripts/verify_snapshot_0_1_0.py` retains the original snapshot verification pipeline for historical inspection. Its frozen source/layout receipts belong to version 0.1.0, commit `c2a90a5`; it is not the current release verifier. The original pipeline remains runnable at that commit under its original name, `scripts/verify.py`.

For source module extraction, use `research/module_extract.py` with the original user-supplied VASSAL file. Its CLI accepts an output root for an independent rebuild. Complete official rulebooks, card artwork and source transcripts remain excluded from the package.

Keep the complete `output/` directory together for the offline helper's seven PDF links. No public site has been deployed by this follow-up.
