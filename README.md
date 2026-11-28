# For the People: A House Divided

Unofficial card-driven solo opponents for Mark Herman's **For the People** (GMT Games), played on the physical game with normal cards, resources and rules.

**Version 0.1.1 is a playtest build.** Physical usability, full Campaign play and human difficulty remain unvalidated. It is not a finished opponent.

## Use the current packet

Open the [complete print-and-play packet](output/For_the_People_Print_and_Play.pdf) for the start sheet, rules, both faction decks, quick reference, battle aid and event guide in one bookmarked file. Print only the faction and references you need. Individual PDFs remain alongside it.

Download the [offline Dispatch helper](output/For_the_People_Dispatch_Helper.html) with the PDFs in the same folder. It draws Dispatches, looks up guidance for a real Strategy card number, records an objective and tracks its two-play limit. Use the actual board and Strategy hand at the table. The paper bot hand is open to the operator; the helper does not conceal it.

## What changed in 0.1.1

- Defined acceptable defense for interceptions, retreats and applicable interrupts: at most 9/36 enemy capture-and-survival outcomes on a cautious Dispatch, 12/36 steady, or 18/36 press.
- Determined POLITICS spending from the actual hand and sequential legal placements. Added a concrete definition of a useful play.
- Capped ordinary calculation at six distinct battle forecasts per purpose; inspect targets in order and stop at the first qualifying target. Forced instructions and immediate-defeat rescues retain their separate procedure.
- Corrected Red River adjacency and optional objective conversions, and Kentucky Anarchy's allowance for up to three enemy removals. Clarified the separate Summer and Fall SW examples.
- Matched helper target-routine numbers to the PDF. Recovered valid current decks despite damaged Undo entries, preserved unreadable local saves, exposed recovery downloads and prevented delayed loads from replacing newer play.

See the [audit follow-up](evidence/audit_followup_20261128/REPORT.md), [current verification receipt](evidence/audit_followup_20261128/verification.json) and [reproduction instructions](REPRODUCE.md). The full external audit report and its bundle were unavailable; this follow-up covers the supplied findings and independently reproduced save problems, not all twenty reported findings.

## Validation and limits

The current verifier runs the complete unit suite, independent component checks, real Chromium UI tests, two fresh PDF builds, a separate HTML build and every copied packet page's text, geometry and rendered-pixel comparison. It also records a seeded political-play trace. None of these adds a complete game or physical playtest.

Earlier evidence records **one operator-guided 1861 scenario ending in a draw**, with 62 accepted records, 28 normal plays and three full turns. There are zero completed unattended games, zero completed full Campaigns and no reliable win rates. The 0.1.1 paper search and political-choice changes have not been validated by that earlier game. [SIMULATION_STATUS.md](SIMULATION_STATUS.md) and [MORNING_REPORT.md](MORNING_REPORT.md) describe the original development snapshot; their old counts and source receipts remain historical.

## Design commitments

- Both factions use their real Strategy hand, normal activation costs, legal movement, combat, supply, reinforcements and victory conditions. Dispatches grant no actions or bonuses.
- Bot choices use public position, its own hand and the face-up Dispatch. Never inspect the human hand or future deck order for bot decisions.
- Prefer a coherent, affordable objective with an explicit force, route and stopping point. Keep the chosen objective for at most two normal bot plays.
- The Union emphasizes logistics, political control and naval pressure; the Confederacy emphasizes defense, concentration, counterstrokes and pressure on Union SW.
- Printable procedures remain authoritative for bot decisions. The optional helper handles Dispatch draws, references and bookkeeping.

## Rules and edition baseline

GMT's 2024 core rules and all 130 Strategy-card identities are the provisional baseline. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off for both factions. The supplied VASSAL module includes older 2014 rules and map data. Complete compatibility with the 2024 physical map and card faces remains unverified; use the actual physical card conditions and board. Original commercial artwork and complete official rulebooks are not distributed here.

## Project layout

- `docs/`: player procedures and references.
- `data/`: original Dispatch and event-policy data, plus factual component metadata.
- `src/`: helper source and developing research components.
- `tests/`: component rules and policy checks.
- `evidence/`: run records, receipts and reports.
- `research/`: source concordance and independent reviews.
- `scripts/`: deterministic builds, checks and packaging.
- `output/`: current PDFs and optional offline HTML helper.
