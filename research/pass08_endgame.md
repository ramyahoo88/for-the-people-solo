# Pass08: compulsory end-phase defeat certificates, both factions

## Confirmed checklist gap and scope

The main turn-priority header says prevent immediate defeat, but its detailed priority3 predicate names only public enemy forces forcing an automatic win or taking the capital on their next normal activation. This omits a direct instruction to check an already-known compulsory phase loss before spending the last real card. An expert can reasonably read the broad heading to cover it already; therefore this is a consequential checklist/caller-classification gap, not a demonstrated illegal game action or an autonomous-policy code defect.

The original paragraph and its hash are retained from the prior durableZIP in `endgame_baseline_excerpt.json`. The fixed-data policy harness intentionally consumes externally classified candidates. Existing `urgency=2` and `leaves_immediate_defeat` fields handle the correct certificate without production-code changes. It does not infer a full phase or victory from these fixture values.

## Source-grounded position A: Union Fall1864 threshold

It is the last normal bot play of Fall1864 Campaign, Union57(+), Confederate80(+), actualUnionhand120 only, humanpubliccardcount0. Emancipation is already in force. Both capitals remain in place; no compulsory card, occupation/resource/state/three-PC/Mississippi SW effect is pending. All relevant subsequent attrition is SW-neutral. Richmond remains an intact Confederate resource and Charleston an open blockade port, so17.22 is false. These are external full-board constraints, not a complete importable save or reconstructed reachability history.

Missouri remains unconverted: Union PCs StLouis/JeffersonCity, Confederate PCs NewMadrid/SpringfieldMO. StJoseph is neutral, empty, fort-free. Under11.3, using actual120as1OC can legally place one UnionPC there, but three totalUnionPCs remain below Missouri's seven-PC conversion threshold and give no SW this phase. That is useful ordinary political progress.

Actual120UnionEC adds1SW. Its face was freshly displayed. Compare the exact official effects:

| Use | After card | PoliticalStep3 | Result at actual checkpoint |
| --- | --- | --- | --- |
| OCpolitical | USA57(+),CSA80(+) | USA49(-),CSA72(-) | Confederate wins at Fall1864 turn end |
| UnionEC | USA58(+),CSA80(+) | USA50(-),CSA72(-) | No automatic win under supplied facts |

Both mandatory five-point Fall penalties apply; each plus-to-minus fortune adds a real three-point loss. Fifty is safe from the Fall condition; the rule requires **less than** fifty. The later attrition/end-turn sequence is still performed where no earlier ending occurs. No early strategic-round victory is invented.

## Source-grounded position B: Confederate War Guilt

Use the same declared late-phase conditions, with Union80(+), Confederate5(-), actualConfederatehand32only and publichumanhandcount0. ActualDixieLand32has3OC and its normal event adds3ConfederateSW; the face was freshly displayed. The three neutralMOspaces StJoseph/LexingtonMO/KansasCity are legal OCplacements. They take CSA's two existing PCs to five, still below seven, without phase SW.

| Use | After card | PoliticalStep3 | Result |
| --- | --- | --- | --- |
| OCpolitical | CSA5(-) | USA72(-),CSA0(-) | Union wins at end of Step3; later phases ignored |
| 32EC | CSA10(+) after real +3/+2fortune | USA72(-),CSA2(-) after real -5/-3fortune | No automatic win under supplied facts |

This is a zero-SW checkpoint loss with no enemy activation needed. It is not enough to search only for a nearby enemy Army/capital attack.

## Executed paired classification probe

`python3 scripts/pass08_endgame_probe.py` runs two supplied useful alternatives through actual `policy.choose`: the real card as neutral-MO OC and the same actual card as its own eligible SW event. It loops all24Dispatches per faction and four declared conditions, giving192paired decisions.

-48 certified last-card terminal cases: baseline ordinary classification rescues9/24Union and6/24CSA; explicit existing emergency certificate rescues24/24each (15/48→48/48total).
-Summer controls remove both Fall penalties; above-threshold controls useUnion58(+) orCSA6(-), where the OC already survives. They receive no new emergency tag and preserve the original choice.
-The not-certified control deliberately leaves even a numerically losing Fall input ordinary. This demonstrates the harness's external-caller obligation; it is not a claim that the production code independently recognizes every endgame.

The bad baseline is the narrow paragraph reading, not a measured frequency among human operators. All48corrected terminal choices select the real held EC; no extra card, SW, SP, activation or hidden information is added. No confidence interval or human win rate follows from48Dispatch variants of these two positions.

## Timing boundaries checked

Source17.21 distinguishes CSAzero during a Political step from the Confederate less-than50Fall1864 condition and greater-than-twice ratio, which apply at their stated turn-end checkpoints. Equality at50and at exactlytwice does not satisfy the corresponding Confederate condition. Source17.22 requires every resource destroyed **and** every blockade-runner port closed; occupation alone is not assumed to destroy a resource or close every remaining port. The current paper phase instructions already tell the operator to stop at applicable Political checkpoints; no additional confirmed step-order violation was found in this review.

FinalSpring1865 adjusted-state victory depends on full state ownership and the actual cancellation rules in17.3. No general score oracle or claim of all late-game state/port legality is supplied by this local probe.

## Smallest correction

Explicitly include already-known compulsory phase-checkpoint defeat in the priority3/caller checklist when the actual remaining hand, public count and known legal phase effects establish the threat before another bot opportunity. Compare legal rescue plays using their real effects/checkpoints. Do not move a victory check earlier, assume an unheld future card, inspect human identities, or call a merely favorable future battle a certain rescue. The existing policy input tags suffice; a new full phase engine is not required for this paper clarification.

Sources: GMT2024 rules3.42,11.3,12.1.3–12.1.4,12.4,12.9,17.21–17.3 (retained officialPDF); actualsupplied32and120faces; factualspace/cardmetadata. Fullcampaigns0, physicaltests0, browsertests0; no rootproduction files changed by this reviewer.

## Postfix root correction review

The updated mainpriority3 now explicitly covers a certain automatic loss from known compulsory effects at the actual checkpoint before another bot decision, names the last-held-card/opponent-empty example, and preserves actual timing and uncertainty. Quickreference andhelperchecklist align. This fixes the explicit caller checklist gap without claiming the policy code now generates phases. Manual semantic conditions and exact current sourcehashes are in `endgame_postfix_review.json`; the192pairedprobe remains the separate executable evidence. No additional originalgame resource or hiddenhand input is introduced.
