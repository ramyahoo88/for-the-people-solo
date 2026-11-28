# Pass 11 — amphibious losses, coastal follow-through and practical procedure

The printed common battle screen now clearly separates empty-fort land entry from an Amphibious Assault. This fixes one confirmed player-impact ambiguity. A new constructed two-play Union coastal operation checks actual Dispatch/card selection, landing losses, later paid PC conversion and resulting SW. The current full component/artifact verification passes. Full campaigns and physical playtests remain zero.

## Confirmed correction

FORCE F.3 and Bot Rules page11 previously grouped an “overrun/ungarrisoned-fort result” under a no-fictional-battle instruction. Because the common screen also governs NAVAL/CAMPAIGN, it could incorrectly suppress the real CRT and casualty of an assault on an empty coastal fort. The independent usability reader confirmed the problem against rendered2024 section6.81 and the actual pp7–8 Pulaski example. Two attacking infantry should become one survivor, rather than retaining two; a one-SP assault does not gain a free occupation.

The smallest correction qualifies the shortcut as land entry and explicitly preserves real amphibious CRT/casualties even when victory is automatic. Existing combat code and Battle Aid already handle that distinction correctly. No card, resource, combat table, activation permission or difficulty bonus changed. Six independent fresh-PDF postfix checks retain the land-overrun and one-SP amphibious-failure controls.

## Distinct actual-choice fixture

`research/pass11_naval.md`, `scripts/pass11_naval_trace.py` and its JSON retain a constructed Summer1863 operation, not a whole turn. Real hand12/15/17 and public opponent count0 are declared; earlier board/card history is outside scope. Python Dispatch seed6 consumes setup response19 and prior normals03/16/09 before the actual traced normal rounds02/01. The seed was selected for the fixed Dispatch fixture, not performance, and is not a helper-JavaScript seed.

With no prior objective, USA-02 selects NAVAL, Fisher's East theatre over Pulaski's Center, and actual3OC payment12 over17. The no-general two-SP naval Division leaves Monroe's PC/fort intact, assaults empty Fisher at final DRMs4/2, takes its real one-SP loss and stops. Fisher retains CSA PC, SW is unchanged, Wilmington remains closed to Union entry and eligible for Confederate blockade running. A separate normal play uses actual15 as1OC to flip Fisher. The real fort transaction and fortune directions give Union98−→101+ and CSA100+→96−. Wilmington itself remains CSA PC; its associated-fort blockade-runner condition now fails and its naval approach opens. No reinforcement or whole-zone failure penalty is applied early. Card17 remains, making the partial-turn boundary explicit.

There are28 named trace checks and36 independently transcribed conditional Small-CRT comparisons, plus the one-SP negative control. These are not games. Independent review adds9 meaningful tests, visually checks supplied cards/map and official CRT/source pages, and reproduces the completed trace exactly. It caught and corrected the no-general force's earlier Corps label to Division and the initially incomplete Dispatch chronology before accepting the final hashes. LOC for later conversion uses the explicit published pp7–8 occupied-coastal-fort conversion witness and sections6/8/11; coastal OOS immunity is not substituted for a LOC.

For a clean package without the commercial originals, the review script's explicit `--components-only` mode executes8 tests and writes a separate receipt. Strict default mode still requires original ZIP/PDF and has the retained9-test original-source audit. This distinction prevents a clean rebuild from claiming a new visual source audit. Missing strict sources reject before mutating that receipt.

## Practical and visual review

Five documentary operator walkthroughs cover setup, normal selection/payment, objective expiry, Campaign interruption, response/replacement and fallback seams. Seven conceptual information-boundary positions examine unseen payment/interrupts, random hand removal, blind arrivals, objective restart and human-owned choices. No further confirmed hidden-hand dependency, free resource or current player-flow defect was found. These are documentary/thought reviews, not seven executable games or an empirical ease-of-use study. An unrendered internal event-data tie shorthand is noted as an optional metadata clarification; no player-flow fix is claimed for it.

The extra F.3 sentence reflows exactly book pages11–16; the other13 pages remain pixel-identical to the previous book. All six changed pages and packet cover were independently visually read. Nineteen self-contained version-pinned checks cover exact seven-PDF hashes, geometry, changed packet-page parity and navigation. Historical pass10 visual evidence remains at its original hashes and is retained rather than relabeled current.

## Verification and limits

The full current verifier passes106 unit cases, previous scoped traces/probes, fresh8-test independent naval components, six wording-postfix checks and19 current layout checks. The unchanged helper retains151 earlier actual-JavaScript checks at its current hash;37 clock and10 independent transition checks run freshly. Seven PDFs rebuild twice byte-identically, fresh HTML matches, and all43 copied packet pages match text/geometry/72dpi pixels. The packet remains44 pages, rules19 and event guide14. A new isolated packaged-source rebuild is recorded in `clean_rebuild.json`; it uses the same implementation/runtime without commercial originals, not a second rules engine.

No full campaign, calibrated faction strength, physical playtest, measured decision time or real-browser result is claimed. No full map/action generator or all130-event execution model was added. Land-fort mutual elimination, coastal forage and card78 primary-ruling limits remain explicit. No public publication occurred; the same development package identity is retained. Remaining work is final deadline assessment or a genuinely new concrete counterexample, not repeated identical grids or broad new scope.
