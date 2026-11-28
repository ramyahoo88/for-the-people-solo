# Complete-game simulation development

Complete-game validation has started. **The current engine cannot yet play a complete game, and there are no campaign win rates.** The printed paper bots and helper remain unchanged by this engine work.

## Actual results

| Measure | Completed |
| --- | ---: |
| Full bot-played1861 scenarios | 0 |
| Full campaign games | 0 |
| Seeded bot-match initializations | 2; both stop before the first board action |
| Scripted rule-engine turns | 1 unique Spring1861 turn |
| Purposeful human-policy matchup games | 0 |
| Physical playtests | 0 |

The two saved starts use Python seeds1 and2. They create the whole starting position, deal the real cards, resolve forced default initiative when appropriate and reveal the actual normal Dispatch. They stop at missing full legal-action generation. An unsupported run has no winner, is not a draw or loss, and does not enter a completed-game win-rate denominator.

The separate Spring kernel smoke uses actual seed1 hands and a declared human script of seven legal ordinary discards and Union#64's event. It completes eight normal plays and the six end-turn phases using the real supply resolver. Infantry ends18Union/12Confederate, SW103+/100+, deck122/discard8/removed0. It then stops at the required Summer reinforcement handler. This validates engine integration. It is **not an A House Divided policy game or a complete scenario**.

## Implemented foundation and remaining limits

| System | Current support | Remaining complete-game dependency |
| --- | --- | --- |
| Physical state |244spaces; exact starting pieces, caps, PC, tracks; blind arrivals and Army/general consistency | Actual arrival cohorts and every operation's consequences |
| Strategy cards | One130-card deck; normal4/5/6/7hands; payment, removal, responses, printed replacement bookkeeping | All relevant card effects and timing windows |
| Bot deck | Real24-card faction decks, setup response, one normal reveal, inclusive two-play objective clock | Actual target/force/action generation and full opponent policies |
| Hidden information | Own-hand/public-policy views; private exact replay state; future orders and RNG excluded from decisions | Continued audit when new decision functions are added |
| Map |244nodes,432source records/391endpoint pairs; independent land/coastal transcription reviews | River-pressure/ocean network, full movement restrictions,2024physical-art parity |
| Normal events |27identities with complete ordinary SW/naval-track effect branches;5partial;98blocked | Movement, placement, interruption, Campaign and Special executors |
| Supply | Live positive LOC proofs, explicit unknown results; guarded coastal sources | Complete naval-control/rivers/negative-proof coverage and purpose-specific rail/strategic routes |
| PC and phase effects | Target-only normal OCPC, occupation fixed point, resource/coastal effects, weariness and attrition components | Unsupported captures/casualties, capital replacement and other explicitly blocked branches |
| State control | Fourteen state tables, Border-first history, irreversible conversions, recurring penalties, Shenandoah and conditional Mississippi | Full resource/port/naval predicates and every required context |
| Victory | Source-derived scenario/Campaign predicates and supported real checkpoints | Integrated complete-game histories;17.22/17.3world adjudication; unresolved simultaneous13.2conditions |
| Military actions | Certificate-bound unopposed ordinary Division executor; conditional CRT evaluator | Full action generation, Army/Corps/cavalry/naval execution, battles, responses, retreats and leader consequences |
| Reinforcements | Correct phase schedule and identity-preserving state interfaces | Actual infantry/blockade arrivals and strategic movement |

The Division executor supports only its documented point-to-point unopposed land branch: real1–3infantry and OC payment, five spaces or seven on entirely friendly rail, actual dated connections and directional blue-bar rules. It requires an explicit state/route-bound passage certificate and empty opposing hand; it does not manufacture an interception/response policy. No intermediate drops, pickups, battle/capture, capital entry or unsupported organizational consequence is skipped. A bar-specific naval oracle receives the exact edge and endpoint; whole-port control alone cannot settle Dover's different river sides.

The normal PC executor intentionally supports only its documented exact-OPS target list. Smaller subsets, certain capture consequences and a mid-operation automatic ending stop explicitly. These limits must be removed or faithfully resolved when encountered before a full game can count.

The current positive-only supply code does not turn an unproved route into an out-of-supply conclusion. Its ordinary LOC is also not evidence that Washington meets the separate eastern reinforcement rail test, or that a strategic transfer is legal.

## Reproduce

From this extracted project directory:

```
python3 scripts/simulate.py --readiness
python3 scripts/simulate.py --scenario 1861 --seeds 1 2
python3 -m unittest discover -s tests/simulation -v
python3 scripts/verify_simulation.py
```

These use the packaged factual data and Python standard library for the simulation layer. Full printable verification uses the existing PDF build dependencies recorded elsewhere. Private attempt snapshots contain both hands and RNG solely for reproducibility; never supply them to a decision policy. Engine Python seeds and salted streams differ from JavaScript helper seeds.

`evidence/simulation/verification.json` records the fresh accepted checks. Reports and independent failures/postfix evidence are in `research/simulation_*` and `evidence/simulation/`. The original supplied commercial module remains unmodified and outside this ZIP. Source-free check modes retain earlier actual-face/map inspection without pretending to reopen the commercial originals.

## Next acceptance gate

Implement faithful legal candidate generation and the remaining military/response/arrival executors. Complete one1861 scenario under the actual paper-bot choices, audit every state transition and ending, then run a debugging sample and fresh confirmation seeds against multiple purposeful opponents. The study plan is explicitly **planned, not run** in `data/simulation/study_plan.json`.

Report attempted/completed/aborted runs together. Even a completed subset's proportions cannot establish unconditional win rates while missing rules selectively abort other games. Difficulty continues to use decisions, never bonus cards, SP, movement, actions or SW.
