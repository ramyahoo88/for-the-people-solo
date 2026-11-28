# Pass03 - protecting a concrete held response

## Conclusion

There is a **confirmed spending behavior and a written-policy tension**, not a proven game-winning exploit or a violation of the original game's rules. With the same ordinary legal Union fort placement payable by either held card, the present ranker spends1OC Empty Haversacks before3OC Cabinet Intrigue even when the former is marked useful/reserved. This follows the general lowest-adequate-OC rule, but loses the specific response which the event guide tells the bot to reserve against a material public threat.

The previous last-affordable-command objection remains invalid:3OC can also pay a1-cost command. This investigation concerns a **particular event's response permission**, which a spare higher-OC card cannot duplicate. Do not present the two arguments as interchangeable.

## Source checks

The provided actual card#1 face (`images/1.png`) was extracted without alteration to transient `tmp/pass03_reaction/1.png` and visually read. It has1OC, Union affiliation, an interrupt cancelling a Confederate force activation, and an alternative normal-turn attrition option. Rule4.25 governs the interrupt sequence, charges the held card, and preserves the next ordinary round; naval moves need an explicit permitted interrupt. This case uses an ordinary LAND activation, never infers naval permission.

Current original event guidance for#1 says to reserve it for an eligible Confederate activation threatening a capital, resource or Army LOC, or an attack the bot would avoid. Its fallback also says an event may be used asOC when unavailable, unhelpful **or reserved**. Main specification section6 ranks lowest adequate OC before event retention. That leaves the reserve instruction weak/ambiguous when a higher-OC spare is available. The behavior is legal human card use; improving it is an original bot strategy choice.

For the equal-effect comparison use **fort construction**, not an assumed equal PC play: rule6.86 expressly permits a Union fort on1,2or3OC at a supplied friendly-controlled legal site. A3OC PC play can have additional placements, so calling it the same effect as1OC without further qualification would hide a tradeoff. An ordinary voluntary discard is also not the reproduced failure: the current discard comparator already prefers the expendable enemy event in the simple #1/#12 case.

## Frozen constructed fragment

See `evidence/pass03/reaction_fixture.json`. It is1863 with an eligible Confederate Lee-led4-infantry Army at Confederate-controlled Frederick, Maryland; Washington is still the Union capital with an ungarrisoned Union fort and no mobile Union defender. The public Washington-Frederick land connection appears in the 2024 extensive example. This is not a guessed direct Manassas-Washington crossing;6.63's Potomac restrictions are respected. A real LOC to the Confederate force is an explicit external legality condition of the fragment, not reconstructed from the module coordinates.

Cincinnati is supplied, Union controlled, fort-free and otherwise eligible, with a Union fort counter available. The bot holds exactly#1 Empty Haversacks and#12 Cabinet Intrigue (3OC, Confederate event), after earlier normal hand expenditure. Human remaining-card count2 is public; human card identities and future play are absent.

The comparison freezes an already-selected legal Cincinnati fort action. Both cards produce that same fort. It **does not** claim this ordinary fort is the best whole-board action, that no superior immediate capital defense exists, or that the enemy actually holds or will play a qualifying activation. If the enemy next makes the specified legal ordinary Frederick-to-Washington activation, retained#1 can cancel it at the printed activation window; a spent#1 cannot. If allowed to complete, that land entry encounters an ungarrisoned fort rather than an invented CRT battle and can displace the capital under5.72/6.81/11.22.

## Reproduction and measured result

`python3 evidence/pass03/reaction_probe.py`

Inputs were saved before the ranking run. The script gives the same two legal FORT candidates to each of the24 Union Dispatches, with#1 useful/reserved. It uses the actual current policy and actual hand, not a proposed replacement selector. **All24 choose#1**, leaving zero of24 cases with that held cancellation available. Every case spends one real card and builds one real fort. This is an exhaustive small comparator fixture, not24 independent board positions, simulated games, empirical frequencies or a strength estimate. Source/fixture hashes and every selection are retained in `reaction_baseline.json`.

The independent facts established are card-specific response availability and the present card comparator. The hypothetical enemy continuation is a conditional probe. A faithful broader candidate provider might already classify a different immediate defense as urgent, in which case that defense should precede the ordinary fort. Nothing here overrides that priority.

## Smallest bounded policy improvement

Before selecting the payment card for an ordinary action, mark a **specific actual held response** as protected only when all are true:

1. Its physical conditions permit it against a currently credible public next-activation threat; no human hand identity or future die is consulted.
2. The threatened result is material: capital loss, Army destruction/surrender, immediate defeat, or a named essential supply/river objective, not every possible skirmish.
3. Another actual held card can perform the **selected action** legally. Compare the same effect, or account for any extra effect of the larger OC.
4. Spending the protected card now is not required by a compulsory rule or a higher-priority immediate win/defense.

Among otherwise equal selected-action payments, prefer an unprotected card before ordinary lowest-OC economy. Keep ordinary lowest-adequate-OC ordering when the public threat is absent, the card window is wrong, there is no replacement payment, or the alleged reserve is merely speculative. Do not add free responses or replace a spent card.

An explicit caller-supplied `critical_response_ids` contract could represent this in the partial harness, but that field alone would not derive eligibility from a full map. Validate that IDs are in the real hand and retain the actual board/window authority. Paper play can set the card aside visibly instead of requiring a new counter.

## Required counterchecks

- No threat or only an ineligible naval move: ordinary low-OC payment remains.
- Cavalry threat cannot create the claimed infantry PC/capital effect: do not mark protection on the wrong premise.
- Human may choose another action or lack the required card; this policy is conservative insurance, not foreknowledge.
- A Campaign has distinct additional moves, so cancelling one activation does not guarantee the whole Campaign fails.
- A decisive normal-turn use or compulsory play takes priority over holding the response.
- If the protected card is the only legal payment, retention cannot produce an invented pass.
- Saving1OC by spending3OC loses flexibility for future3-cost commands,3-SP movement or3-PC opportunities. Test that real opportunity cost; do not call protection universally optimal.

No full game, complete legal-route generator, bot win-rate study or physical playtest was performed.
