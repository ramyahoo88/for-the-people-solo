# Independent simulation-event review

Status: **pass within the32-identity event-builder and real-driver integration scope**. The corrected source passes14 strict independent tests and13 separate source-free component tests. The initial independent suite ran13 tests:12 passed and the already-known Campaign immediate-terminal witness failed. Its exact pre-change result and hashes are preserved in `evidence/simulation/event_review_before_checkpoint.json`; one additional exact-one-die check was added before the final run. This is not a complete-game or strength verdict.

## Actual source scope

I independently viewed all32 currently prepared/partial identities from the supplied module's actual card faces, in four eight-card montages. The original commercial images remain only in `tmp/simulation_event_review/` and are excluded from the development package. The source ZIP SHA is `a0ce1251e7858f48f68e2274ddb1a508a2557f77540681946d64e21fc3455224`; official2024 rules SHA is `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`.

Viewed identities:2,12,18,26,32,45,48,49,50,52,62,63,64,67,68,69,70,71,72,77,90,91,97,98,108,110,116,120,123,127,128,129. Fixed SW magnitudes, actor/affected factions, explicit naval alternatives and actual discard/removal text match the builders. The inventory remains27 complete **effect builders**, five partial identities and98 blocked; this is not130-card execution coverage or proof of full-game play.

Official12.4 ordinary fortune arithmetic,6.41 raw amphibious track versus final battle-DRM cap,10.53 blockade bounds and17.21 actual Campaign timing were independently read. Full physical2024 component equivalence is still not certified.

## Independent numerical and integration work

The independent assertion script uses a literal numeric/faction/removal table derived from the viewed faces, not the implementation's exported constants. It covers30 fixed-SW/card-direction combinations, both-sided120, zero-value Food Shortage without invented fortune, blockade caps/floor, each69/71 alternative separately, raw amphibious-track growth, blocked partial branches, and all six deferred116 die outcomes with strict greater-than comparison. Unknown choices, unsupported branches and premature die input refuse execution.

A controlled real four-card hand per faction executes eight **scripted normal events**, with save/restore after play3. USA uses67/68/45/26; CSA uses116/128/129/120. Both complete paths reproduce exactly, preserve infantry, account for all130 Strategy identities, consume no replacement, and finish with empty hands at the required capital-replacement phase. Five cards are removed and three discarded; the undealt pile remains122. The known SW directions give USA96−/CSA95−. The following unimplemented phase blocks. This is a complete Strategy segment under a declared scripted event sequence, not a complete turn/game or bot-selected strategy sample.

Mandatory Emancipation precedence rejects a competing ordinary event before mutation. The public view reveals own hand/public opponent count, while excluding the opponent's identities, future draw order and dice/general RNG states. A deliberately injected failure after116 has drawn inside the work clone restores board, card zones, log and RNG. The added one-die check binds the committed116 result and RNG state to exactly one independent draw; deterministic events consume none.

## Known pre-change checkpoint witness

At adapter hash `c2b320c43958f231a6d4f19da92ee7c6c2007850711d66c52f7c1d0d4d5b6bed`, a controlled Campaign position with CSA SW1− and a real held Union18 resolves the actual−2 effect to CSA−1 but leaves `game_over:false`. Section17.21 requires the Campaign to end at that effect, with the real card paid/discarded and remaining normal plays stopped. The same numerical state in the1861 scenario must not silently import Campaign victory timing before its actual13.2 ending. This gap was already identified by root before this review; the independent failure is confirmation, not a new discovery.

The production owner corrected the checkpoint in adapter SHA `d3c850d4febe1bc02893a04eb1054340576984cc187e3e98acb74caa095ba05b`. Independent postfix now passes: the Campaign event pays/discards18, records genuine17.21/after_effect/USA, ends with no next actor and refuses another card. The paired1861 event remains nonterminal for later13.2 scoring. A pre-existing unadjudicated Campaign CSA≤0 position now blocks another event before payment. Header/docstring and receipt explicitly describe this narrow checkpoint rather than claiming a complete victory engine. No production source was edited by this reviewer.

## Reproduction and limits

`python3 evidence/simulation/event_review_assertions.py` passes14 strict tests, including fixed original ZIP/PDF digest guards and the32 actual face-byte/disposition checks. `--components-only` passes13 tests, excluding only that commercial-source test and writing `event_review_components.json` separately from `event_review_receipt.json`. The source ZIP/PDF are required for strict mode; they are not packaged. Component mode does not claim to repeat visual source inspection. Both receipts bind the exact tested event/adapter/state/turn/victory/metadata sources. The preserved original failure is not overwritten by either mode.

No movement/battle, SP/PC-placement event, response, Special Event or Campaign activation implementation is certified here. No complete game, win rate, adversarial policy strength or physical playtest is added. The new eight-play sequence is a controlled event-integration test, not a replacement for end-to-end full-game validation.
