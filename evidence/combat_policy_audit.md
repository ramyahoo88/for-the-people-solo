# Combat-policy integration review

Independent component review of the current `src/policy.py` and `docs/DESIGN_SPECIFICATION.md`. This review does not assert full-game legality, a validated action generator, campaign balance or tabletop ease. No campaign simulations were run.

## Required-outcome concordance

The specification correctly says to count outcomes that achieve the action's actual objective and leave the required surviving force. A raw CRT win is not the same as occupying a space. The policy's `favorable_pairs` must be supplied by an operator or future verified adapter using the correct event, route and combat context.

| Objective | Appropriate conditional count | Wrong substitution |
|---|---|---|
| Capture a space with a surviving force | `occupation == attacker`, plus any stated surviving-SP requirement | Raw CRT battle wins |
| Obtain a battle-win SW effect while preserving the force | `battle_winner == attacker` AND required survivors | Captures alone, or separate win/survival averages |
| Continue through a battle toward a later target | Required occupation/survivors AND continuation permission, plus remaining legal movement | Raw win or capture alone |
| Survive/defend a critical position | Exact defense objective after all relevant steps | One minus attacker raw wins when occupation exceptions apply |
| Certain immediate victory | All relevant outcome branches must achieve the victory before intervention | A selected 12/36 emergency battle prospect marked certain |

The component returns individual roll records. Intersect requirements on the same record; multiplying independent win and survival fractions would be wrong because they arise from the same dice.

The policy's outcome names `capture_and_survive`, `battle_win_and_survive` and `verified_objective` are useful contract labels. They are not proof that the supplied number was calculated correctly. A future adapter should retain the precise Battle input/profile, outcome predicate and source receipt with each candidate, rather than manually retype raw table values into a generically named field.

## Thresholds

| Policy condition | Required favorable die pairs /36 |
|---|---:|
| Cautious Dispatch | 27 |
| Steady Dispatch | 24 |
| Press Dispatch | 18 |
| Emergency voluntary counterstroke | 12 |
| Compulsory legal instruction | No discretionary probability veto |

These are original design hypotheses, not calibrated human difficulty levels. Printed aids must show all four voluntary thresholds, including **27**, and call the count the required objective outcome. An aid showing only raw wins and 24/18/12 would omit the cautious threshold and encourage the wrong measurement in low-SP battles.

At this review's initial inspection no generated paper aid was yet present in `output/`, so the proposed raw-aid inconsistency is a release check, not a claim that an inspected shipped PDF is wrong.

## Issues found and current repair status

During review, two initial defects were reported to the root implementer and corrected in the current policy:

1. **Unscored voluntary attack.** An ATTACK candidate with `favorable_pairs=None` initially bypassed all thresholds. The current contract rejects an unscored voluntary ATTACK or an action explicitly marked `requires_battle`.
2. **Compulsory play versus safety veto.** The initial safety check could reject a mandatory event or a declared forced attack because it exposed immediate defeat. The current safety check exempts mandatory urgency0 and forced attacks. Hard legality, actual hand and event timing remain required.

Two follow-through checks were then reported:

- A forced instruction must also survive the usefulness/prospect-metadata filters. A compulsory move may be harmful or have no useful effect; those are policy judgements rather than permission to omit it. Derive compulsion from the actual mandatory event/committed instruction, and skip discretionary exposure, probability and usefulness vetoes consistently. A typed flag is not authority to invent a free move.
- A candidate explicitly claiming `future_victory_certain=True` cannot simultaneously count only12/36 required-objective outcomes. If an immediate-win candidate supplies an outcome prospect, require36/36 at minimum or declassify its certainty. Even36/36 conditional CRT prospects do not establish certainty against unresolved routes, reactions, leader effects or later timing.

The current final status of these follow-through checks should be established by the reproduction below after the root's edits, not by relying on the older source hash from initial inspection. The review artifact deliberately retains the finding history so a later repair cannot be mistaken for an unperformed check.

Last executed contract reproduction for this review: policy SHA256 `c58ad81d84d43476b71efb83524f19a79612125707bcb18b7f49648c644a912e`. The forced/no-useful-effect candidate was still rejected, and the contradictory certain/12-of36 candidate was still accepted. Thus both follow-through checks remained open on those exact bytes. Subsequent root fixes require rerunning the retained assertions.

```python
from src.policy import Candidate, PublicContext, choose, load_dispatches

d = next(x for x in load_dispatches() if x['side'] == 'USA')
ctx = PublicContext('USA', (1,), cards_left=1)

# Externally certified candidate records exercise the contract only.
# They are not complete map positions or a claim that card1 itself forces
# a particular attack. Real compulsion must first be established by rules.
forced = Candidate('forced', 'ATTACK', 1, 'OC', 'target', legal=True,
                   attack_is_forced=True, meaningful=False,
                   leaves_immediate_defeat=True)
assert choose(ctx, d, [forced])[0] is not None

contradictory = Candidate('contradictory', 'ATTACK', 1, 'OC', 'target',
                         legal=True, urgency=1,
                         future_victory_certain=True,
                         favorable_pairs=12,
                         prospect_outcome='verified_objective')
assert choose(ctx, d, [contradictory])[0] is None
```

Do not treat the generic `legal=True` and compulsion flags in these fixtures as independent rules validation. They isolate policy precedence and consistency, because the policy module explicitly delegates full legal-action generation.

## Exact diagnostic positions

The one-battle component's existing24 tests and retained records already establish these conditional distinctions:

| Position | Formal attacker wins /36 | Attacker occupies /36 | Policy consequence |
|---|---:|---:|---|
| Land2SP vs1SP, no fort, resource/capital, finalDRMs3/0 | 6 | 36 | A capture policy must accept the certain territorial result after its other legality/safety checks. A battle-win SW objective has a different prospect. |
| Amphibious1SP vs0SP fort, finalDRMs4/2 | 24 | 0 | The attacker can formally win while dying, so a raw24 gate must not authorize a capture mission. |
| Medium6SP vs3SP, finalDRMs0/0 | 6 | 6 | Numerical2:1 alone is a poor attack screen. |
| Same SP, finalDRMs4/0 | 30 | 30 | Replacing absolute finalDRMs by force ratio alone loses decisive information. |

The default extension of fort-survival to land mutual elimination is an explicitly recorded inference. The alternative profile must not be silently mixed into these counts. See `combat_validation.md` and `research/rules_fort_elimination.md`.

## Practical paper-aid proposal

A printed raw battle-winner table can be a useful fast path, provided its exact limitations are visible. Use six tables: small/medium/large, ordinary space/resource-or-capital. Rows and columns are absolute final attacker and defender DRMs; include 27/24/18/12 threshold markers.

First separate no-CRT encounters (an already ungarrisoned fort entered by land, a legal overrun or an unopposed move). They use their own rules and do not need a fictitious forecast.

For normal CRT battles, the following are **sufficient fast-path conditions** under the modeled rules. Both mobile forces are guaranteed to survive CRT casualties, so a formal attacker win means surviving occupation:

| Battle size | Sufficient starting SP for fast raw-table use |
|---|---|
| Small | Attacker at least3, defender at least2 (which within the5SP maximum is3vs2) |
| Medium | Attacker at least4, defender at least4 |
| Large | Attacker at least7, defender at least6 |

These use the largest losses printed in the relevant CRT columns and are conservative, not necessary. They do not validate supply, route, modifiers, retreat-before-battle, actual participating SP, special resolution events or later continuation.

This fast path guarantees at least one surviving SP. If the mission needs a larger surviving garrison or force, check that stricter requirement separately before using the count.

For a **land, unfortified capture** with lower SP, a second fast screen can be exact: if every possible attacker roll eliminates the defender after the damage cap, and the attacker survives every possible defender roll, capture follows even when the defender formally wins. One useful concrete case is small battle2SP vs1SP, final attackerDRM at least3 and final defenderDRM at most3. The attacker always inflicts1 and never loses bothSP. Resource/capital asterisk protection does not prevent the resulting occupation. This shortcut must never be applied to a fort or a losing amphibious assault.

For remaining low-SP/fort/amphibious cases, use the exact mechanical calculator or purpose-specific occupation/survivor aid. A raw table must not be labeled a complete capture prospect. Merely telling the player to skip every unresolved low-SP attack would hide a passivity problem, not complete the paper policy.

The ordinary two-SP ungarrisoned-fort assault is a helpful example only with its normal final modifiers. Section18 also describes rare2-Any CRT outcomes which fail. Do not turn the common2SP rule of thumb into an unconditional success rule when extra defending general/other finalDRMs can reach row10. The evaluator keeps raw-result victory distinct from the zero-SP fort's capped actual damage.

## Conditional-probability limit

The36-pair forecast is conditional on reaching this battle without intervening changes. A Running the Guns roll, retreat-before-battle, interception, held interrupt, changed force composition or forced retreat can change the relevant branch before or after it. In particular, a route with a50% chance followed by a36/36 capture does not provide a36/36 chance of achieving the full operation. General casualties can stop an Army's continuation even after it captures. A fixed36-pair field cannot represent every compound probability exactly.

For now, retain those as explicit operator checks and do not claim the harness verifies operation-level success. A future adapter should combine branch probabilities as exact fractions or use conservative bounds while preserving the actual response windows and information available to each side.

## Verdict

The design specification has the right central distinction between a formal battle win and the required mission outcome. The exact battle component supports that distinction and exposes its limits. The current project remains a development framework until compulsory-policy precedence, certainty consistency, final paper-aid labeling and the unmodeled operation branches are checked on the final artifacts. No campaign-strength verdict follows from this component review.
