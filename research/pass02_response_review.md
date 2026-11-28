# Independent response and ordinary-phase review

Scope: current `docs/REACTIONS.md`, the corresponding retreat paragraph in `docs/DESIGN_SPECIFICATION.md`, and `src/phase_math.py`, checked against the local official GMT 2024 rules text, especially4.25,5.81-5.83,7.21-7.24,9.1-9.2 and12.2-12.7. This is a source/contract review, not a complete response engine or campaign audit.

## Findings requiring wording changes

### R01 - fort-garrison preference must not empty the actual interceptor

The reviewed wording says to leave a one-SP fort garrison if available, unless taking it better prevents immediate defeat/capital/Army loss. Rule5.81 specifically requires leaving the fort ungarrisoned when its garrison is the only SP available to the intercepting force. A preference to leave that only movable SP can accidentally select a zero-strength/nonmoving interception or suppress an otherwise legal useful interception. The general legality-first clauses reduce the risk, so this is a paper-procedure conflict rather than evidence of an executed illegal engine action.

Smallest fix: leave a preferred one-SP garrison only when a legal intercepting force with at least one actual movable SP remains. If that is the sole movable SP, take it and leave the permanent fort behind ungarrisoned. Never move the fort itself or add a phantom SP. Keep the organizational exceptions and movement-type cap.

Hand-worked reproduction: an eligible general with one infantry in a supplied fort has a legal adjacent interception opportunity, and no additional infantry/cavalry are available. Leaving one infantry leaves no actual intercepting SP. Taking the infantry with the general leaves an ungarrisoned fort and the legal force to resolve the interception attempt. The actual roll and any other legal restrictions remain necessary.

### R02 - distinguish retreat-before-battle eligibility from forced-retreat priorities

The main specification previously referred retreat-before-battle destination selection to official retreat priorities. Rule7.24 has a distinct eligibility rule; the rule7.61 forced-retreat list eventually includes enemy-controlled destinations, which are not ordinary7.24 prebattle options. `REACTIONS.md` should state the prebattle restrictions rather than rely on the operator to choose the right similarly named rule.

Smallest fix: for retreat before battle use an adjacent friendly-controlled or neutral destination, free of enemy SP, excluding the attacker's entry-origin space; apply the actual Union-port naval-retreat exception and other specific restrictions. If no such legal destination exists, a battle occurs even when the force has an automatic cavalry/previous-loss retreat entitlement. Within eligible destinations use supplied safety/objective/name preferences. Reserve the official forced-retreat priority list and its enemy-choice rules for postbattle retreats.

Example boundary: cavalry surrounded by enemy PC markers does not acquire permission to enter an enemy-PC destination merely because it can normally retreat automatically. Conversely a supplied enemy-PC destination appearing later in7.61 does not become an ordinary prebattle retreat destination.

The parent was notified of both points before this report. Preserve the source version/final edit status in its checkpoint; this report does not itself modify the main documents.

## Confirmed correct response boundaries

- One ordinary interception attempt is global per player per enemy move, not per force or per entered space; a Campaign's later moves reset it individually.
- The ordinary attempt is spent on success or failure. Successful interception causes immediate battle and forbids retreat before that battle. Failure may permit a subsequent legal retreat attempt.
- Failed retreat-before-battle causes immediate battle, closing a later interception attempt before that battle. Successful retreat does not itself spend the ordinary interception opportunity.
- Successful interception uses its whole legal force with the actual cap/fort/organization/cavalry-alone exceptions, not the voluntary field/light package or a generic soft capital guard.
- Ordinary land interrupts gain no naval permission. Actual response cards are spent from the bot's real hand; no replacement Strategy card or extra Dispatch is invented. Campaign movement finishes before the ordinary next round where4.25 requires it.
- Forced-retreat choice stays with the faction which the actual rules assign, including cases where the victorious enemy chooses.

These are rule-conformance checks. Choosing when a useful defense warrants spending a scarce response remains bot policy and is not demonstrated optimal by this review.

## Ordinary phase arithmetic

No confirmed arithmetic defect was found within the declared scope. Attrition uses the changed SP size for forage. Fortune adjustments are +2 when an ordinary gain flips negative to positive and -3 when a loss flips positive to negative. The Army-elimination penalty precedes the large-battle victory gain. Resource transactions affect both factions using their separate directions.

`research/pass02_phase_assertions.py` adds six independently fixed numeric checks: simultaneous-step effect order99versus97, resource3thenfort1 with faction-specific directions, forage thresholds8->6->5 and9->7->5, explicitly caller-selected forage exemption, and un-clamped negative SW arithmetic. All6 pass. Existing16 phase tests also passed when supplied by the implementation worker; this review did not need to repeat their identical cases.

The module deliberately does not decide supply, identity exemptions, scenario adjustments, legal effect ordering, when resources were actually destroyed, or victory. Its returned intermediate values are not permission to continue a game which has already ended. In particular, the arithmetic-only crossing-zero example must not be mistaken for an adopted17.21 timing interpretation.

The coastal-fort/lone-cavalry out-of-supply wording remains an explicitly external ruling boundary; the primitive's numeric force size does not silently resolve it.

## Reproduce

`python3 research/pass02_phase_assertions.py`

Primary source: GMT, *For the People, Rules of Play,2024 Edition*, supplied local copy `research/rules_2024.pdf`; https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf . No full games, board-state simulations or physical playtests were performed for this review.

Reviewed arithmetic source SHA256: `4870fe1a315138b455503ab02b253284a02dfe553addfd8ce17a9fb899757f7e`.

## Correction verification

The parent revised the actual main documents during this review. The latest response procedure explicitly preserves at least one movable SP for interception, takes the sole garrison when required, separates7.24prebattle eligibility from7.61forced retreats, requires an eligible destination even for automatic retreat, and spells out7.22expiry at the next enemy move. Both R01 and R02 are corrected in that wording. No execution-engine response test is claimed.

Reviewed final file fingerprints:

- `docs/REACTIONS.md`: `bee619dbd597c11eeaa628adba6131dfb3d7b1c7bea8d10931b4d45184237f86`.
- `docs/DESIGN_SPECIFICATION.md`: `e1733c3520549f52cd5e3c07be58699438b3ef2a70825a81fa04fe13dc988118`.
- `src/phase_math.py`: `4870fe1a315138b455503ab02b253284a02dfe553addfd8ce17a9fb899757f7e`.
- `research/pass02_phase_assertions.py`: `996e2887f637fc1d90252c9e87682644866504cc8878d61d2b3c3532b0646456`.

## Independent critical values from the printed Summer1861 example

Before the machine-readable turn ledger was available, I independently checked these explicit published-example entries (printedpp7-8) as expected comparison values; this is not a claim that a bot generated the moves.

- Fort Pulaski:2UnionSPagainst an ungarrisoned0SPfort; dice1+4=5 and2+2=4 give printed1/1. OneUnionSPsurvives and occupies. The printed example expressly delays political control andfortSWcredit until thePCmarker is placed. Occupation/capture in a conditional combat evaluator is not itself PCplacement.
- First Manassas:6Unionagainst7Confederate; dice5+1=6 and3+4=7 give2losses on each side. This unstarred tie favors theCSA. The surviving4UnionSPretreat toFrederick andabsorb its1SP, giving5; Confederatesretain5includingStuart. No modified10means no leader-casualtywindow.
- McDowellrelief:Union96(-)minus6becomes90(-), without a second fortune penalty because direction staysnegative. Its medium-battle defeat doesnotqualify for thelarge-battle halfcost.
- Political effects:Union90(-)+WV5+MO10+FortPulaski1+fortune2=108(+). CSA96(-)-FortPulaski1=95(-).
- Attrition:UnionAoP5->4andCairo7->5lose3total; CSA Nashville5->4,Manassas5->4,Springfield3->2andColumbus3->2lose4total. Other listed stacks do not exceed2at this checkpoint.

These values were sent directly to the turn-trace worker as independently established checkpoints. The complete ledger and its source/quantity accounting still require its own checks.
