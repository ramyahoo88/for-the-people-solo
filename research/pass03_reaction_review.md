# Independent review of critical-response payment protection

## Scope and verdict

Reviewed the current `src/policy.py` addition, `tests/test_response_retention.py`, the original policy proposal, actual supplied card#1 and#28 faces, and the frozen `evidence/pass03/policy_before.py`. This is an externally validated candidate/payment-contract review, not a map legality engine, full turn or strength study.

The central implementation matches the bounded proposal: it only defers an ordinary protected OC payment when an accepted unprotected OC payment remains in the same externally certified action group. It does not drop the action, invent a replacement card, assume different target/force/effect choices equivalent, or suppress use of the response as an EC. Immediate-win/urgent-defense instructions retain their ordinary priority. Ordinary lowest-adequate-OC ordering remains when protection is absent or no substitute payment exists.

Actual public threat/window eligibility and identical-effect grouping are still **caller responsibilities**. A payment-group label is not an independently checked proof that a3OC political play and1OC political play have identical effects. The demonstrated comparison therefore uses Union fort construction, expressly available on1/2/3OC under6.86. This is an actual event-retention choice, not the invalid last-affordable-command argument from the earlier pass.

## Paired independent comparison

Replay with `python3 evidence/pass03/reaction_review_probe.py`. The comparator loads the exact frozen old source and current source separately and supplies the same fixed-action effect and real own hand. It covers all24 Union Dispatches and six contract conditions,144paired fixtures total:

1. Material public response threat plus certified same payment: old behavior spends#1; protection spends#12 and retains#1.
2. No public protection: ordinary lowest adequate OC remains#1.
3. Different payment groups: no invented equivalence; ordinary selection remains#1.
4. Protected response is the only legal payment: it is spent rather than creating a pass.
5. An urgent current defense using the protected card: that action still proceeds.
6. Unsupported expiry urgency4 is downgraded to ordinary by public hand counts: ordinary payment protection still applies.

All144after-contract expectations pass. For the24 material/same-payment cases, held cancellation availability changes from0/24 to24/24. Every candidate still pays one real held card for the same one-fort result. These are not144independent board positions or games; no human win probability or optimality claim follows. Code/fixture fingerprints and every before/after result are retained in `reaction_comparison.json`.

The named position remains the constrained fragment documented in `pass03_critical_reaction.md`: Washington-Frederick is a published land connection, not a guessed Manassas river crossing; the Confederate LOC and unmodeled other forces/actions are external conditions. The comparison does not show that Cincinnati fort construction should outrank a superior immediate capital defense, or that an unseen opponent card will activate the threatened force. A Campaign may have additional moves. Retention preserves one genuine response permission; it does not guarantee the entire enemy turn fails.

## Concrete review correction: side-specific response window

The first validator combined an event's broad eligible sides with a substring search for `enemy`/`battle` in its window. That incorrectly allowed Union#28Franz Sigel as a protected response: its window label is `normal_union_or_battle_start_csa`, so the card is playable by both factions but has a **battle response only for the Confederacy**.

The actual supplied#28face was extracted without alteration and visually read in transient `tmp/pass03_reaction/28.png`. Union uses its normal reinforcement event; Confederate uses the battle-start modifier. This was reported to root, which added the specific response-side rejection. An independent call now rejects Union critical#28 with `This card has a battle response only for the Confederacy`. This confirms the correction without suggesting the validator derives all card conditions from the board.

## Effective-urgency consistency edge - corrected

A candidate with raw urgency4 is downgraded to ordinary urgency5 by `rank_key` when the bot/visible opponent hand counts do not support an expiring-phase override. The new deferral step initially checked only raw `c.urgency==5`. Therefore a now-ordinary same-action payment can still burn#1 if both options were tagged4 and the opponent has5remaining cards. The exact reproduction/source fingerprint is retained in `reaction_review_open_edge.json`.

Root corrected this with the shared `_effective_urgency` helper used by ranking and deferral. The sixth paired fixture independently confirms the correction across all24UnionDispatches. The initial observed failure remains in the raw edge receipt; the final source no longer exhibits it. This is a consistency correction in the accepted input contract, not evidence of an observed physical-game exploit.

## Limits and counterplay

Protecting a specific event by spending3OC can lose later activation/PC/transport flexibility. No broad proof says this is always superior. Do not protect a card for a hypothetical distant threat, a wrong naval/land window, an enemy-only event, or a function it cannot actually affect. Recompute protection after the position changes. Compulsory plays and better urgent actions remain first. No player-hand identities or future dice/deck order are inputs.

Source references: supplied actual card faces#1 and#28; GMT2024 rules4.21-4.25,5.72,6.81,6.86,11.22; original `data/event_policy.json` and `docs/DESIGN_SPECIFICATION.md`. No complete games or physical playtests were performed.

## Final verification fingerprint

Final reviewed `src/policy.py` SHA256: `3a6c08aae91f1cc1e38b248e498fd2e44dfb5e110d8589d779f16c6309fbd566`. The144paired cases pass on that exact source. Separate calls reject Union#28 while accepting its potential Confederate response-side category; actual board/timing eligibility remains external.
