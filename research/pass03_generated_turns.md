# Policy-generated restricted Spring 1861 pilots

This is the first pilot in this project where `policy.choose` actually selects both factions' complete sequence of normal Strategy plays. It is not a replay of the official example's chosen moves. It is also not a complete legal-action generator, a campaign, a representative strength sample, or a human win-rate estimate.

## Frozen inputs and execution history

The plan was written before the pilot execution: `evidence/pass03/generated_plan.json`. Both seats use the true Spring 1861 setup, four real Strategy cards each, normal Union initiative, and no reinforcement phase. Fixed seeds are 32001 and 32002; the Confederate Dispatch seed is the corresponding seed plus100000. Hands are the legal printed-example deal: Union29/43/44/68 and Confederate12/42/50/91. Both seats consume only their own actual cards.

The parent added an independent critical-response/payment-group policy feature while this generator was being built. The original plan hashes, earlier exploratory output and amendment are retained. Final runs use the parent's frozen current policy in fresh processes; the script checks that its imported policy source hash remains unchanged during each execution. Inputs/seeds were not changed after seeing the exploratory outcomes. These remain development fixtures, not fresh holdout validation.

## Declared candidate coverage

- Both factions can spend ordinary OC on legal neutral eastern Kentucky or West Virginia spaces, one deterministic packed proposal per state/card. These are border-state placements under11.3; no adjacency permission is invented. The movement/command/fort/attack alternatives available in the full game are omitted.
- Union29 and44 place/flip eligible PCs under their printed conditions. A fixed-quantity proposal is generated only when its full count of distinct legal destinations exists.
- Union43 can add its actual one infantry to Kansas City, and68 can increase the blockade by one.
- Confederate91/12/50 supply their actual SW events, and42 supplies its actual up-to-three enemy-KY-PC removal plus required own-KY-PC removal.
- One voluntary Division move is available: one infantry from Columbus, Ohio, to Wheeling, West Virginia, along the published Summer example's subroute, only while Wheeling is neutral or Union controlled and no enemy force occupies it. It is charged to an actual OC with sufficient capacity.
- No Missouri political proposals are offered to either faction; western Kentucky Columbus/Paducah are excluded from political targets. This preserves the initial Missouri supply chain and the existing west-Kentucky-to-south supply conditions. These are candidate-provider restrictions, not new game rules or general bot restrictions.

Supply is externally grounded for this limited fixture: starting LOCs are preserved; a new Kansas City unit has the printed example's untouched neutral/friendly Missouri chain; Wheeling traces directly toward the northern Ohio network. The script is not a general LOC/river graph oracle. No enemy interception into the declared Division subroute is supplied by the frozen position; these hands contain no eligible movement interrupt. Other maps, card deals or force moves require a new legality/supply audit.

The provider receives own hand plus public board and current Dispatch. A wrapper deliberately redacts the opponent's identities; every decision regenerates candidates after replacing the other hand identities while retaining its public count, and asserts identical candidates. The controller receives `opponent_cards_left`, not opponent cards or future deck order. Complete private hands in the final JSON are retrospective reproduction evidence, not controller input.

## Actual generated choices

### Seed 32001

| Play | Faction | Real card | Use | Purpose | Target |
| --- | --- | ---: | --- | --- | --- |
| 1 | USA | 43 | OC | MANEUVER | West Virginia |
| 2 | CSA | 50 | OC | POLITICS | Kentucky |
| 3 | USA | 44 | EC | POLITICS | West Virginia |
| 4 | CSA | 91 | OC | POLITICS | Kentucky |
| 5 | USA | 29 | EC | POLITICS | West Virginia |
| 6 | CSA | 12 | EC | EVENT | Strategic Will |
| 7 | USA | 68 | OC | POLITICS | Kentucky |
| 8 | CSA | 42 | OC | POLITICS | West Virginia |

All eight normal plays are selected by the current policy. Useful candidate counts: [17, 11, 10, 8, 7, 5, 2, 3]. No decision is forced by supplying a sole useful action.

End of turn: Union 18 SP, Confederate 12 SP; Union SW 104(+), Confederate SW 100(+). West Virginia converts to Union control; Kentucky does not convert. Both hands are empty. The next game turn would be Summer 1861.

### Seed 32002

| Play | Faction | Real card | Use | Purpose | Target |
| --- | --- | ---: | --- | --- | --- |
| 1 | USA | 29 | EC | POLITICS | West Virginia |
| 2 | CSA | 12 | EC | EVENT | Strategic Will |
| 3 | USA | 44 | EC | POLITICS | West Virginia |
| 4 | CSA | 50 | OC | POLITICS | Kentucky |
| 5 | USA | 43 | OC | POLITICS | Kentucky |
| 6 | CSA | 42 | EC | POLITICS | Kentucky |
| 7 | USA | 68 | OC | POLITICS | Kentucky |
| 8 | CSA | 91 | OC | POLITICS | West Virginia |

All eight normal plays are selected by the current policy. Useful candidate counts: [17, 11, 12, 8, 6, 6, 3, 3]. No decision is forced by supplying a sole useful action.

End of turn: Union 18 SP, Confederate 12 SP; Union SW 104(+), Confederate SW 100(+). West Virginia converts to Union control; Kentucky does not convert. Both hands are empty. The next game turn would be Summer 1861.

## Accounting, repetition and interpretation

Each pilot has38 passing checks, including actual held-card use, nonnegative infantry, SP conservation before/after ordinary attrition, empty hands after eight plays, unique Strategy-card plays, normal130-card deck conservation, and the public-input boundary. All decisions retain the complete candidate set, effect proposals, selection diagnostics, exact before/after public states, remaining hands for audit, and active-objective state. Each full record is generated twice in the same fresh invocation and the canonical JSON bytes must match.

Political Control step1 applies the in-supply infantry placements for the fixture, step2 checks West Virginia4/Kentucky7 thresholds and the actual initial-control SW awards, step3 has no Fall/Emancipation effect in Spring1861. Attrition then costs the unchanged Washington Army one infantry and the unchanged Manassas force one infantry. Neither state control nor card events award an invented bot bonus. The turn does not end the campaign; no reshuffle trigger appears in these hands.

Visible policy behavior differs across seeds: one pilot moves the Columbus infantry and later completes West Virginia; the other uses Kentucky Anarchy as a real denial event after Union political placements. Those differences show the generator is executing current Dispatch/hand/board decisions rather than a prescribed final sequence. They do not establish coherent optimal play.

Both pilots giving Union West Virginia is not evidence of faction balance. The candidate provider omits important Confederate military counterplay, Union naval development choices beyond the actual blockade card, command/fort options and other legal political targets. Candidate coverage and whole-operation supply/response fidelity must expand before using this harness for strategic outcome comparisons. No full campaigns or physical playtests were performed.

## Reproduce

`python3 scripts/pass03_generated_turns.py`

Current executable/source hashes, canonical repetition hashes and results are in `evidence/pass03/generated_receipt.json`; first exploratory records remain named `generated_exploratory_*`. The main source rule references are GMT2024 setup2/printed page11, worked example1.3/pages5-8, OC/EC4, Division5.41-5.42, PC11.1/11.3, Border States12.1.3-12.1.4, attrition9.1-9.2 and SW12.4. Actual card-face metadata is crosschecked against the user-supplied module and the pre-existing130-card inventory.

## Final guard-only source refresh

Root archived the original cf4ec0c source/receipts/turnrecords in `evidence/pass03/generated_pre_guard_review/` and recorded a later plan amendment for the #28 faction guard and effective-urgency consistency correction. A fresh process reran the same inspected development seeds on policy3a6c08aae91f1cc1e38b248e498fd2e44dfb5e110d8589d779f16c6309fbd566. Both complete turnJSON records are byte-identical to the archived records; source/plan hashes in the receipt now identify the executed current source. This is reproducibility after a guard correction, not a fresh holdout or confirmation experiment.

Python research Dispatch seeds use Python RNG; the optional HTML helper uses its own recorded JavaScript RNG. The numeric pilot seeds are not an app-save reproduction format. Use the exact recorded DispatchIDs or run the Python script; no cross-runtime seeded-deck identity is claimed.
