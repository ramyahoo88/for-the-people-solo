# Paper battle aid validation

The new three-page aid reduces repeated ordinary attack arithmetic to six minimum-final-attacker-DRM tables where a sufficient survival screen applies. It also gives a verified low-SP land shortcut, a reusable36-pair tally for other cases, and a compact outcome-resolution reminder. The raw winner/capture distinction is prominent; no unconditional operation success probability is claimed.

## Executed checks

- 600 underlying raw table entries exactly match the independently written probe in `research/design_combat_probe.py`.
- All180minimum-DRM cells meet their27/24/18threshold; every smaller DRM fails it, or the threshold is unreachable.
- All180numeric/dash cells extracted from the actual shipped PDF match source values in table order.
- 56,400conditional forecasts across all1-15SP force pairs meeting the sufficient floors, all finalDRMs0-9, protected/ordinary spaces and fort/no-fort profiles confirm both forces retainSP and formal-win counts equal capture counts. This is algebraic/component enumeration, not game play.
- 160conditional low-SP fixtures confirm2vs1unfortifiedland capture36/36 for attackerDRM3-12, defenderDRM0-3, both protection profiles and both defending-general states.
- These two sweeps cover2,036,160ordinary die pairs. They are not independent games, campaign samples or empirical difficulty data.
- Two fresh builds match each other and the shipped PDF byte for byte. All text is within page bounds; PDF has3pages.
- Final rendered pages were inspected, including full-size table headings, worksheet and outcome checklist. Header wrapping/clipping in the first layout was corrected before final output.

The first harness run stopped on a literal text assertion because PDF extraction inserted a newline inside "no fixed12/36minimum"; this was a whitespace-sensitive verification defect, not a mathematical failure. The corrected normalized-text assertion and the complete final run pass. The final receipt and source/output fingerprints are in `battle_aid_verification.json`.

## Reproduce

```
python3 scripts/build_battle_aid.py --output output
python3 evidence/battle_aid_verify.py
```

Use the project's pinned Python/ReportLab/PyMuPDF runtime. The build function `build(output_dir=None)` accepts an output directory or explicitPDF path and returns a receipt. It is standalone and can safely be imported by the main printable builder.

## Limits

The aid requires an independently legal attack, actual finalDRMs and the actual rules for omitted responses, naval paths, Running the Guns, retreats/surrender, leader/elite/command effects, supply and continuation. Its guaranteed-survivor floors are sufficient, not necessary. For lowerSP it deliberately does not reject a battle solely because raw wins miss a threshold. Land-fort mutual-elimination handling remains the documented inference rather than a found designer ruling. There has been no empirical tabletop usability trial. No main rules, decks, helper or combat implementation were changed by this work.
