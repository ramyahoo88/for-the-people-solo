# Pass06 independent response, Campaign and stopping review

## Scope

Read current REACTIONS, FORCE_PROCEDURE stopping screen and relevant main specification against retained GMT2024 rules4.25,4.31–4.32,5.81–5.83,7.21–7.25,7.31–7.44,7.61–7.74. Source PDF SHA2564cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4. This is a focused rule/procedure audit; no full-map or campaign claim. The actual supplied card130 face was independently displayed and read during this pass; commercial image remains temporary and is not a deliverable.

## R06-R1 — replacement-draw exception omitted from response hand procedure

**Confirmed internal instruction contradiction.** REACTIONS's payment paragraph says every response spends its actual card and then categorically says “Do not draw a replacement.” Actual card130, Union Siege Guns, explicitly orders a Strategy-card draw and permanent removal when played as its battle event. The publisher card list306–309 and the already-correct event-policy row130 agree. The generic response instruction can cause an operator to finish with one fewer card than the human rules grant, reducing the bot's subsequent normal opportunities. Global actual-card precedence does not make the contradictory local instruction useful.

**Bounded reproduction:** the Union is at a legal battle-start window with an actual Confederate fort present and holds130. It legally plays130, cancels the actual Confederate fort DRM for that battle, removes130 and draws exactly one real Strategy card. If its hand had130plus12 before that response, the response alone leaves12plus the drawn real card: two cards, not one. The identities here illustrate accounting; the bot does not select or inspect a future card before drawing it. By comparison ordinary response1 spends1 with no replacement, so an otherwise two-card hand falls to one. Neither response itself consumes the next normal Strategy round; actual remaining cards and turn order govern that round.

**Smallest fix:** qualify the generic sentence: no replacement unless the actual card explicitly requires one; resolve130's printed replacement exactly once. Do not generalize130's permission to other response cards or draw an additional Strategy card merely because a Dispatch appears. Keep card130's existing guide/cleanup instruction unchanged.

`evidence/pass06/response_review_cases.json` records declarative rule-derived expected accounting. These are manual fixture specifications, not event-engine outputs.

## Checked boundaries without a confirmed new defect

- Campaign activations resolve fully in sequence, with actual components distinct; an interrupted/cancelled activation still consumes those components. One naval move maximum, or all activations for the actual specialArmy naval move.
- One ordinary interception attempt per enemy move, including failed attempts; reset per Campaign activation. Whole legal force moves with actual fort/capacity/organizational exceptions. Ordinary interception itself spends no Strategy card.
- Successful interception forbids retreat-before-battle; a failed interception may precede a legal retreat attempt. Failed retreat immediately causes battle and cannot be followed by a late interception. Successful retreat does not itself consume an unused interception chance.
- Prebattle retreat7.24 destinations differ from forced postbattle7.61. Actual postbattle priorities precede bot ties; victorious-player destination choice applies only at priorities5/6. Naval exception remains subject to real7.62.
- Ordinary victorious attacker Army/Corps continuation requires at least2:1 initial strength. Eliminated formal defender7.33 branch requires no fort; a defending general ends movement, while the no-general branch needs strictly greater than2:1 for continuation. Divisions/cavalry and naval exceptions remain distinct.
- Modified battle roll10+ requires actual7.7 review, including ratio/OOS exemptions, random eligible leader choice and7.74 stopping when the activeCorps or Army commander dies. The conditional combat module explicitly omits these effects; a trace must add them rather than infer them from the battle winner.

## Military trace review

Pending worker output at the time of the initial source review. Any later review is appended below with its exact source/record hashes and limits.

## Postfix accounting review

Root qualified the payment paragraph with the actual-card draw exception, names130, says exactly once, preserves its removal and explicitly adds no activation/Dispatch draw. That fixes the confirmed local contradiction without inventing replacement draws for ordinary responses. `research/pass06_response_review_assertions.py` has two passing manuscript/data regression methods checking the corrected paragraph and the existing authoritative130metadata/guide. These are static contracts, not execution of a response effect engine. The two manual hand ledgers remain expected specifications, not simulated plays.

## Independent military map crosscheck

The immutable supplied map was freshly extracted and cropped during this review. The direct Clarksville–Nashville connection is a **black railroad with perpendicular ticks**, visibly distinct from the blue Cumberland River below it. Nashville–Murfreesboro is likewise a direct rail connection. GMT2024's5.26 example explicitly moves an Army BowlingGreen→Clarksville→Nashville, agreeing with the inspected image. A temporary river-only hypothesis raised during coordination is rejected by this detail inspection; no route amendment should be inferred from it. `response_review_map.json` retains source image hash/crop coordinates and the exact bounded observations. No commercial crop is shipped as a deliverable, and no complete map graph is claimed.

## Final military-activation review

Reviewed the amended executed trace, plan and script. The final constructed Union Army has6infantry, Grant, Sherman, Thomas and one already-present elite marker. Actual displayed counter faces give offensive3+3+2; the chosen elite contributes1, for9. Johnston's actual defensive2 plus successful interception2 gives4. The Army-versus-nonArmy branch uses two subordinates; no Army-versus-Army cavalry penalty applies. Whole JohnstonCorps4intercepts on fixed1, with no Strategy-card expenditure and no prebattle retreat after success.

Independently read the rendered2024p34 CRT. At attackerDRM9, all six attacker faces yield modified10+ and medium3*. At defenderDRM4, its faces yield attacker losses1,1,2,3,3,3. Nashville is an undestroyed ResourceSpace, so the asterisk cannot win ties:18of36conditional capture outcomes, matching the amended forecast. The earlier27claim omitted that protection; the failed hypothesis is explicitly retained, not counted as a valid outcome. This forecast excludes leader/elite consequences and is not complete-operation success.

For fixedbattle1/1, modified10/5 causes Union1 and Confederate3SP loss. Union5occupiesNashville; Johnston1retreats to the stipulated sole friendly/supplied priority1destinationMurfreesboro. Its alternate supplied route avoids UnionoccupiedNashville. No retreat-PC extra loss applies. Actual7.7 checks are required on both sides (neither supplied6:4force qualifies for a ratio/OOS exemption). Fixedcasualty4/4kills neither; no random general selection is required. Grant is protected as Armycommander with subordinates. The elite is retained because Union suffered only1actualSP loss.

Prebattle6is less than twice4, so the victorious Army must stop despite five nominal movement spaces remaining. It cannot spend a conversion point after that stop. Nashville PC remainsCSA and its resource remains undestroyed, with noSW gain/loss in this medium battle. Card15is actually held, a1OC enemy event, spent only asOC; Union retains12/68, with no replacement draw. Only the ordinary interception opportunity was used; the human Confederate response is legal but not claimed optimal or bot-selected.

Five independent trace methods pass in `pass06_response_review_trace_assertions.py`: frozen record/source identity, manually derived protected-resource forecast, fixed CRT/SP ledger, real hand/interception accounting, and leader/elite/forced-stop/no-conversion accounting. Two separate static response-rule methods also pass. An initial assertion expected29checks while the worker finalized a30thcheck; the assertion was refreshed to the final frozen30record before passing. This was review-version drift, not a game-rule defect.

No confirmed rule violation remains in this reviewed fixed activation. This does not validate a complete turn, broad military candidate provider, arbitrary retreat/LOC generation, CSA response optimality or campaign strength. The source-stipulated outer supply chains and unique retreat set remain manual inputs; no full-map graph exists. Displayed Grant/Sherman/Thomas/JJohnston faces and the actual rail detail support the inspected local inputs. No physical or browser play occurred.

The elite commitment also follows the stated voluntary policy: without itsDRM the protected-resource forecast is17/36 (one attacker face at modified9inflicts2*, the other five inflict3*); with it18/36 reaches the press gate. This is a one-pair conditional difference, not measured campaign strength.
