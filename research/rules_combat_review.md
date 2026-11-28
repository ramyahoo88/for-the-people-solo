# Independent review of the conditional combat evaluator

Reviewed 2026-11-24. Scope: `src/combat.py`, not the whole game or bot. No main implementation or tests were edited in this review.

Reviewed source SHA256: `e1b5bc23ea6b3191c0a18b8b1bbdfc5e0285eb361675a21948ab24c8b4b24f78`.

## Verdict

**No confirmed combat-formula defect found within the evaluator's declared conditional scope.** All24 existing combat tests pass, and six additional independent source-number/manual probes pass. There is one minor mislabelled source-example fixture and one unresolved event/rating-floor boundary to document. A passing conditional CRT evaluator is not evidence of full legal combat, correct routes, reactions, leader casualties, retreat/surrender, SW, or complete-game strength.

Primary rule source: GMT's 2024 rules, https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf . Printed pages31-35 and45 were checked; page34's rendered CRT was used independently of implementation constants.

## Questions checked

| Question | Result |
|---|---|
| CRT row/column reversal | Correct: attacker roll indexes defender losses; defender roll indexes attacker losses. |
| CRT entries and battle-size thresholds | Correct for all three printed columns: total SP5/6/19/20 gives small/medium/medium/large. |
| Upper saturation | Correct for nonnegative final DRMs: results≥10 use row10. |
| Asterisk | Correctly identifies defender-loss column row7+ and suppresses its tie benefit in resource/capital spaces. |
| Twice-inflictor-strength casualty cap | Correctly caps actual losses while retaining raw CRT results for winner determination. |
| Mutual elimination | Revives the appropriate force(s) only when both numeric forces die and no surviving-fort exclusion applies. |
| Standing fort | Explicit amphibious exclusion is correct. Land exclusion is transparently documented as an inference, with alternate profile retained. |
| Formal winner versus occupation | Correctly separated; raw attacker victory can fail to capture when attacker dies. |
| Empty victorious defender | Land branches follow7.33; amphibious defender-win branch correctly prevents occupation via6.42. |
| Continuation | Normal attacker win uses≥2:1 prebattle; the7.33C losing-attacker/empty-defender branch uses strictly>2:1; divisions/cavalry/naval cannot continue. |
| General-casualty indicator | Only a possible window is reported, matching the stated omission of the full eligibility/identity procedure. It should not be presented as actual casualty odds. |
| Probability enumeration |36 equally likely dice pairs are enumerated exactly. |

## Nonnegative final DRM question

**Do not add negative-final-DRM support solely because an amphibious difference is unfavorable.** Section6.41 does not assign a negative modifier to the weaker side. It subtracts the smaller amphibious total from the larger, gives the positive result to the advantaged side and caps that category at+3. All other applicable modifiers are then added. Thus Union amphibious1 versus Confederate defenses6 means a Confederate+3 amphibious category and Union+0, not Union−3.

Likewise the ordinary Army-vs-Army cavalry-intelligence penalty in7.52 reduces the commanding general's rating by2 **with a zero floor** before subordinate comparison/contribution; it is not an unrestricted−2 to the final sum. Interception, fort, eligible leaders, elite, supply and force-ratio contributions do not by themselves require negative final modifiers.

**Unresolved exception boundary: card105 Detached Cavalry.** The current publisher-linked2006 card manifest says the commanding general's battle rating is reduced by2 without expressly printing the zero floor in that sentence. The older publisher manifest instead referred directly to7.52. The current card also changes more than ordinary cavalry intelligence, including use against an Army in non-Army combat. I found no verified primary ruling on whether the zero floor carries over to that particular card. A literal unbounded reduction of an offensive0 general with no other bonuses could create a negative final DRM; however, the normal CRT has no stated below1 row, and treating that as legal without a ruling would invent another rule.

Therefore this is **not a reproduced confirmed engine defect**. Retain a rules-question entry or event-specific supported-profile boundary; do not silently add Python negative indexing or extrapolate the CRT. The event researcher was asked independently to look for an authoritative floor ruling.

## Minor finding: exact published example is mislabelled in a test

- Source: `tests/test_combat.py`, test `test_p34_example_two_resource_cancels_star` (approximately lines18-24 at review).
- Expected published numbers: Sherman2SP attacks1SPfort at Little Rock, finalDRMs3 for attacker and2 for defender, naturaldice4 and3; modifiedresults7 and5.
- Observed fixture: finalDRMs4 and0, naturaldice3 and3; modifiedresults7 and3. This gives the same1*/1 small-battle CRT result, so the assertion passes, but it is not the exact printed numerical example.
- Impact: does not change current engine outcomes; weakens the provenance of a purported independent published-example test.
- Smallest fix: change the fixture to `Battle(2,1,3,2,resource_or_capital=True,defender_fort=True,attacker_force="corps")`, dice4/3, and update its comment. Retain the same expected defender victory, fort occupation and1/0 surviving infantry.
- Reproduction: the independent probe described below uses the exact source numbers and passes, so this finding is a test/example labelling correction rather than evidence of an incorrect algorithm.

## Independent probes performed

Run from project root:

`python3 research/rules_combat_probe.py`

Results saved to `research/rules_combat_independent_results.json` with the reviewed source hash. The six checks are:

1. Printed page34 first example:3 attacking versus6 defending SP, finalDRMs2/3, naturaldice6/4 → attacker wins, survivors1/4.
2. Printed page34 Little Rock example with exact3/2DRMs and4/3dice → defender wins, attackingSP1, defendingSP0, fort remains.
3. Printed page33 Gettysburg example:12/14SP, final4/8DRMs, natural4/2dice → defender wins, survivors6/10 before general casualties and retreat.
4. Actual legal finalDRMs for a1-SP amphibious attack on an ungarrisoned fort (+4 force ratio, Confederate+2 fort) →0/36 captures.
5. Same for2 attackingSP →36/36 captures, before unmodeled effects.
6. Sherman2-SP land corps versus1-SP fort in ordinary geography with no extra modifiers (final3/2DRMs) →18/36 captures. Three attacker naturaldice produce the required asterisk, and every defender die inflicts1 attacking loss; actual attack survivors remain1.

These six probes were hand-established from the rule examples/CRT before evaluating the implementation. They do not establish a whole-battle probability when reactions, leader losses, retreat losses, surrender or card effects alter that battle.

## Remaining limits worth preserving in documentation

- Final DRM legality is delegated to caller. Some existing edge tests use hypothetical final values that may not correspond to an attainable board position; they validate branches rather than prove legal-play coverage.
- `possible_general_casualty_window` does not incorporate low/high-odds, supply or protected-commander exemptions. This is acceptable under its current name/scope; avoid converting it to a casualty prediction.
- Attacker continuation is before commander casualties, remaining movement and other restrictions, as expressly labelled.
- The API's symmetric no-fort10:1 rejection follows a literal reading of5.72. An independently sourced ruling would be useful before treating unusual deliberate1:10 attacks as fully resolved legal-game behavior; the evaluator currently delegates such encounters rather than fabricating a CRT result.
- The standing-fort land profile is an interpretation, not an established designer answer. Keep `rules_fort_elimination.md` adjacent and retain both sensitivity profiles until resolved.
