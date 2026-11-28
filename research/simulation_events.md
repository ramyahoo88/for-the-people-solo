# Simulation milestone: event effects and explicit coverage

This begins executable event resolution for a future complete-game simulator. It does not play a complete game or certify campaign win rates. The engine stops on unsupported cards or branches instead of silently converting them to OC or ignoring their effects.

## Implemented contract

`src/simulation/events.py` consumes the actor's actual card identities and a public state mapping compatible with `WorldState.public_view(side)`. It returns an immutable `EffectPlan` describing ordinary SW or naval-track effects. It checks normal Strategy phase, the actual faction to act, card ownership, eligible event faction, explicit naval alternatives and stale touched-state inputs. Preparation and application return copied data; they do not consume a card, advance a round, grant movement, draw a replacement or decide victory. The integrating turn driver must authorize mandatory timing and commit the real card disposition together with these effects.

Twenty-seven card identities have all normal event-effect branches prepared. Five identities are explicitly partial: #2 only direct SW, #26/#123 only their Union SW branch, and #116/#129 only certified reductions above zero. Ninety-eight remain blocked. The complete 130-row registry is `data/simulation/event_coverage.json`; its statuses mean effect-builder coverage, not complete game legality/execution coverage.

The complete-effect identities are 12,18,32,45,48,49,50,52,62,63,64,67,68,69,70,71,72,77,90,91,97,98,108,110,120,127,128. Actual supplied faces of all32 prepared/partial identities were visually read, including the two alternatives missing from abbreviated XML #69/#71. No full commercial event text or image is included in these new deliverables.

## Correct rules boundaries

Ordinary SW uses the existing checked12.4 arithmetic: direction changes add2 to a gain or3 to a loss, zero leaves direction unchanged, and an intermediate negative value is not automatically declared a completed game ending. #45 uses the actual blockade value. #120 depends on which side plays the event. Event-only removal is separate from ordinary discard and is returned explicitly to the card driver.

Section10.53 caps blockade at5, or4 after Foreign Intervention, and at zero below. Section6.41's net amphibious battle-category cap is not imposed on the stored amphibious program value. No unsupported upper track limit is invented. The exact zero-boundary reduction behavior of #116/#129 is deliberately blocked rather than silently treated as a newly verified legal ruling.

#116 prepares an unresolved d6 requirement. The event choice cannot supply a die result. `resolve_event_roll` accepts the actual1–6 roll only after event selection, applies the printed greater-than comparison and records it. The plan cannot be applied while randomness remains unresolved. Randomness sourcing/seeding remains the game driver's responsibility.

## Source review

[GMT2024 rules](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), SHA256 `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`, provides core4.21–4.27,6.41,10.53 and12.4. The current official Fall1861 example supplies the Brazil93−→98+ witness. All130 source event descriptions and original policy rows were examined to classify unmet execution requirements, rather than marking an empty generic handler executable. The declared actual physical-card baseline still governs play and complete2024 physical-art parity remains unverified.

A primary-source web lookup on25November2026 corroborated6.41's distinction between stored program level and net combat category; no separate absolute track ceiling was located. This lookup is not claimed to settle a missing lower-boundary reduction ruling. Source originals and temporary face contact sheets stay outside the development package.

## Meaningful checks performed

`python3 tests/simulation/test_events.py` passes17 tests. They cover the publisher's Brazil numeric witness, Cabinet Intrigue and Stop the War direction changes, no premature victory/clamping, #120 faction branches, Food Shortage at zero/three, Foreign Intervention blockade cap, both actual naval-program choices, stored amphibious level beyond the net battle-category cap, blocked alternative/event propagation, enemy OC no-event behavior (including Confederate Red River OC), real-hand/public-view consistency and phase ownership, hidden opponent identities, atomic stale-plan failure and deferred #116 die resolution.

No SP/PC/fort-placement/removal, movement, naval route, Campaign, general/cavalry consequence, Special Event or interrupt executor is implemented here. In particular #61 is blocked because its additional coastal-fort effect cannot be dropped while implementing only its blockade increase; #130 is blocked because its exact replacement draw must remain real. These omissions are complete-game blockers, not harmless simplifications.

Reproduce the registry with `python3 -m src.simulation.events`. The coverage file binds its source inputs and implementation hashes. These are17 component tests and zero full games; they are not presented as simulated campaign wins.
