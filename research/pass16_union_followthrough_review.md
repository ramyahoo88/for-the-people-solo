# Pass16 independent Union follow-through review

**Actual USA006/index26 is accepted within this bounded review.** The checker passes56card-specific source/accounting checks and reproduces the full recorded receipt and exact immutable poststate on one clone. Sources stayed unchanged. This is the same recorded card, not another sample, broad unit suite or game.

## Actual legality and payment

The supplied actual101face was visually read and matches member SHA256 `0852fec58ec407ffdb377d6a5cd511441bc313a97e0519fbd0fe236fb1e2d1f3`. Its value is3OC and its event is Confederate. USA spends it solely as an OC; no Strategic Concentration event or general activation occurs.

Official2024 rules4.1F/11.3A-C permit these three ordered placements for the actual3OC. Wheeling and Parkersburg each contain one Union infantry; Grafton contains five. Each starts with a CSA PC, without enemy SP/general, hostile fort or other unresolved capture consequence. Washington remains the Union capital, so the11.3B capital-capture prohibition does not apply.

Fresh initial queries prove all three infantry forces supplied. Wheeling/Parkersburg use actual8.2Union-naval-controlled port sources; Grafton independently traces through Uniontown to Pittsburgh. The real ordered receipt rechecks supply after each flip and uses newly friendly Parkersburg as Grafton's shorter final source. No circular initial supply or coastal-OOS exemption is assumed.

| Effect | Verified result |
|---|---|
| Targets | Wheeling→Parkersburg→Grafton, exactly once each |
| Payment | One actual101OC3 leaves USA hand for ordinary discard |
| Board | Only those three PC fields change CSA→USA; all SPs, generals, Armies and other spaces remain unchanged |
| Hands | USA4→3; CSA4→4; no replacement, removal or reshuffle |
| Normal accounting | USA1→2, CSA stays1; strategy round2→3; CSA next |
| Commitment | USA's live one-play WV objective expires to0/none with one actual normal tick |
| State/SW | Four USA WVPCs including Charleston; state-control flag remainsCSA; both SW103(+) unchanged |

Under12.1.3–12.1.4, the four-space position matters at the later Political Control Phase. This normal political action does not award WV, its nominal five-point value, a fortune adjustment or an automatic victory. Future enemy action can still break the threshold; the one-SP vulnerability is unchanged.

## Dispatch and replay boundary

Immutable after025 still contains prior USA-04. The next required normal preparation reveals USA-12 once and matches actual prehash `27218f0828ea2cbda4040a94a1813a63a1c4d2ff96f358091ae43235706e99ab` and own-public hash `33ea739ec11dc461557ea3e89b456a31a40a302602a69fddb353fc2dbf8a587f`. Repeating that preparation is idempotent. The political effect itself draws no Dispatch, Strategy card, die or blind identity. No following CSA Dispatch preparation or CSA006 choice is inspected.

The isolated replay reproduces the full journal receipt, including the live sequential LOC evidence, and exact immutable026 posthash `e33da569f1c029eddc3f55edb9c563aa6b26165134a58c397d45b6eed81adca2`. All read inputs remain byte-identical; the pilot and prior passes were not mutated.

## Scope and provenance

Run `python3 evidence/pass16/union_followthrough_check.py`. The accepted result is `evidence/pass16/union_followthrough_actual.json`. Its56checks are bounded contracts for this one actual transition, not56games or new all-project test methods.

The reviewer authored response/Campaign code and related framework checks, but did **not** author `political_action.py` or the USA006 actor choice. Primary expected legality comes from the official rule text and supplied card face. Replay still uses the same engine/runtime; no complete policy/alternative search, independent rules engine, full Summer/scenario, strength or physical-play acceptance is claimed. CSA006 and all later choices remain outside this review.
