# Simulation state and turn sequencing — first implementation

This begins the requested complete-game simulation process. It is not a completed simulator or a played game. Current evidence remains **zero complete games**. Full action generation, map/LOC legality, all event/battle effects, reinforcement cohorts, political adjudication and campaign following-through still require integration and validation.

## Implemented contract

`src/simulation/state.py` supplies `WorldState`, `SpaceState`, `StrategyDeck`, `RulesBlocked`, `new_1861_state(seed, scenario="1861")` and the explicit blind-arrival helpers. `src/simulation/turns.py` supplies `TurnDriver`, `CardAuthorization`, `EffectReceipt`, `hand_size`, `reinforcement_schedule` and the qualifying-Union-battle hook for Emancipation.

The initial state includes all244 supplied space identities and the exact section2 infantry, commanders, Army, forts, capitals, PC overrides, SW and naval tracks:19 Union infantry/13 Confederate infantry, eight starting named generals, Army of the Potomac under McDowell in Washington, one Union/three Confederate fort counters on map, and actual remaining12/6-counter pools. Original Confederate states begin CSA-controlled; the three Border States are neutral. Geography/component fields retain supplied metadata provenance; unknown resource attributes remain unknown and no complete current-physical-art equivalence is asserted.

The130 Strategy identities occupy exactly one of draw pile, actual faction hands, discard, removal or active resolution. RNG state and card zones serialize privately for exact resume. The deal follows the correct2024 section3.2 schedule: **4/5/6/7**, not4/6/7. Its reproducibility convention alternates Union-first cards during each deal; this convention is declared and grants neither side extra cards. Exhaustion and requested next-turn reshuffles combine only unheld/unremoved/unresolving cards. Implemented Specials are removed; unimplemented Special OC/forced discard marks the appropriate next-turn reshuffle. Union14 requiredOC is the printed removal exception; Confederate14 ordinaryOC discards normally. Qualified forced-Special discard blocks until its actual event handler is available.

A normal card play waits for initiative, its actual faction and all pending resolution. Confederate-first initiative commits an actual held Campaign asEC. Ordinary interrupts spend their real card while retaining the responder's subsequent normal round when it still holds one. The normal actor alternates or continues when the opposing hand is empty. The explicitly modeled#130 response replacement draws exactly once and adds no normal play. Every non-discard action needs an implemented effect callback; unknown effects leave the original state and RNG unchanged. This layer does not certify routes or full event timing merely because an upstream caller supplies an authorization.

The reinforcement schedule skips all first-turn arrivals, includes A/B/C on turn2 and B/C only on turn3, with Union before Confederate in each step and both general placements before simultaneous reveal. All unregistered required phase handlers block. Arrival pools must be supplied as separately audited current cohorts; the51 module faces are not mistaken for one eligible pool. Destination, source LOC and leaderless-Army priority are committed before blind identity selection. Pools, face-down Army/general references and future RNG are redacted from policy views. Cavalry formation consumes an actual existing infantrySP only at simultaneous reveal, preserving totalSP. The designated first regular arrival commands a leaderless Army; a later higher-P arrival does not become commander for free. This does not implement the real dated cohort schedule by itself.

The stable-state invariants reject duplicated cards, inconsistent general/Army/cavalry location links, zero-SP Armies, excess general density, stranded inactive generals without a fort, negative infantry, simultaneous opposing infantry and lost/duplicated fort counters. Actual cavalry counts asSP for an Army's survival. Atomic clones protect the authoritative state when an effect/phase cannot resolve.

A bare `game_over=True` is insufficient. The terminal result must identify winner/rule/checkpoint/reason and match an implemented source predicate. The1861 final predicate is accepted only at the completed Fall1861 end checkpoint; simultaneous qualifying conditions block for the recorded ruling ambiguity. The Campaign17.21 predicate checks its actual SW and timing, including a reached zero and late-war thresholds.17.22/17.3 terminal state claims remain blocked here pending actual resource/state/phase adjudication, even when separate pure numerical helpers exist. These tests validate supplied terminal positions, not complete preceding game histories; the runner must independently require a fully played and supported game before counting any result.

## Hidden information

`state.public_view(side)` emits that faction's actual hand and a public opposing hand count, visible board/known generals, public played/removed cards and pool counts. It excludes opposing hand identities, future draw order, all seeds/RNG states, private audit logs and hidden arrival identities across spaces, Army commanders/subordinates, cavalry links and pools. Only the requesting faction's private objective memory is included. Tests swap the concealed opposing hand and future order while holding public information constant and receive identical decision inputs.

## Validation performed

Run:

```sh
python3 -m unittest discover -s tests/simulation -p 'test_state_turns.py' -v
```

**35 tests passed** in the current implementation. These are source-grounded setup/card/phase contracts, not35 games. They cover exact initial state, correct hand and arrival schedules, seeded normal dealing and JSON resume, card uniqueness/exhaustion, actual Campaign initiative commitment, failed-effect rollback, unequal-hand sequencing, the official3.32 Quaker Guns payment/next-round example, printed#130 replacement bookkeeping, Special timing/disposition and while-held triggers, Red River's removal exception, blind placement/reveal and cavalrySP conservation, hidden-view invariance, missing phase failure and valid/invalid terminal checkpoints.

Two independent reviewer findings were repaired before this state report: zero-SP Army markers had initially been accepted, and a mismatched Army-to-space record had not been rejected. Regression tests now reject both and accept the separate case of a surviving cavalrySP. Root also identified the bare terminal flag gap; the structured source-predicate contract and atomic negative/positive terminal tests address it. An independent follow-up caught my excessive upper-SP check: aggregate space infantry may exceed15 under5.11/5.24 while an Army takes at most15 and excess remains. That upper location cap was removed and a16-SP stationary/excess positive control added; the actual activation cap remains a required movement-handler check. None of these findings was used to justify fabricated complete-game counts.

Primary source: [GMT2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), sections2,3,4.2–4.4,5.21/5.29/5.34,10.6,13.2 and17.21. Local source digest remains4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4. Some tests deliberately supply constructed hand/cohort/effect fixtures to isolate these sequencing contracts; no entire prior deal, map move, actual arrival cohort or complete event resolution is implied by those fixtures.

## Required next work

Connect a verified map and actual legal-action generator to the decision policy, apply full actions/events with response/Campaign component accounting, implement legal supply/naval control and all mandatory phase effects, and independently review complete setup-to-ending traces. Only then can seeded complete games, win/loss/draw rates and competitive-strength studies begin. Scalar infantry counts here do not alone track distinctSP reuse within a Campaign; an explicit activation-component ledger remains required. None of the paper/player outputs is changed by this simulation foundation.

## Source hashes

- `src/simulation/state.py`: `425ca7d89ea945438ea726660fc80b5863c0d062d08ed39617a4304bb3623a88`
- `src/simulation/turns.py`: `9a77a4902efecb211957281825b7ba1464f754801baa1df71257d001ab938d75`
- `tests/simulation/test_state_turns.py`: `7b0f62d4566f41a233d2131e78e09f9f60adbad6e673b04a0d5407cc9cb29f0b`


## Subsequent state-control history integration

The next implementation adds explicit `border_first_control` for Missouri, Kentucky and West Virginia, initially allneutral. It is public historical information. Old serialized states with neutral Border States migrate safely; an already-controlled Border State with missing first-control history blocks rather than inferring the past from its current owner. Union-first permanence and CSA-first/laterUnion status are distinct. The separate `simulation_state_control.md` documents this stage. The35 state/card tests were rerun after this field integration and allpassed; no complete game is claimed.


A subsequent cross-handler review added the central normal-play guard for a Campaign already at knownConfederateSWzero before a fresh card. It blocks until the actual victory checkpoint is resolved instead of trusting every upstream OC/event handler to remember the ending. It does not auto-score transient mid-resolution values or apply Campaign conditions to the1861 short scenario. At that stage the added atomic regression brought the state/card suite to32 passing tests; the later objective-clock checks are recorded below.


The independent controller audit found that stored objectives had not yet been connected to normal-card completion. The driver now decrements a live two-play clock exactly once per completed normal card, including a forced normal play or outerCampaign, and clears the target when it expires before a third normal play. Responses, submoves and Dispatch preparation do not advance it. Already-cleared objectives stay clear. Three paired counter tests plus the forcedlast81OC extension preserve the earlier contracts and bring the current suite to35 passing tests. These fixtures validate bookkeeping, not a previously unimplementedCampaign/response decision engine.
