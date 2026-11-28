# Pass08 supply, retreat and mandatory-choice audit

## Confirmed paper-policy priority omission

The existing main specification's forced-retreat decision tells a victorious bot, when it legally owns the destination choice, to prefer harm to the defeated opponent's supply, then objective direction, then Dispatch name order. The detailed response procedure delegates actual official priorities correctly, but repeats the supply/objective choice without an explicit immediate-victory override. The normal Strategy-round 'win now' priority is not stated as governing this mandatory, no-card decision.

This is a **decision-policy omission**, not permission to ignore a retreat rule and not a demonstrated whole-game implementation bug. The harness has no general retreat engine. The important repair is to choose an actual certain victory before the existing supply/objective/name preferences **inside the highest legal retreat tier and only when the bot owns that choice**. Likewise, a bot-owned mandatory choice should not voluntarily cause certain automatic defeat when a legal same-tier alternative avoids it. Human-owned choices remain human-owned.

## Named postbattle witness

Start at the retreat decision after an actual land battle at Nashville during a Summer1863 Strategy phase. UnionSW is100(+), with no competing automatic-win condition. The defeated Confederate Army retains one infantry and J.Johnston; Union attacked from BowlingGreen, so that entry origin is excluded. Murfreesboro contains Union infantry, excluding that other land exit. The map's direct Nashville–Clarksville rail and Nashville–Franklin rail were visually inspected in the existing immutable module crop; the official5.26 Army example independently supports the former. No naval-retreat exception applies to this Confederate land Army.

Clarksville and Franklin both have Union PC markers, no Union SP/fort, and two actual Confederate infantry already present. Clarksville also contains a second Confederate Army commanded by Bragg; Franklin's two infantry are an ordinary stack, with no Army marker or general. These are legal possible occupation states before a Political Control check; having Confederate troops present does not by itself erase an existing Union PC marker. The actual current space is exempted from the LOC path's control restriction by8.1.

Both potential retreat endpoints have real LOCs through the friendly Dover–McKenzie–Humboldt–Memphis network. A Confederate fort at Dover denies the relevant Union naval control, allowing the Clarksville approach/crossing and CSA supply. The outer position stipulates that Memphis has another legally open friendly connection to unspent Atlanta, meeting8.2's two-endpoint ultimate-source requirement. This is an externally checked supply-network premise, not a graph-generated route proof. No other adjacent eligible destination exists. Thus both destinations are the highest available **7.61 Priority5**, and the victorious Union player chooses; no Priority1–4 space is skipped.

CSA SW is13(-). Actual source metadata gives both J.Johnston and Bragg political8. Retreat into Clarksville forces one Army's removal under5.24, charging the normal5CSA Army SW plus the removed commander's8. Either Army owner choice has the same13SW cost:13(-)→8(-)→0(-). The actual17.21 automatic Union victory follows. The audit does not execute later post-victory infantry or general cleanup.

Retreat into Franklin consolidates the surviving Army infantry with the two existing friendly infantry before the enemy-PC loss under7.61; its one-SP penalty therefore does not eliminate the Army. No Army merger/removal occurs and no SW loss is due from that retreat choice. The CSA remains at13(-).

With all stated supply-harm assessments tied and both locations one step from the bot's Nashville objective, actual **USA-09** has descending name order. The old stated tie sequence chooses Franklin; the proposed immediate-win-first decision chooses Clarksville. This demonstrates a meaningful missed-win case under those declared old tie assessments, not proof that every operator's qualitative reading of 'harmful supply' would be identical.

## Runnable bounded comparison

`scripts/pass08_retreat_probe.py` records the real Dispatch direction, both actual command political ratings, the ordinary SW transactions, and old/proposed choices. It also checks three categorical guards: a lower-priority winning destination cannot override a higher legal tier; human choice is preserved; and a no-win version retains the old tie preference. `evidence/pass08/retreat_probe.json` and its retained output contain the result and hashes. `retreat_baseline.json` retains the exact prior paragraph and its hash from the durable version8 package, avoiding a race with root's subsequent manuscript edits.

These are supplied-category decision and arithmetic assertions, not four map-generated positions, a complete retreat resolver, executed combat branch, turn or campaign. Parent/root owns any production manuscript change; this worker changes no main source/data/output files.

## Other inspected boundaries

No new rule violation was confirmed in the existing prebattle7.24 destination/retreat-attempt procedure, one-interception timing, whole-force interception exceptions, Army/Corps continuation conditions, or source-qualified endpoint supply screen. General death, leaderless-command and zero-SP Army removal remain actual rules to resolve outside the scoped battle forecaster. The current response wording correctly retains actual card130's explicit printed replacement exception; no generic response draw is granted.

Primary references: GMT2024 rules5.24,6.26(Dover commentary),7.61–7.63,8.1–8.2,12.7 and17.21. Immutable map member `images/FTP map-2014C BR.png`, SHA256be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99. General ratings/Dispatch IDs are the supplied module-profile metadata; current rules/actual physical components retain precedence. No commercial image is added to the deliverable. Full campaigns0, physical playtests0, timing measurements0.


## Postfix manuscript review

The first postfix check caught that only the detailed response procedure had changed while mainsection7 still carried its old paragraph. Root aligned the main instruction before packaging. Final scoped review accepts mainsection7, REACTIONS and QuickReference: use the highest actual official priority and actual legal chooser first; take an actual automatic win or avoid otherwise certain defeat with real Army-removal/consolidation SW/checkpoints; then apply existing supplied-safety or harm/objective/name ties. Human ownership and official priority ordering remain intact. These are manuscript checks, not a new general retreat implementation or game tests. The exact final scoped paragraphs and hashes are in `retreat_postfix_review.json`.

## Primary rendered priority-table and counter check

Independently rendered and read official2024 printedpage32 at1.3x during this pass. Priorities1/2 are friendly/neutral withLOC;3/4 friendly/neutral withoutLOC;5/6 enemy-controlled with/withoutLOC. The victorious player selects among multiple eligible destinations only at5/6. The two UnionPC endpoints therefore remain enemy-controlled despite friendly Confederate infantry present; they are not Priority1or4. This classification preserves the official7.61control distinctions and the later occupation/PC timing under11.1. Actual J.Johnston and Bragg sprites were freshly extracted from the immutable originalmodule and displayed; both politicalratings are8 and imagehashes match the metadata. Sourceimages remain temporary and are not included in the package.
