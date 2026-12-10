# For the People: A House Divided

Unofficial card-driven solo opponents for Mark Herman's **For the People** (GMT Games), played on the physical game with normal cards, resources and rules.

**Version 0.1.3 is a playtest build.** Physical usability, full Campaign play and human difficulty remain unvalidated. It is not a finished opponent.

## Use the current packet

Open the [complete print-and-play packet](output/For_the_People_Print_and_Play.pdf) for the start sheet, bookmarked rules, both faction decks, common card backs, quick reference, battle aid and event guide. Start with the Campaign Game or 1861 scenario. Cards are 2.48 × 3.33 inches; print at 100%, use long-edge (book) duplex, and test alignment before printing a full deck. Individual PDFs remain alongside the packet.

Download the [offline Dispatch helper](output/For_the_People_Dispatch_Helper.html) with all eight PDFs in the same folder. Saving the HTML alone does not include the PDF downloads. The helper draws Dispatches, looks up guidance by actual Strategy-card number, records an objective and tracks its two-play limit. Use the actual board and Strategy hand at the table. The paper bot hand is open to the operator; the helper does not conceal it.

## What changed in 0.1.3

A rules audit on December 10, 2026 checked the packet and the autoplay engine against the 2024 rulebook's rendered pages, the official Q&A and the GMT card list.

- **Rebuilt the printed packet from its current sources.** Since 0.1.2 the decision specification and force procedure had gained the doctrine that the autoplay engine tested (Union states under pressure, the Border State race, the Union conversion target and Army drives, the Union mass-attack gate, the conversion march and a Union Step B guard), but the PDFs had not been rebuilt. The Bot Rules are now 23 pages and the packet 52. A typo in target tier 3 is corrected.
- **Helper:** rewording a live objective no longer restarts its two-play counter, and a live counter cannot be restarted under another name; a double click no longer counts two plays or makes two decks; the helper reopens the campaign slot last used, by name; an unsaved objective note survives a reload; keyboard focus stays on Reveal; the blank card's label meets 4.5:1 contrast; a browser that blocks storage is reported as such; and Load file asks before it replaces a deck in play.
- **Start sheet:** the card sheets line up only with long-edge (book) duplex; it now says so.
- The engine fixes from the same audit are listed in [docs/AUTOPLAY.md](docs/AUTOPLAY.md). None changes a printed procedure.

See the [0.1.3 report](evidence/releases/v0.1.3/REPORT.md) and [verification receipt](evidence/releases/v0.1.3/verification.json).

## What changed in 0.1.2

- Added all 180 defense-table thresholds to the four-page Battle Aid. Use them only at the printed defender SP floors; below a floor or after a failed lookup, tally. Passing is conservative. The independent generator matches the supplied audit table and checks 98,000 force/DRM combinations. The tally grid now stores the 12 CRT results once.
- Corrected the SW example to Step 2, Indiana's theatre, setup scope and initiative, expiring political-gain trigger, event timing and geography. Printed and digital reminders now agree. Event lookups show player phrases and numbered, named routines.
- Mixed new typed seeds so small seeds produce varied decks. **New decks use the revised shuffle; old saved decks retain their stored piles and RNG exactly.** To reproduce an old play, load its save rather than recreate its old seed.
- Prevented a live objective from being reset to two plays. Added three campaign save slots, stale-tab detection with explicit reload, reset confirmation, draft-note retention, short Reveal debounce and mobile status. Keep only one active writer per slot; use Save file for backups.
- Made current verification write to `tmp/verification/` or a chosen untracked directory. It checks that tracked bytes and modification times remain unchanged and compares material hashes against the committed release receipt.
- Printed [working assumptions](docs/WORKING_ASSUMPTIONS.md) for all seven unresolved rules/edition questions. These are declared playtest choices, not new official rulings. Actual physical card conditions take precedence.

See the [item-by-item follow-up](evidence/releases/v0.1.2/REPORT.md), [verification receipt](evidence/releases/v0.1.2/verification.json) and [reproduction instructions](REPRODUCE.md). This follow-up uses the full open-item text supplied after the v0.1.1 review. The earlier [v0.1.1 report](evidence/audit_followup_20261128/REPORT.md) remains historical.

## Validation and limits

The current verifier runs the complete unit suite, independent component checks, real Chromium UI tests, two fresh builds of eight PDFs, a separate HTML build, and every copied packet page's text, geometry and rendered-pixel comparison. A self-contained defense proof and the supplied 180-cell reference are independent of the research engine. The seeded political-play trace is a single operator-ranked play. None of these adds a complete game or physical playtest.

Earlier evidence records **one operator-guided 1861 scenario ending in a draw**, with 62 accepted records, 28 normal plays and three full turns. The autoplay engine has since played many complete unattended games, including full Campaigns ([docs/AUTOPLAY.md](docs/AUTOPLAY.md)). Those games measure the engine's bots, which follow the printed priorities but add engine-only choices (about one normal play in eight takes a purpose not printed on the face-up Dispatch), so they are not a validation of the paper procedure at the table, nor a measure of difficulty against a human. Use the [physical playtest log](docs/PHYSICAL_PLAYTEST_LOG.md) for the still-needed 1861 trial against each faction, including every judgement call and time per round. [SIMULATION_STATUS.md](SIMULATION_STATUS.md) and [MORNING_REPORT.md](MORNING_REPORT.md) describe the original development snapshot; their counts and receipts remain historical.

## Design commitments

- Both factions use their real Strategy hand, normal activation costs, legal movement, combat, supply, reinforcements and victory conditions. Dispatches grant no actions or bonuses.
- Bot choices use public position, its own hand and the face-up Dispatch. Never inspect the human hand or future deck order for bot decisions.
- Prefer a coherent, affordable objective with an explicit force, route and stopping point. Keep the chosen objective for at most two normal bot plays.
- The Union emphasizes logistics, political control and naval pressure; the Confederacy emphasizes defense, concentration, counterstrokes and pressure on Union SW.
- Printable procedures remain authoritative for bot decisions. The optional helper handles Dispatch draws, references and bookkeeping.

## Rules and edition baseline

GMT's 2024 core rules and all 130 Strategy-card identities are the provisional baseline. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off for both factions. The supplied VASSAL module includes older 2014 rules and map data. A photograph of the 2024 map was compared with the map data on December 10, 2026: every state's threshold, space count and SW value, all 13 resource values (50 in all), the 13 Blockade Runner ports, the printed CRT, the movement and reinforcement summaries, the Confederate general arrivals on the turn track, and every connection in Missouri, Kentucky, West Virginia, northern Virginia and around Alexandria, LA (river links only) match. A full connection-by-connection comparison and the 2024 card faces remain unverified; use the actual physical card conditions and board. Original commercial artwork and complete official rulebooks are not distributed here.

## Project layout

- `docs/`: player procedures, assumptions and playtest log.
- `data/`: original Dispatch and event-policy data, plus factual component metadata.
- `src/`: helper source and developing research components.
- `tests/`: component rules and policy checks, including the external defense-table fixture.
- `evidence/`: versioned run records, receipts and reports.
- `research/`: source concordance and independent checks.
- `scripts/`: deterministic builds, read-only verification and packaging.
- `output/`: current PDFs and optional offline HTML helper.
