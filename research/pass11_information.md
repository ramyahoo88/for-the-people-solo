# Pass11 independent information and adversarial-policy review

Reviewed the current pass10 production sources and actual PDF identities on 25 November 2026. Root retains production ownership; this reviewer changed only this report and `evidence/pass11/information_receipt.json`.

**Result:** no confirmed hidden-human-information requirement, illegal choice transfer, free resource, or deterministic-policy contradiction was found in the reviewed boundaries. This is a scoped negative result, not evidence of campaign strength. Seven conceptual adversarial positions were read against the instructions; no new game, executable fixture batch or physical playtest was conducted.

## Information boundary

Main rules §2 permits public position/past plays, actual bot hand and current Dispatch. Opponent identities and future Strategy draws are excluded. `src/policy.py` agrees at its interface: `PublicContext.own_hand` supplies actual bot identities; `opponent_cards_left` supplies a public count. `Candidate` carries externally certified effects/legality/prospects rather than a concealed enemy hand. `choose()` ranks supplied candidates and does not generate draws or enemy identities. That limits the claim: this is not an independent legality or information-flow audit of a future concealed-hand implementation.

The operator sees the bot's paper hand. Main §2 and current project limits disclose this explicitly. The helper supplies Dispatch draws and bookkeeping, not concealed strategic-hand management. No concealment claim should be added.

## Adversarial boundary readings

| Position | Required decision | Current instruction and outcome |
| --- | --- | --- |
| Same public enemy route/force/count, different concealed OC values | Decide light-package safety without inspecting enemy payment | Main §3 priority3 and FORCE §D use one ordinary activation from the public position, expressly without assuming the enemy actually holds its needed OC. Conservative policy is consistent across the hidden alternatives. |
| Same battle inputs, enemy may secretly hold Empty Haversacks | Do not preview a cancellation or claim unconditional success | Main ATTACK and FORCE §F label CRT tallies conditional. REACTIONS waits for an actual legal response and recalculates after it. A current certain-win certificate cannot ignore a required gun roll or genuinely uncertain effect. |
| Blind random discard happens to select #81 | Avoid selecting by hidden identity, then resolve actual Special trigger | RANDOM_HAND and rows25/27/119/125 select blind from the real nonempty hand and then independently test the Special discard. No preselection look is required. |
| Regular arriving identities exchanged within a blind pool | Keep destinations and first-commander designation independent of unrevealed ratings | Main §8 and FORCE §H require destination before draw, face-down placement and simultaneous reveal; no post-reveal choice of a better first arrival. This is static reinspection, not another claimed permutation experiment. |
| Two-play objective expires while routes fail or current hand no longer supports follow-through | Avoid stale lock, empty announcement or assumed future draw | Main §4 and FORCE §§A/C/E/F clear the commitment, require actual movement/conversion progress and resume current priorities. The same target may win a fresh search; that alone is not evidence of a cycle. |
| Event or retreat gives the human faction the choice | Do not let bot priorities choose the human loss/destination | Rows31/39/65/122, FORCED_RICHMOND and main forced-retreat rule preserve actual choice ownership. |
| Dispatch purposes fail but a useful held eligible event remains | Avoid useless discard or fabricated pass | Main §3.7 and all130 common fallback references include eligible events before permitted discard, preserving special-card restrictions. This rechecks the current pass09 clarification rather than claiming a newly discovered engine defect. |

## Predictability and administration limits

Fixed alphabetical ties and an exposed bot hand can be exploited by a skilled human. No particular forced illegal move or zero-progress cycle was demonstrated here. The two-play clock, renewed current priorities, meaningful-progress definition, event fallback and immediate defeat overrides reduce obvious lock conditions. They do not establish strong campaign resistance, exhaustive search or a calibrated difficulty. Dispatch attack thresholds remain original decision preferences and grant no SP, actions, movement or SW.

Some event routines specify their own local tie preferences, followed by the current main/Dispatch ties. This review did not treat that deliberate more-specific instruction as a new contradiction. The `global_guards` data wording is not itself rendered in the event guide/helper; a future editorial cleanup may make its shorthand more explicit, but no changed production choice is demonstrated here.

## Evidence and release implication

`evidence/pass11/information_receipt.json` retains the seven boundaries, interface review, exact hashes of reviewed main/force/reaction/event/policy sources and actual rules/guide PDFs, and zero executed fixtures/games. No production correction is requested from this review. Retain the existing limits on open bot hand, external legality certification, all130 effects not executed, absent physical/browser testing and absent campaign calibration.
