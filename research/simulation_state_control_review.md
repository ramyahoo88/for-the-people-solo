# Independent state-control and Mississippi phase review

**Pass within the explicit phase-position/predicate contract.** Thirteen independent numeric/full-WorldState tests pass at `state_control.py` SHA `a683d9fb545304378e8f384a38536765c5df8e41df05f5b9afdb91058380b780`. No complete game or scenario history is certified.

## Source scope

I read2024 sections12.1.1–12.1.4,12.4,12.8,8.43,4.42 and17.3. I rendered and visually read original printed page39, including the two distinct table columns and Virginia's footnote, rather than treating extracted column order as authoritative. The14 state threshold/SW rows and exact24 Mississippi ports match the implementation. The actual Foreign Intervention82 face was separately viewed: its effects concern blockade, reinforcements and Union SW; it does not cancel the12.8 Mississippi bonus.

Official rules SHA: `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`. Commercial page/card images remain only under `tmp/` and are excluded from the development package. Re-running the assertion script repeats numerical/component checks, not this historical visual source inspection.

## Concrete independent witnesses

| Boundary | Independent expected result and observation |
| --- | --- |
| First Border control, each faction and all three states | Six cases award only the winning faction's real state value, with ordinary direction bonus where owed. Both control and first-control history are recorded; SP count is unchanged. |
| First-control marker removal/fill | Enemy SP and forts retain protected PC. A friendly cavalry-occupied space has enemy PC removed but receives no automatic friendly PC because it is not empty. Optional empty-space fill is performed by this implementation's fixed policy; it is not described as a new mandatory game permission. |
| CSA-first Missouri later converted by Union | USA100−→112+, CSA100+→87−; untouched enemy PCs remain because there is no second first-control fill. The first-controller remainsCSA even when current control becomesUSA. Subsequent CSA PC recovery does not revert the state or repeat the bonus. |
| Original Confederate Texas | Actual Marshall destruction plus supplied closed-port condition permits conversion: CSA100+→90−, Union remains100−. It charges only the Confederate state loss, then never repeats/reverts. |
| Unknown or contradictory conditions | Unknown required port status, invalid predicate return and a resources-clear claim contradicting an actual live Marshall all abort the entire cloned step. A simultaneously proposed WV bonus is rolled back too. |
| Two original Union states with three CSA PCs each | USA100+→87− and CSA100−→112+; a later supplied phase repeats to77−/122+. Union-first Kentucky remains excluded from this recurring12.1.2 penalty. No reinforcement SP is removed early in this phase. |
| Shenandoah weighting | Two Union valley PCs count4, two starting Union-controlled Virginia spaces count2 and seven ordinary PCs count7, totaling13. Mere Union cavalry at the third CSA-controlled valley space contributes0. Giving that valley space an actual Union PC contributes2 and crosses the threshold; real Richmond destruction and closed-port predicate remain required. |
| Mississippi, with Foreign Intervention active | Unknown actual naval control blocks; certified true gives Union100−→112+ exactly once, with no CSA loss. A later Confederate fort does not revoke or re-award the bonus. |
| Naval weapons | Hunley or torpedo alone do not deny the bonus; an actual ironclad does. No unimplemented naval-pressure computation is inferred from those tests. |
| Border save history | Legacy neutral history migrates to unknown/None. A controlled legacy Border without first-controller history blocks. ExplicitCSA-first/currentUSA remains distinct fromUSA-first/currentUSA in the public view. |
| Same-step SW with later Fall guilt | With CSA104+, a real+5 and−10 prefer98+ in Summer or Fall without EP. With the actual EP Fall tail owed, the chosen step ends96− and later guilt gives91−; the implementation does not choose only by an intermediate total. |
| Actual step2 victory checkpoint | In a supplied Campaign phase, CSA9+ losing Texas7 plus ordinary fortune3 becomes−1. TurnDriver records17.21 at political_state, stops before weariness and refuses another phase. |

## Author-found guard correction before acceptance

During this review the author independently identified that a supplied `resources_clear=True` could overrule a visibly undestroyed Marshall/Richmond resource. The author patched that contradiction to block, and repaired positive fixtures to mark actual prior destruction instead of using a boolean-only fiction. I did not claim to discover or execute the pre-patch failure. The independent final suite verifies the exact contradiction and rollback against the corrected source. Cavalry-presence fixtures use a constructed Spring1864 Campaign phase, avoiding an assumption that a future Union cavalry general was already available in1861; no prior general-arrival history is claimed. No production file was changed by this reviewer.

## Border history and17.3 limit

The new `border_first_control` field is necessary because current ownership alone cannot establish final cancellation eligibility. A CSA-first Border later captured by Union remains excluded from17.3's Union-first Border category. The independent script also checks the existing scalar final-score helper at ten controlled states with either one qualifying cancellation or none, producing the expected different winner. This is a **scalar/history witness**, not a claim that WorldState automatically derives and executes the full17.3 endgame.

Original Confederate state conversions are irreversible. Border states have no Confederate resource centers or Blockade Runner Ports in the declared component profile, so their CSA-first conversion's resource/port conditions are vacuous; it does not silently waive a printed original-state resource requirement.

## Reproduction, dependencies and verdict

Run `python3 evidence/simulation/state_control_review_assertions.py`. All13 tests pass. `evidence/simulation/state_control_review_receipt.json` binds the exact tested state/control/phase/turn/victory sources, source-version references, counts and limits. It needs only packaged code/metadata; the original visual source audit is retained separately in this report and its declared source hash.

Resource/port/Mississippi callbacks still require actual certified facts. A tri-state unknown cannot be turned into a score, and a known surviving resource or fort/ironclad cannot be overridden to manufacture a gain. These assertions do not themselves implement all LOC, naval-pressure, port or history generation. Controlled phase inputs, arbitrary stated starting SW and illustrative prior destruction are not full legal campaign histories. No physical playtest, calibrated strength, completed campaign or win-rate evidence was added.
