# One complete Spring1861 kernel turn — strict plumbing smoke

One declared kernel integration fixture now reaches the end of Spring1861 through eight actual normal Strategy plays and every actual turn phase. It then stops at the first required unsupported Summer reinforcement phase. This is **not A House Divided bot play, a purposeful opponent, a complete scenario, a full game or a competitive-strength sample**. Complete games remain **zero**.

## Actual script and resources

The real130-card deck is shuffled using Python seed1 and dealt through the actual4-card initial hand procedure. No hand is stacked or extra card supplied. The resulting hands are Union35/66/64/58 and Confederate17/16/98/61. There is no Special, UnionRedRiver or ConfederateCampaign in these hands. The Confederacy therefore cannot use a Campaign to claim first play under3.31; Union goes first.

The human-script fixture predeclares the following legal choices. It is deliberately noncompetitive and is not presented as either faction's paper bot policy. Ordinary voluntary discards are permitted under4.23 even when stronger plays exist. No Dispatch is drawn because both roles are human-script fixtures; this does not bypass a bot Dispatch requirement while claiming bot play.

| Normal play | Side | Actual card | Use |
| --- | --- | --- | --- |
| 1 | Union | 35 Elite Units | Discard |
| 2 | Confederate | 17 CSA Purchasing Agents | Discard |
| 3 | Union | 66 Wilson’s Creek | Discard |
| 4 | Confederate | 16 Grierson’s Raid | Discard |
| 5 | Union | 64 USS Kearsage Sinks CSS Alabama | Real event |
| 6 | Confederate | 98 Cape Hatteras Operations | Discard |
| 7 | Union | 58 Admiral Porter | Discard |
| 8 | Confederate | 61 Ship Island / Key West | Discard |

Card64 is executed by the supported normal-event adapter, not a placeholder. Its actual+1UnionSW with the negative-to-positive fortune change gives100(−)→103(+). Its actual disposition is discard. The other discarded cards trigger none of their events. Every payment comes from the actual actor's hand. Both hands end empty;122 cards remain undealt and all8 played identities are in discard. No card is permanently removed, no replacement is drawn, no hidden opposing identity drives a choice and no future Strategy order is inspected by a decision policy. There are four normal plays per side and eight total.

## Actual phase integration

The driver then completes capital presence, occupied-space political control, state-control/Mississippi step2, Spring weariness, attrition and the real turn-end decision. Existing capitals need no relocation. Existing infantry control yields no new PC/resource/fort effect. Neither side reaches a Border State threshold; a real Confederate fort provides a Mississippi-denial witness, so no missing naval oracle is guessed false. Spring produces noFall weariness or guilt.

Attrition uses a fresh live `SupplyResolver` against the actual sourced graph. The material5-SP Washington force has a positive actual path **WashingtonDC→Annapolis**, a friendly sea-facing port supply source. The receipt records the real edge/source evidence and explicitly records that coastal OOS immunity was not used as LOC. Washington loses one normalSP and remains at4. Manassas3 loses one normalSP and remains at2; forage cannot add a loss at that new size, so no unproved supply claim is necessary. All smaller positions retain their infantry. No all-in-supply mask, invented negative result or waived material lookup is used.

The final Spring state has **18Union infantry,12Confederate infantry, UnionSW103(+), ConfederateSW100(+)**. Other than the actual one-SP Washington and Manassas losses, the initial infantry placement is unchanged. Capitals, fort counters and state control retain their actual state.

The strict turn-end handler is limited to actualSpring1861. The1861 scenario ends only afterFall; the supplied currentSW also meets no Campaign automatic condition, and a known undestroyed resource disproves the all-resources-destroyed condition. This is actual source-based ongoing-turn adjudication, not an empty certified handler. The real driver advances to turn2 `reinforcement_A_USA`. Attempting that mandatory phase raises a phase-driver blocker and leaves the authoritative state unchanged. No Summer reinforcement, arrival identity, normal Strategy hand or additional turn is invented.

## Evidence and reproduction

Run:

```sh
python3 -m unittest discover -s tests/simulation -p 'test_turn_integration.py' -v
```

**One integration test passes**, including exact hand/payment/phase/SP/SW/card-zone assertions, the actual Washington supply witness, the unchanged next-phase blocker and a second byte-equivalent repetition. The repeat is a reproducibility check of the same fixture, not a second independent playtest.

`evidence/simulation/turn_integration.json` retains the script, every real normal-play receipt, all six phase receipts, source hashes, exact final values and the required next blocker. `turn_integration_state.json` is a full private resumable engine state, including future deck/RNG; those fields must never be passed to bot policy inputs. The completed fixture count is one kernel turn, zero bot turns, zero complete games and zero full campaigns.

Primary source: [GMT2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), sections2,3,4.21–4.23,8,9,12,13.2 and17.2; actual declared card64 conditions. The supplied2014-map metadata and current physical-component-parity limits remain explicit. The test does not certify all map routes or the event effects it deliberately discards.

## What this establishes

This proves that the implemented game kernel can connect actual initial setup/deal, legal ordinary card disposition, one supported real event, alternation, all current turn phases, live material supply, attrition, turn advancement and fail-closed continuation in one coherent trace. It does not show the paper bots choosing a game, establish strategic competence or justify a win rate. The next real implementation barrier is Summer reinforcement; actual A House Divided play also requires complete legal candidate generation and the remaining movement/event/response systems.

## Initial successful-run hashes

The immutable `_initial` receipts retain this first successful run. Ordinary verification may refresh the current receipts with later code hashes without relabeling this historical snapshot.

- `tests/simulation/test_turn_integration.py`: `b81d406eeb4e6d587691d6cff8d20404993ef772a0f4fe2db2a1ff2a510137dc`
- `evidence/simulation/turn_integration_initial.json`: `1231e21973c1f909257c0b6c6b1225c77961defec08e8d24db6fa869b6ddfb28`
- `evidence/simulation/turn_integration_state_initial.json`: `6723649834170093650c9dc53085ad46870eead87da4432ad66ac211de079542`
