# A House Divided v0.1.2 — full open-item follow-up

28 November 2026. Baseline: `35c3dd4272825e9210851ab14dd9e9c7daf8dcc9` (v0.1.1). Scope: every item in the supplied “open audit items after v0.1.1” text, including N1/N2 and the remaining portions of F4/F14/F15/F16. The supplied text is the finding specification; no claim is made to have obtained the linked Claude artifact or its original ZIP.

**Verdict: keep this a playtest build.** The remaining software and wording findings are addressed. The defense lookup removes the routine 36-pair count when its survival conditions hold. Physical workload, physical 1861 games against each faction, a complete Campaign, and human difficulty remain unmeasured. Seven rules/edition questions have explicit operating choices; they have not become official rulings.

## Finding disposition

| Item | Change and player impact | Source / verification |
|---|---|---|
| N1 | Both SW example references now say Step 2; arithmetic and within-step ordering are retained. | `docs/DESIGN_SPECIFICATION.md`; rendered Bot Rules p.7; verifier player contracts. |
| N2 | All six defense tables, 180 cells, are in Battle Aid p.4 and the Markdown source. They give the maximum enemy DRM for limits 9/12/18. Use defender floors 2/4/6 for small/medium/large; below a floor **or after a failed lookup, tally**. A failed conservative lookup is not proof of a bad defense. | `docs/BATTLE_AID.md`, `scripts/build_battle_aid.py`, `docs/REACTIONS.md`; independent proof and external fixture described below. |
| F4 remainder | Timing lines use the PDF's player phrases; lookups also show routine number and explicit name. | Shared `scripts/player_text.py`; `scripts/build_helper.py`; all 130 actual browser lookups. |
| F5 | Card faces and helper use the same data reminder, including the live objective. | `scripts/make_decks.py`, `scripts/player_text.py`, `scripts/build_printables.py`; all 48 printed reminder contracts. |
| F6 | Routines 8, 13 and 20 use Dispatch name order. | `data/event_policy.json`; rendered Event Guide routines. |
| F7 | #114 states NJ, DE and PA, plus the current capital in the V3 list or Washington, DC where printed. The obsolete resolution warning is removed. | `data/event_policy.json`; Event Guide p.10; Q8 edition gate. |
| F8 | Confederate #82 explicitly obeys the final required slot. Routine 37 states the Union medium/large victory while EP is held; routine 38 states Confederate SW 110+ and the FI/EP final-slot sequence. | `data/event_policy.json`; Event Guide pp.7/14; existing Special-event contracts remain in the full suite. |
| F9 | Start sheet and Quick Reference name Campaign/1861, the reference gives the ≤2 bot / ≤1 opponent trigger, and both add the 3.31 initiative check. | `scripts/build_packet.py`, `docs/QUICK_REFERENCE.md`; rendered cover and one-page reference. |
| F10 | Indiana is Center alongside Ohio in the printed policy and research planner. | `docs/DESIGN_SPECIFICATION.md`, `src/simulation/planner.py`; full unit suite. |
| F11 | New decks mix the seed before xorshift. Seeds 0/1 differ; all 24 first cards appear among seeds 0–255. Stored old piles and RNG are not remixed. | `src/helper.template.html`; independent Python/BigInt shuffle references, old-save next card and next reshuffle tested in Chromium. |
| F13 | The same live objective cannot be restarted while any play remains; a refused restart does not add Undo history. | Helper clock harness (38 checks) and actual browser reproduction from one remaining play. |
| F14 remainder | The helper itself visibly states that HTML-only saving does not include the PDFs and asks for all eight alongside it. | Helper download panel; browser assertion. The offline links intentionally remain local. |
| F15 corrected | Current verification, its child probes and the old integration test's receipt export write outside tracked evidence. It rejects an output directory containing tracked files and detects hash **and modification-time** changes, including identical-byte rewrites. Material hashes can be compared with the committed release receipt. | `scripts/verify.py`, child harnesses/probes, `tests/simulation/test_turn_integration.py`; four unit regressions; full-run preservation receipt. The historical snapshot verifier is explicitly identified as historical. |
| F16 remainder | Fixed `rule 4.51` / `obey 4.51-4.52` spacing and replaced `.title()` with explicit names preserving PC/SW/EP/FI. | `data/event_policy.json`, `scripts/player_text.py`; all 42 PDF routine headings checked. |
| F17 | Three campaign slots isolate games. Storage events warn stale tabs; a pre-write comparison also blocks overwrites when the event is missed. “Load updated deck” explicitly adopts the newer state. | `src/helper.template.html`; actual two-tab three-reveal reproduction, blocked stale click, reload and resumed play, plus missed-event check. |

M1/M2 and F1/F2/F3/F12 fixes from v0.1.1 are retained and rechecked. **M3 remains empirically open:** the cap and new lookup reduce calculation, but no minutes-per-round measurement or physical playtest is claimed.

## Rules questions

The [printed working assumptions](../../../docs/WORKING_ASSUMPTIONS.md) appear in Bot Rules pp.21–22. Q1 uses the effective, cancelled asterisk; Q2 keeps the standing land fort in mutual elimination. These are provisional interpretations, with the research sensitivity alternative retained. Q4 limits the bot's #78 choice to its own eligible generals as policy, without declaring enemy targets illegal. Q5 shuffles all 24 Dispatches including the face-up card and announces both the shuffle and an immediate repeat. Q6 preserves the separate ≥2:1 and >2:1 continuation tests literally. Q7 records simultaneous 1861 qualification as a labelled provisional paper draw; the research scorer still flags it as ambiguous. Q8 uses actual physical wording for #47/#102/#114. No full 2024 physical-face comparison is claimed.

Q3 remains closed: ordinary fortune arithmetic applies to Fall War Weariness, and 12.4 ordering stays within the applicable segment/step. Step 2 state-control effects cannot be moved into Step 3 or vice versa.

## Other usability changes

The Battle Aid adds a DRM checklist, an attacker-floor-only conservative attack pass, and 12 CRT-result cells beside the 36-pair tally. The Event Guide has named routines, running card-range headers and an explicit random Union discard for Confederate #3. The Quick Reference adds border-state thresholds, 1861 ending conditions, ordinary naval OC cost and fort costs. The 2.48 × 3.33-inch Dispatch faces have raised footers and a matching three-page common-back file; test duplex alignment. The rules and assembled packet have heading bookmarks.

The helper debounces real Reveal clicks for about 700 ms; confirms New deck/faction changes during play; preserves a typed note when other controls are used; has mobile status, lookup `novalidate` and an upload input outside keyboard tab order. Actual double-click and reset-cancellation checks accompany the save/Undo/reload tests. These improvements do not automate board decisions or hide the paper hand.

The [physical log](../../../docs/PHYSICAL_PLAYTEST_LOG.md) is a blank protocol, not completed evidence. It requests each judgement call, candidate/forecast/tally counts and decision minutes per round against both bots. These trials and a full Campaign remain next work.

## Independent defense evidence

[`research/defense_table.py`](../../../research/defense_table.py) is a self-contained Python 3 implementation with its own CRT arrays and no repository-module imports. It reproduces the 180 supplied thresholds in [`tests/fixtures/defense_tables_audit.json`](../../../tests/fixtures/defense_tables_audit.json). The fixture is transcribed from the user's audit table, not generated by the current engine.

The brute-force proof checks all 98,000 positions with attacker SP 1–24, defender SP at or above its class floor, both DRMs 0–9 and both ordinary/resource-capital status values, examining all 36 pairs each. It confirms defender survival and the capture-count bound. It also checks 95,200 attacker-floor positions for the conservative attack-pass statement. A separate engine regression retains the below-floor counterexample: protected-space 2 vs 1 at DRMs 3/0 has 6 formal wins but 36 surviving captures. This is why the guards are printed, and why failed/below-floor lookups return to the tally.

## Release evidence

The adjacent [verification receipt](verification.json) pins current source and player-artifact hashes. Logs and component receipts are copied here intentionally after the normal verifier completes; future runs write to temporary output and compare with this reference.

- 730 full-project unit tests; 151/151 DOM bookkeeping and 38/38 objective-clock checks.
- 66/66 actual Chromium checks, including all 130 lookups, seed continuity, live objective, rapid double-clicks, repeated reshuffle, storage races, slots, Save/Load/Undo/reload/recovery and 375-pixel layout.
- Independent defense proof: 98,000 positions and all 180 supplied cells. Existing independent CRT evaluation: 600 outcomes; all 180 printed attack thresholds and 180 printed defense thresholds agree.
- Eight PDFs reproduce byte for byte in two separate builds; the HTML matches a separate source rebuild. All 50 copied pages of the 51-page packet match their components in text, geometry and rendered pixels; bookmarks match too.
- Rendered inspection covers all 22 rules pages, 14 guide pages, six faction sheets, new/common backs, the four aid pages, one-page reference and start sheet. Final affected pages and desktop/mobile helper views are recorded in [LAYOUT_REVIEW.json](LAYOUT_REVIEW.json). This does not claim a new independent audit of all underlying base-game rules.
- The seed-28761 political trace remains one operator-ranked play. New complete games: **0**. New full Campaigns: **0**. Physical playtests: **0**.

Official source baseline: [GMT 2024 rules](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf) and [GMT V3 card list](https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf), together with the explicit edition limitations above. The earlier v0.1.1 report and receipts remain unchanged, including its now-corrected Step 1 statement.
