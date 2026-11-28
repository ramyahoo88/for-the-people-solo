# For the People: A House Divided

Unofficial solo opponent project for Mark Herman's **For the People** (GMT Games).

The design goal is two card-driven opponents, Union and Confederate, operating on the physical game with the same cards, activation costs, movement rules, combat tables, resources, restrictions and victory conditions as a human. Bot cards choose decisions; they never grant actions or alter the game rules.

Current status: initial development, version 0.1.0. This is not a released or fully validated opponent. Read `CHECKPOINT.json`, `CONTINUATION.md`, and the evidence inventory before making claims about completeness or strength.

## Use the current packet

Open `output/For_the_People_Print_and_Play.pdf` for the start sheet, printable rules, both faction decks, quick reference, battle aid and event guide in one bookmarked file. Print only the faction and references you need. Individual PDFs remain alongside it. Open `output/For_the_People_Dispatch_Helper.html` for optional Dispatch draws, event-reference lookup, objective notes and a manual two-play counter; keep the actual Strategy cards and board at the table. Old helper saves retain their objective note with an unknown clock until explicitly started.

## Complete-game validation

Read `SIMULATION_STATUS.md` for the developing engine and actual evidence. There are **zero completed games or win rates**. Separate faction operators completed Spring and Summer1861: eighteen normal plays and46accepted records so far, including two medium land battles, a blind hand discard, both complete end-turn sequences, and an actual interrupted Fall Campaign. Fall is still in progress. This continues seed1 and is not another sample or an unattended simulation. Full autonomous policy construction remains incomplete. Earlier automatic starts and the scripted kernel turn keep their narrower scope.

## Design commitments

- Play either side. Start with the full campaign and the 1861 scenario; expand only after the rules baseline is stable.
- Use the real Strategy deck and normal hands. No bonus SP, free movement, VP, SW, events, or advance knowledge of the player's cards.
- Keep the opponent's choices reproducible from public position, its own hand, bot deck state and explicit tie-breaks.
- Prefer a coherent plan over unrelated random moves. Require a legal route, an affordable card and adequate force before committing to a plan.
- Retain faction character: Union logistics, political control, naval pressure and simultaneous fronts; Confederate defense, concentration, counterstrokes and threats to Union Strategic Will.
- Provide printable bot decks, a rulebook and quick references. A deterministic optional companion may handle card draws, concealed hands and bookkeeping; its role is not a search engine or a substitute for the physical game.
- Separate verified rules tests, targeted decision experiments and hypothetical strength. Do not call a reduced model a full game or a bot win rate a human win rate.

## Source precedence

The user supplied `For_the_People_3.5.vmod.zip`, a VASSAL module including older 2014 rules and a 2014 map. GMT's official 2024 rules are the provisional baseline. The edition comparison must explicitly identify card, map and optional-rule differences before promising compatibility. Original commercial artwork and complete official rulebooks are not included in this project package.

## Project layout

- `docs/`: player-facing rules, reference and design specification.
- `data/`: original bot decks and non-artwork source metadata.
- `src/`: deterministic decision and helper code.
- `tests/`: rules and policy checks.
- `evidence/`: run ledgers, reproducibility receipts and reports.
- `research/`: source inventory, rules concordance and independent reviews.
- `scripts/`: extraction, building, testing and packaging.
- `output/`: printable and optional HTML deliverables.

Research and prototypes are checked and revised before publication. A development package is not evidence that tabletop testing or full campaign simulations occurred.
