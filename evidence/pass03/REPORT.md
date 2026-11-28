# Pass 03: bounded counterplay and generated opening turns

Completed 25 November 2026. This is development evidence, not a campaign-strength assessment.

## Adopted changes

**Critical response payment.** Before an ordinary action, preserve an actual held response that can stop a material public threat when another actual card pays for exactly the same action. The force, target and effect must match; this cannot choose a weaker action, create a pass, block a compulsory play or supersede immediate wins and urgent defenses. Eligibility and the same-effect grouping are externally checked. An Empty Haversacks/Cabinet Intrigue fixture retains the useful response in 24/24 Dispatch cases instead of 0/24; all 144 paired cases meet their contracts. The independent review caught and corrected both the special faction window for #28 and an effective-urgency mismatch. Original failing evidence remains available.

**Failure-only formation inspection.** Keep the original largest/cheapest shortlist whenever either plan qualifies. If both fail the battle gate, inspect at most one extra eligible force with the strongest actual offensive package. This fixes a constructed Nashville position: the initial two capture in 6/36 conditional outcomes each, while the omitted Army captures in 36/36. An unconditional highest-DRM replacement was rejected: a separate position has a useful cheap force at 24/36 and a one-SP high-DRM force at 0/36. The first countercase omitted the defender's mandatory 3:1 DRM; that invalid receipt is explicitly retained and superseded by the corrected result. Six matched cases cover both positions at three battle gates. The procedure grants no additional action or movement and makes no exhaustive-search claim.

**Two policy-generated opening turns.** Both factions actually choose among 2–17 useful legal candidates per play, using normal four-card Spring 1861 hands. Seeds 32001 and 32002 each have eight actual Strategy plays and 38 passing checks. One includes an unopposed Division move; the other uses Kentucky Anarchy denial. Both end at Union18/Confederate12 SP, SW104(+)/100(+), Union West Virginia and unconverted Kentucky. An independent bounded ledger/provider review found no confirmed rules violation.

The pilot candidate provider is deliberately restricted: selected eastern political placements, specified own-hand events and one source-grounded Division route. It does not enumerate general moves, attacks, naval play, reactions or Missouri placements. Supply preservation is established only within that provider. These are restricted full turns, not full campaigns or proof of strategic strength. Both hands appear in reproduction logs, but the candidate interface receives only its own hand and public board/counts. Opponent-hand permutation checks pass.

The pilot seeds were inspected during development. The frozen source was later amended with independently requested response guards; rerunning the two retained records produced byte-identical turn JSON. Source/plan amendments and earlier outputs are retained. These are development checks, not fresh confirmation seeds. Python research seeds and JavaScript helper seeds are not interchangeable; replay exact Dispatch IDs or use the Python script.

## Validation and artifacts

- 98 unit tests; original independent policy8, retention4 and phase-arithmetic6 assertions pass.
- 95 accounting checks for the previously reconstructed official two-turn example remain passing; that replay is distinct from the new generated pilots.
- Reaction144 paired cases, shortlist6 paired cases and independent pilot review pass within their stated scopes.
- All six shipped PDFs match two fresh builds byte for byte. Text bounds and card inventories pass. The changed rulebook pages4 and9 and the one-page quick reference were visually reviewed; no clipping or overlap was observed. Other retained rendered-page reviews remain applicable to unchanged content.
- The shipped helper is unchanged; its retained actual-JavaScript151-check result remains valid by source hash. No real-browser claim is made.
- No complete campaigns, human tabletop playtests, empirical timing study or balance calibration have been performed.

Current policy SHA256: `3a6c08aae91f1cc1e38b248e498fd2e44dfb5e110d8589d779f16c6309fbd566`.
Current formation shortlist SHA256: `bee613621dceab8acf0c668a715c58e3d6750e7ff66595d7705ec7f1a1a9a3e9`.
Detailed receipt: `final_verify_output.txt`. Independent findings and source-grounded positions are in `research/pass03_*` and the retained JSON/script evidence beside this report.

## Next work

Broaden purposeful tactical/event decision coverage and independently inspect practical paper workload. Prioritize concrete counterplay, naval/phase/legal-window blind spots and all130 event guidance over rerunning identical component grids. Retain the distinction between an operator-driven paper policy and a full legal-action engine.
