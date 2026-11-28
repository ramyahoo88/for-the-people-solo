# CSA007 bounded pre-execution review

Frozen 25 November 2026. **58 bounded checks passed, 0 failed.** No material pre-execution correction was needed. This review paid no card, executed no live action and inspected no opposing hand, private state, future plan or RNG. Prior USA007 evidence remains frozen.

The sole actor/position input was the current own-public CSA view, canonical hash `6bfae3cc3418dabd2ce3e8eed08428a86c7b5f53f19360b77bd99824d2f82d63`. Frozen CSA007 choice SHA256: `f9e137b68e5b2841523b0a7139ea7a15dffcf74d514bf6705b52e8f32b77ee62`. Copies and complete source bindings accompany `evidence/pass18/CSA007_preplan_review.json`.

## Force, payment and route

Smith's actual Strategy2 is payable by held Galveston115 as two OC; held49/27 are three OC. This is an ordinary OC play and gains no Galveston event effect. SmithP6 may take BeauregardP5 as the sole companion. The two political8 generals may not accompany Smith from the origin. Taking the full six infantry leaves Manassas with one infantry plus J. Johnston and Bragg, satisfying the literal two-generals/one-SP organizational floor. Smith wins the descending-name tie among the actual available Strategy2/offense1 source commanders. Beauregard adds no Corps battle DRM.

The seven named edges were checked against all three source-map partitions. Five rail steps lead through Culpepper–Gordonsville–Charlottesville–Lynchburg–Wytheville; two road steps then reach Lewisburg–Charleston WV. All are available ordinary land edges, with no river crossing or blue bar. Seven spaces fit the eight-space Corps allowance. The road segments prevent an exclusive-rail bonus; the plan contains no pickup, drop, conversion or additional target.

No actual eligible USA general-led force is adjacent to any selected entry. Pope at Winchester is not adjacent to Culpepper or the southern route. Grafton's five infantry and Burnside/Buell can legally intercept the rejected short route at Franklin, which the chosen route avoids. This is an ordinary-interception finding, not proof against an unseen card.

The shared military source contains activation, before-expenditure, entry and battle-start response hooks. Execution must use its real activation window, each of the seven expenditures/entries and the target battle window, resolving legal held effects at their actual timing. This review did not run the response policy or silently assume an eligible card was absent.

## Supply and conditional battle

Attacker supply uses the actual friendly approach Lewisburg–Wytheville–Lynchburg–Charlottesville–Gordonsville–Hanover–Richmond. Richmond remains linked to the separate intact Fayetteville NC resource network. The projected Charleston occupation has the same positive LOC, with only its own occupied enemy-PC space excepted under8.1. Defender supply excludes Lewisburg and instead reaches Pittsburgh's north-exit rail through Parkersburg–Grafton–Wheeling. Thus the unchanged battle has no out-of-supply DRM.

The literal medium CRT columns from primary rule7.10 were cross-checked per die pair against the older separately transcribed `src/combat.py`, without using the new battle resolver. The five forecasts contain180 conditional pair evaluations, not180 played battles.

| Conditional encounter | SPs | Final attacker/defender DRMs | Formal surviving wins | Surviving occupations |
| --- | ---: | ---: | ---: | ---: |
| Selected Smith–Charleston WV | 6/1 | 5/0 | 36/36 | 36/36 |
| Ordinary Grafton battle | 6/5 | 1/1 | 11/36 | 11/36 |
| Successful Grafton interception | 6/5 | 1/3 | 7/36 | 7/36 |
| Northern Pittsburgh comparison, out of supply | 5/2 | 1/2 | 9/36 | 12/36 |
| Same Pittsburgh inputs without OOS bonus | 5/2 | 1/0 | 12/36 | 12/36 |

The selected seven-SP total is medium; six-to-one remains below the ten-to-one overrun threshold. Smith's offense1 plus ratio4 gives5 against the supplied leaderless unfortified defender's0. All36 unchanged ordinary pairs eliminate one USA infantry and leave five CSA infantry. Rule7.72 exempts **both attacking generals** from casualty rolls at unchanged6:1. No defending general or ordinary discretionary prebattle-retreat organization is present. Actual responses or changed inputs still require recalculation.

## Timing and limits

The Corps places no PC on entry. The four current Union WV markers remain factual pre-action inputs; no early state change or SW is awarded. A later actual political play or phase must legally convert the occupied space, and intervening enemy action can prevent that result. The prior Manassas delivery is achieved and should be cleared before starting this new objective; the new objective is not achieved in advance.

The reviewer authored response/Campaign source, so this is **not an independent algorithm acceptance of that source**. The reviewer did not author the military, new battle or legacy combat module. This is a bounded source/pre-plan audit, not an exhaustive all-map optimality proof, complete-operation probability, new game sample, win-rate result or physical playtest. A first new audit-script invocation had an unmatched parenthesis; it was corrected before any checks ran and is recorded as a harness error, not an engine failure.

Reproducer: `python evidence/pass18/CSA007_preplan_check.py`. Full assertions, all180 conditional rows, public/choice snapshots and hash seal use the new `CSA007_preplan*` files only.
