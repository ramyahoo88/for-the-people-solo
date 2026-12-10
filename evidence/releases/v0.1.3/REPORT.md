# Version 0.1.3: rules audit follow-up

December 10, 2026. A rules audit of the paper packet (0.1.2) and the autoplay engine (0.14.1) against the rendered GMT 2024 rulebook, the official Q&A and the GMT card list.

## Packet and helper

- The printed packet is rebuilt from its current sources. The decision specification and force procedure had gained doctrine since 0.1.2 (Union states under pressure, the Border State race, the Union conversion target and Army drives, the Union mass-attack gate, the conversion march and a Union Step B guard) that the 0.1.2 PDFs did not contain. Bot Rules: 23 pages; packet: 52 pages. A typo in target tier 3 is corrected.
- Helper: a live objective counter survives rewording and cannot be restarted under another name (the 0.1.2 counter could be reset to two plays by editing the note); double clicks on Complete bot play and New deck are ignored; the last-used campaign slot reopens by name after a browser restart; an unsaved note survives a reload; keyboard focus stays on Reveal; the blank card's label contrast is 6.24:1 (was 1.90:1); blocked browser storage is reported as unavailable rather than as a lost save.
- Helper: Load file asks before it replaces a deck in play, as New deck does (Undo still restores it).
- The start sheet says the card sheets line up only with long-edge (book) duplex.
- The project's DOM, clock and browser harnesses are updated for these behaviours; their earlier checks asserted the old counter reset.

## Engine (autoplay 0.15.3)

See "Rules audit fixes" in `docs/AUTOPLAY.md`: 0.15.0 fixed the audit's engine findings, 0.15.1 added 4.51 and Red River's conversions, 0.15.2 closes the four moves the engine still refused and ranks #128 for the Confederate bot, and 0.15.3 applies the no-merger rule (E.5) to Campaign activations and lets a Campaign absorb a 5.24 merger. None changes a printed procedure.

## Verification

`scripts/verify.py` (receipt `verification.json` here): 840 unit tests, 66 browser checks, two byte-identical PDF builds, the HTML rebuild, packet parity for all 52 copied pages, the 180 attack and 180 defense thresholds. It adds no physical playtest. The PDFs were rebuilt with reportlab 4.4.9 and PyMuPDF 1.26.6 as pinned in `requirements.txt`.
