# Conditional battle evaluator

Version 0.1.0. This is a **one-battle component**, not a full rules engine or a game simulation. Inputs include an independently legal participating force and independently computed final DRMs. It enumerates the 36 equally likely pairs of d6 results exactly; no seed or statistical estimate is involved.

## Implemented

- CRT size from total SP and separate attacker/defender casualty columns.
- Modified-roll saturation at row 10, printed-result battle winner, asterisk cancellation at resource/capital spaces, and actual damage limits.
- Immediate SP survivors, including mutual elimination outside forts and the explicit surviving-fort amphibious exceptions.
- Separate battle winner and space occupation, including an eliminated winning attacker, an eliminated winning defender, and the losing amphibious assault exception.
- Potential continuation for surviving land Army/Corps moves under the battle conditions. This is not permission to move without remaining allowance or after a commander casualty.
- Rejection of non-CRT land encounters: an already ungarrisoned fort and a 10:1 no-fort overrun. Resolve those by their own rules instead.

## Evidence

`combat_test_output.txt` records **24 passing tests**. They include both printed page34 examples, section18 fort cases, protected-space asterisks, strength/damage caps, mutual elimination, land versus amphibious occupation, strict greater-than-two continuation when the formal defender wins but dies, invalid inputs and battle-size boundaries.

An additional sweep inside the tests covers 213 non-overrun force pairs (each side 1-15 SP), four selected final-DRM pairs and both protection profiles: **1,704 conditional forecasts / 61,344 enumerated die pairs**. It checks bounds and accounting; it does not independently prove every rule.

`combat_tables.json` has six 10x10 raw battle-winner tables (three battle sizes, with/without resource/capital protection), **600 entries / 21,600 die pairs**. Axes are absolute final DRMs, not just their difference. Tests check monotonicity and protection ordering. Entries do not substitute for occupation/survivor checks.

`combat_forecasts.json` retains every die pair for 12 diagnostic examples, **432 die pairs**. `combat_receipt.json` records source/test/rulebook hashes and an eight-case agreement check with the separately written raw-CRT probe. That probe comparison checks raw battle wins only, because the independent probe does not implement survivors or occupation.

These counts overlap in purpose and are not counts of games. **Full campaigns:0. Human tabletop playtests:0.**

## Diagnostic findings

| Conditional position | Attacker battle wins /36 | Attacker occupies /36 | Implication |
|---|---:|---:|---|
| 6SP vs3SP, finalDRMs0/0, medium | 6 | 6 | A 2:1 SP ratio alone is a poor attack criterion. |
| Same SP, finalDRMs4/0 | 30 | 30 | Commander and other final DRMs can dominate raw numerical superiority. |
| Same SP, finalDRMs0/4 | 2 | 2 | Treating 2:1 as automatically favorable would order weak attacks. |
| 2SP vs1SP, land, unfortified resource/capital, finalDRMs3/0 | 6 | 36 | The defender dies and the attacker survives even when the defender wins the CRT comparison. Raw battle-win probability alone can reject a certain capture. |
| 1SP vs0SP fort, amphibious, finalDRMs4/2 | 24 | 0 | Formal wins can fail to capture when the attacking SP dies and the zero-SP fort survives. |
| 2SP vs0SP fort, amphibious, finalDRMs4/2 | 36 | 36 | With these normal final modifiers the attacker always survives and captures. |

All figures are conditional on legal attacks, specified DRMs and the listed model exclusions. They say nothing by themselves about full-game strength.

## Interpretation profile

The default `land_fort_mutual_elimination_profile="fort_survives"` extends the standing zero-SP fort principle to a land battle whose garrison dies. The source glossary, 7.33 and explicit amphibious examples in section18 strongly support it, but no separately attributable designer ruling on this precise land case was found. See `research/rules_fort_elimination.md`.

The alternate `"mutual_rescue"` profile is available for sensitivity checks. It changes only the disputed land-fort rescue condition; the naval fort cases always follow explicit section18. The chosen profile is retained in every forecast input and the caveat in its metadata. Do not silently combine profiles.

## Not modeled

The module does not calculate the legal action/route, force eligibility, command and cavalry contributions, interception, retreat before battle, legal retreat destinations, retreat PC losses, surrender, leader casualties, elite-unit losses, Army organization, SW/PC effects, campaign activation ownership, Emancipation timing or event effects beyond already supplied final DRMs. Survivors are **before retreats**. General-casualty windows are flagged, not resolved. A complete game must resolve every omitted step normally.

## Reproduce

From the project root:

```sh
python3 -m unittest discover -s tests -p test_combat.py -v
python3 src/combat.py --output evidence/combat_forecasts.json --table-output evidence/combat_tables.json
```

Primary source: GMT, *For the People, Rules of Play,2024 Edition*, sections5.72-5.73,6.42,6.81,7.31-7.34,7.81,7.10 and18. The original rendered CRT was inspected on printed page34; the two-column text extraction was not used to infer column order.

https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
