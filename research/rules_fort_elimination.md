# Fort survival when its last garrison SP is lost

Independent narrow rules review, 2026-11-24. This document distinguishes explicit published instructions from an inferred extension. It does not claim a designer ruling or executed test.

## Recommended interpretation

**Do not apply the mutual-elimination SP rescue of 7.34 when a defending fort remains after all defending infantry/cavalry SP are lost. This includes a land attack that began against a garrisoned fort.** Resolve the CRT winner and surviving occupation separately. A surviving fort is not a surviving Army and is not a newly created infantry SP.

The amphibious case is explicit in section 18. The extension to land is a strong inference from the game's general fort and combat definitions, not a separately located explicit land-battle FAQ. Record that evidentiary distinction.

## Primary evidence

The interpretation above is grounded in GMT's official *Rules of Play, 2024 Edition*:

https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf

Local copy: `research/rules_2024.pdf`, SHA256 `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`.

| Rule | Printed page | What it establishes |
|---|---:|---|
| 1.2, Forts glossary | 3 | The fort represents physical works, guns and artillery personnel. An ungarrisoned fort has nominal zero SP but remains an SP for game purposes, explicitly including battle. This definition is not limited to amphibious combat. |
| 5.21 | 16 | An Army with no SP is eliminated immediately even if on a fort. Thus a remaining fort cannot save its Army marker. |
| 5.34 | 18 | A zero-SP fort differs from a location with no SP; one inactive general can be supported there. Again this is a general definition, not amphibious-only. |
| 5.72 and 6.81 | 22,29 | A fort already ungarrisoned when entered by land is removed/captured without a battle. That initial-entry rule is distinct from a garrison dying during an ongoing battle. |
| 6.81 | 29 | The ungarrisoned fort's special amphibious tie behavior requires an attacker surviving the losses. |
| 7.32 | 31 | Determine the formal battle winner from CRT results, not actual casualties. The winner and the force occupying the space can differ under 7.33. |
| 7.33 opening | 31 | A formally victorious attacker that is eliminated cannot force the defender to retreat. |
| 7.33A | 31 | When a victorious defender's mobile force is eliminated in a fort/coastal fort, the attacking force retreats. This is written as a general combat rule. |
| 7.34 | 31 | The special retention of SP applies only when both sides are eliminated. The standing zero-SP fort means that antecedent is false under the interpretation recommended here. |
| 7.81 | 34 | The zero-SP defense exception governs damage inflicted; it does not create an infantry SP or remove the fort after the garrison dies. |
| 18, garrisoned fort cases | 45 | For amphibious 1-1 and 1-1* outcomes the fort survives its garrison. Therefore 7.34 does not revive an eliminated attacker or defender. The 1-1* invasion needs an actual surviving attacking SP to succeed. |

## Why the land extension follows

1. Section 18 explains the result by the fort's continued existence, using the general battle sections 7.33 and 7.34. It does not identify a special amphibious-only fort-survival mechanism.
2. The general glossary assigns the zero-SP fort its continuing game status; the corps-organization rule independently confirms that zero is different from absence.
3. The general combat rules already preserve a fort after the defending field force is lost (7.33A).
4. There is no general permission to erase the fort automatically as soon as its garrison dies. Removal follows successful enemy action and surviving occupation. The prebattle automatic removal of an already ungarrisoned fort cannot be retroactively used by an eliminated attacker.

A contrary implementation would have a land attack revive an infantry SP under 7.34 while a comparable amphibious attack cannot, despite the rules explaining the latter by the same standing fort and general combat provisions. No primary evidence found supports that distinction.

## Crucial implementation distinctions

- Keep `formal_winner`, `attacker_SP_remaining`, `defender_SP_remaining`, `defender_fort_remaining`, and `space_occupied_by_attacker` distinct.
- Determine whether the fort was garrisoned **when the battle began**. Do not retroactively apply the ungarrisoned-fort tie rule merely because the garrison's casualties leave zero SP.
- A formal attacker win with no attacker survivors does not capture the fort. Do not overwrite the formal CRT winner with a defender win merely to express that capture failed.
- An Army reaching zero SP is eliminated despite fort survival, with Army SW and general handling still required. The fort cannot serve as one of that Army's infantry SP.
- A fort never gains a new infantry SP merely because it held the position.
- An already ungarrisoned land fort is a different entry case: remove/capture under 5.72/6.81, without a battle or 7.34 analysis.
- Do not grant the fort an extra numeric SP for battle-size, casualty-cap, or force-ratio arithmetic. It is a nominal zero-SP defense, not a hidden additional garrison.

## Concrete land fixture

A non-capital, non-resource space has a Confederate fort and one Confederate infantry SP, no defending general. A legal Union corps with one infantry SP and a general with offensive battle rating at least 1 attacks by a legal non-river-blocked land connection. Choose dice/modifiers so the attacker inflicts `1*` and defender inflicts `1` in a small battle. For example, Union offensive rating1 and natural6 produces modified7 on the defender column; Confederate natural2 with fort+2 produces modified4 on the attacker column.

Expected under the recommended interpretation:

- Formal battle winner: Union attacker under 7.32, because the asterisk applies outside protected capital/resource geography.
- Actual Union infantry remaining: zero.
- Actual Confederate infantry remaining: zero.
- Confederate fort remains, now ungarrisoned; attacker does not occupy the space.
- No 7.34 infantry revival for either side.
- Elimination/return handling for the eliminated Union corps general is separate.
- No Confederate-fort-removal SW effect, because the fort was not removed.

This fixture is a **proposed assertion**; it has not been executed here. It is chosen to avoid leader-casualty thresholds and to isolate the fort issue.

## Additional proposed assertions

| Mode and prebattle defense | Attacker/garrison SP | CRT losses to attacker/defender | Expected occupation/survivors |
|---|---:|---|---|
| Land, garrisoned fort, ordinary geography | 1/1 | 1 / 1* | Formal attacker win; attacker eliminated, garrison eliminated, zero-SP fort holds; no rescue |
| Land, garrisoned fort, ordinary geography | 1/1 | 1 / 1 | Formal defender win; both mobile SP eliminated, fort holds; no rescue |
| Land, garrisoned fort, ordinary geography | 2/1 | 1 / 1* | Attacker survives1 and wins; remove/capture fort under normal occupation |
| Land, garrisoned fort, ordinary geography | 2/1 | 1 / 1 | Defender formally wins; garrison dies, fort holds; attacker retreats with1 |
| Land, garrisoned fort, resource/capital | 2/1 | 1 / 1* | Protected geography cancels asterisk tie benefit; fort holds, attacker retreats with1 |
| Land, no fort, ordinary geography | 1/1 | 1 / 1* | Both eliminated condition is met; 7.34 retains1 attacking SP |
| Land, no fort, ordinary geography | 1/1 | 1 / 1 | 7.34 retains1 on each side; attacker retreats |
| Amphibious, garrisoned fort, ordinary geography | 1/1 | 1 / 1* | Explicit section18 case: invasion fails; no revived attacker |
| Amphibious, garrisoned fort, ordinary geography | 2/1 | 1 / 1* | Explicit section18 case: attacker survives1 and invasion succeeds |
| Amphibious, garrisoned fort | 2/1 | 1 / 1 | Explicit section18 case: invasion fails despite surviving attacking SP |
| Land, already ungarrisoned fort | 1/0 | No battle | Automatic removal/capture, subject to legal entry; not a mutual-elimination result |

These are intentionally conditional fixtures. Full map legality, supply, generals, fort ownership and scenario conditions still have to be validated before a full-engine replay.

## Scope, confidence and remaining ambiguity

- **Verified directly:** the amphibious outcomes in section18; general fort definitions; an Army at zero SP does not survive because of its fort; 7.33 distinguishes winning from occupying.
- **Strongly supported inference:** the same surviving-fort exclusion from 7.34 in a land battle that began against a garrisoned fort.
- **Not verified:** an explicit later designer answer saying that this land extension applies. Targeted searches for 7.34, garrisoned fort, land battle and zero-SP fort found the official rules and community summaries, but no attributable primary answer resolving that precise distinction. The linked legacy designer Tripod page returned503 during this check.
- Do not use the designer's brief thanks on a community flowchart as blanket certification of its edge cases. It is not a specific ruling.

Recommended release handling: use the above interpretation consistently, retain an implementation comment pointing to 1.2/5.34/7.33/18, and keep the land-specific point in the rules-questions ledger until a direct designer/publisher answer is available. This is narrower and better evidenced than blindly applying 7.34 whenever both numeric SP counters hit zero.

## Late historical clarification check

The publisher-linked tournament website has a page explicitly identifying itself as official Rules Q&A: https://forthepeopleqa.wordpress.com/qa/ . Its old latest-rules header is obsolete, but individual dated rulings can be checked against current rules. The May2011 fort-timing answer says a fort is removed after retreats, allowing a losing Confederate force to use it when retreating across a river. That supports preserving the fort until successful occupation is resolved. It does **not** directly answer mutual infantry elimination in a land battle. No 7.34 answer was present on that page. The full page text is saved as `rules_legacy_qa_text.txt`.
