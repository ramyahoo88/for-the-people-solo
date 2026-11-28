# Reproduce the current playtest

Use Python 3, the pinned packages in `requirements.txt`, Node and DejaVu Sans fonts at `/usr/share/fonts/truetype/dejavu`. `evidence/runtime.json` retains original runtime fingerprints. The November 28 release check used Chrome Headless Shell 136.0.7103.25 through Playwright; the browser is not included in the project package.

From the repository root, rebuild player files explicitly:

```sh
python3 scripts/make_decks.py
python3 scripts/build_helper.py
python3 scripts/build_printables.py
python3 -m src.simulation.events
```

These build commands intentionally replace generated files. To verify an existing checkout without rewriting its tracked evidence or player files:

```sh
python3 scripts/verify.py
```

Install a browser with `python3 -m playwright install chromium`, or set `FTP_BROWSER_EXECUTABLE` to an installed Chrome, Chromium or Chrome Headless Shell executable. `CODEX_PRIMARY_RUNTIME_PYTHON` and `CODEX_PRIMARY_RUNTIME_NODE` identify bundled runtimes when needed.

Fresh receipts, logs and screenshots go to `tmp/verification/`. Use `--output /absolute/untracked/directory` to choose another destination; a directory containing tracked files is rejected. Child probes receive the same destination through `FTP_VERIFY_OUTPUT`. The verifier compares both hashes and modification times before and after its checks, detecting even identical-byte rewrites. It automatically compares source and player-file hashes with `evidence/releases/v0.1.2/verification.json`; `--reference PATH` selects another receipt.

The verifier runs the full unit suite, independent policy/combat/retention and SW checks, both JavaScript harnesses and real-browser helper tests. It checks the self-contained defense generator against the supplied 180-cell audit fixture, then brute-forces all 98,000 defender-floor positions. The battle-aid checker verifies 600 independent CRT outcomes, 180 printed attack thresholds and 180 printed defense thresholds. Eight PDFs are rebuilt twice in separate temporary directories and compared byte for byte with the shipped files. The HTML is rebuilt separately. All 50 copied packet pages are compared for text, geometry and rendered pixels; packet and nested rulebook bookmarks must also match. A seed-28761 trace executes one operator-ranked political play.

Rendered-page inspection is recorded separately in `evidence/releases/v0.1.2/LAYOUT_REVIEW.json`; text-bounds checks alone do not constitute visual review. These checks add no physical playtest, complete game, full Campaign or difficulty measurement. Historical gameplay records do not validate revised paper choices.

For a quick independent defense-only check, with no repository-module imports or external dependencies:

```sh
python3 research/defense_table.py
python3 research/defense_table.py --json --reference tests/fixtures/defense_tables_audit.json
```

To build the deterministic development archive:

```sh
python3 scripts/package.py
```

It writes `For_the_People_A_House_Divided_Development.zip` next to the repository, with a generated `PACKAGE_MANIFEST.json` inside. Temporary output, browser executables and commercial source assets are excluded. The archive's manifest lists SHA-256 hashes of its included files; it does not hash itself.

`scripts/verify_snapshot_0_1_0.py` is the historical verifier for commit `c2a90a5`. It is not the current read-only verifier. Earlier versioned evidence remains unchanged, including statements corrected by later audits.

For source-module extraction use `research/module_extract.py` with the original user-supplied VASSAL file and an independent output root. Complete official rulebooks, card artwork and source transcripts remain excluded. Keep the complete `output/` directory together for all eight PDF links. This patch does not deploy a public site.
