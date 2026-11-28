# Pass 23: bounded Strategy Board #93 naval execution

The normal paid naval adapter now admits Union #93 as EC with zero running-the-guns and amphibious admiral bonus. This is the small ordinary movement branch demonstrated by infantry with no general or one regular general. It reuses the existing route, source organization, response, battle, payment, discard and clock implementation. It does not establish that every possible #93 force form or every naval card is implemented.

## Authority and scope

The original face `tmp/pass22_USA009_naval_audit/093.png` was visually inspected. It identifies Union 2 OC Strategy Board and permits one naval move with up to three SP plus one general. It has no starred removal and no running-the-guns, assault or admiral modifier. Image SHA-256: `282dcba1003565ca9c55208c3fe165d77c9644497c95e4224d3415cbac2798b5`.

Production changes are confined to `src/simulation/naval_actions.py`: add #93 to the supported normal Union naval EC set, restrict the existing +2 bonus to #57/#58, and update two docstrings. The shared movement/effect code was not altered. The normal #93 OC path still fails its actual Union 3 OC requirement because #93 is 2 OC. Wrong-side and unheld-card checks, maximum force, one-general identity and Army commander/second-in-command protection remain active. Farragut and uninspected Strategy Board faces remain gated. Army-sized special movement and mixed infantry/cavalry command remain their existing distinct unresolved branches. No event registry, event coverage or global readiness flag was changed.

This work began only after root reported the coherent 46-action checkpoint and actual unchanged-source action-47 halt retained. This report does not inspect or advance that pilot. Every fixture here starts from a separately constructed state and deliberately declares its test dice; no pilot state, hidden hand or future pilot RNG is an input.

## Regression evidence

There are five new unittest methods, with related boundary cases grouped inside them rather than counted as additional methods.

| Method | Material behavior checked |
| --- | --- |
| `test_operator_path_assault_pays_93_and_actual_two_dice_casualty` | Real `RulesServices.execute` naval proposal, three unled Washington infantry to empty coastal Fort Fisher. Dice 1/1 produce Small 4/2, one actual Union casualty and two survivors. No PC or SW change, no admiral bonus, one ordinary discard, one own normal/objective clock, and no replacement draw. Held #112 remains unplayed because this EC is not its printed 3 OC target. |
| `test_running_guns_keeps_93_ordinary_and_57_58_actual_bonus` | The same gun die 2 fails with #93 and succeeds with each of #57/#58. #93 succeeds on unmodified 4; an actual torpedo makes that 4 fail. Successful arrival still invokes the real Nashville interceptor; its declared failed die is included in the exact consumed RNG state. |
| `test_one_optional_general_and_actual_source_force_guards` | Butler can accompany one infantry to Annapolis; over-capacity force, wrong source general, Army commander and required second-in-command cannot depart. Rejections preserve the actual fixture hash. |
| `test_actual_payment_side_and_other_event_boundaries` | Wrong faction, unheld #93, Union #93 OC, Farragut EC and uninspected #94 EC stay rejected without state change. |
| `test_real_battle_response_is_paid_and_missing_response_rolls_back` | The real response policy pays CSA #28 as a battle response and applies its +2 event DRM while only the Union normal clock advances. Missing response integration rejects #93 and rolls back card/state/RNG. |

The final five methods were run against `evidence/pass23/naval93_actions_before.py`, an exact preserved copy of the old production module, injected only into that subprocess. Result: five methods, zero assertion failures, six expected errors, all at `naval_event` in the original EC allowlist. The extra errors are the three #93 gun subcases inside one method. Both old admiral subcases and the rejection-boundary method passed. The same source was also tested directly before the production patch; both raw prefail logs are retained.

The first postpatch five-method run exposed a fixture assertion comparing tuple and list representations of an unchanged Dispatch RNG snapshot after state serialization. The test now compares equivalent JSON, following the repository's existing convention. That failed run is retained as `evidence/pass23/naval93_targeted_initial_output.txt`; no production behavior was changed to address it.

The final targeted command was:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest tests.simulation.test_strategy_board_naval tests.simulation.test_naval_actions tests.simulation.test_campaign_naval tests.simulation.test_naval tests.simulation.test_response_policy -v
```

Result: **87 methods passed**. This is a targeted run, not a full-suite claim. The prior 715-method baseline was reported by root; adding these five predicts 720 for root's later broad check, whose actual result is owned separately.

## Reproduction and frozen files

`PYTHONDONTWRITEBYTECODE=1 python evidence/pass23/naval93_engine_verify.py` reconstructs the controlled operator witness and emits its structured receipt. It confirms exactly two battle dice, Small 4/2, one Union casualty, two infantry at Fort Fisher, two left at Washington, unchanged PC/SW, ordinary #93 discard and no #112 payment. An inherited +2 would change this witness's defense category to zero and spare the Union casualty for defender die 1; the retained casualty assertion therefore distinguishes the actual ordinary event from an admiral event.

| File | SHA-256 |
| --- | --- |
| Preserved old naval module | `10a151a71e00d5b3cc2724a0cbf92c278a70b9e8c038ed02f0a43a34ab698125` |
| Frozen current `src/simulation/naval_actions.py` | `a18b476522d658f13b5033a2c1d2f4dd08b9d1aab836775c313de043f1eca179` |
| Frozen new `tests/simulation/test_strategy_board_naval.py` | `a749d56bed2604e5708a92eedce54c9bfb32ffa1739c067c5708b0dc3727a1ee` |

Own retained evidence:

- `evidence/pass23/naval93_actions_before.py`
- `evidence/pass23/naval93_source.diff`
- `evidence/pass23/naval93_prefail_output.txt`
- `evidence/pass23/naval93_prefail_final_output.txt`
- `evidence/pass23/naval93_targeted_initial_output.txt`
- `evidence/pass23/naval93_targeted_output.txt`
- `evidence/pass23/naval93_engine_verify.py`
- `evidence/pass23/naval93_engine_receipt.json`

The production and new-test hashes were frozen and reported before root's broad check or actual action-47 retry. This author did not modify the pilot state, package, legacy receipt verifiers or any other source/test file.
