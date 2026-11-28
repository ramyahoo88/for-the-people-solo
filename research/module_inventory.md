# For the People VASSAL 3.5: source inventory

This inventory records facts extracted from the provided module. It supplies input data for bot design; it is not a claim that VASSAL enforces the 2024 rules or that the bot has a complete game engine.

## Source identity

- Provided filename: `For_the_People_3.5.vmod.zip`.
- SHA-256: `a0ce1251e7858f48f68e2274ddb1a508a2557f77540681946d64e21fc3455224`.
- Module name/version: For the People 3.5, requiring/referencing VASSAL 3.6.4 in its root attributes.
- 497 ZIP members. This is already the module archive; there is no nested `.vmod` to unpack first.
- Embedded rulebook: `help/FTP-rules-2014.pdf`.
- Map image: `images/FTP map-2014C BR.png` (6800 x 5296 pixels).
- Module help credits Brian Reynolds, Mark Herman and Mark Simonitch. Its version 3.5 change list corrects Union control of the Mississippi to add 10 Union SW, rather than subtracting 10 Confederate SW. Automation in the module is bookkeeping assistance, not a rules oracle.

The [current GMT product page](https://www.gmtgames.com/p-1161-for-the-people-25th-anniversary-edition-2nd-printing.aspx) links the [2024 rulebook](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), the older 2014 rules, and the [2006 Edition Card List](https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf). The product lists **130 cards**. There is no evidence here that cards 111-130 should be excluded as a separate optional expansion. The provided module includes all 130.

## Extracted card metadata

`data/module_cards.json` has exactly one record for each card number 1-130. XML supplies its title, OPS value, event side, source image member/hash, raw disposition prototype and other prototypes. The remaining fourteen `CardSlot` elements are fort-pool counters, not extra strategy cards.

| Measure | Count |
| --- | ---: |
| 1 OPS | 38 |
| 2 OPS | 46 |
| 3 OPS | 46 |
| Union event alignment | 47 |
| Confederate event alignment | 52 |
| Either side event alignment | 31 |
| Raw `Card Discarded` prototype | 92 |
| Raw `Card Removed` prototype | 38 |

The exact OPS and alignment fields of **all 130** records match the publisher's linked 2006 manifest. See `data/module_manifest_comparison.json` and `research/module_manifest_check.py` for reproducible evidence. This is a two-field comparison, not an event-text or current-errata audit. In particular, a raw `Card Removed` prototype does not specify which side, use, prerequisite or timing causes removal; printed card exceptions still govern. Card 14 Red River Campaign is an obvious case requiring its complete instructions.

Card-side properties are inconsistently named `Side` and `cardside` in the module. The extraction handles both. A naive parser which reads only `Side` misses valid alignment records.

Internal source transcription is at `research/module_card_text_internal.json`. It is the XML cardtext, not OCR and not a current-edition legal override. Use it for research, omit it from public printable/release packets, and have players resolve their own physical card text. Source faces 1 (Empty Haversacks) and 111 (Wilson's Raid) were visually inspected and agreed with the XML text. The other 128 face texts have not been individually visually compared by this inventory.

## Map data and its limits

`data/module_spaces.json` contains **244 distinct geographical locations**, including eight coastal forts, plus **14 state-control boxes**. All 244 have an associated empty-space marker in the module. Each location records the module's exact name, state zone, pixel coordinates and marker prototype. Names have not been silently modernized or respelled. There are no duplicate geographical names.

The eight coastal-fort locations are Fort Morgan, Fort Pickens, Fort Gadson, Fort Pulaski, Forts St. Philip/Jackson, Fort Fisher, Fort Sumter and Fort Monroe. Their status as geographical fort locations does not imply they are initially controlled or garrisoned by a particular side in every scenario.

The module has **no explicit adjacency, rail, river or movement-path graph** in its XML. The lines are printed in the bitmap. Coordinates and state-zone polygons do not establish legal connections. Accordingly:

- `graph_complete` is `false`.
- `edge_count` is `null`.
- Every location's `edges` is `null`.

An empty edge list would misleadingly imply that the location was verified to have no neighbors. Null means unmodeled. Do not run a purported complete campaign using geometric-nearest-neighbor connections; nearby spaces can be disconnected or joined by a different movement type. A full engine requires independent transcription and visual verification of the actual map connections, river crossings, naval links and route exceptions.

Confederate resource values are recoverable as raw `Site <name>` global properties and recorded at the matching locations. Examples: Richmond 12, Atlanta 5, Memphis 5, Nashville 5 and Little Rock 1. The complete raw property file also records the module's blockade-runner list and home/border-state lists. These remain source data, not a complete logistics or naval-control implementation.

## General data

`data/module_generals.json` contains **51 named general faces**, including cavalry replacements and the alternate infantry Sheridan face. This is an inventory of available faces, not the number of generals used at once or in a starting scenario.

- Ordinary generals' strategy and political values come from the static XML `Strategy` and `Rank` marks.
- Cavalry strategy values and all offensive/defensive battle ratings were manually read from an enlarged contact sheet of the source sprites, not accepted from unverified OCR.
- Every record includes the source sprite path and SHA-256.
- The script marks current-edition verification false. A later 2024 conformance check may override or confirm these facts with a cited source.

Representative visually confirmed values: Grant strategy 1, political 8, battle 3-3; Lee 1/8/3-3; McClellan 3/10/0-2; Sherman 1/5/3-3; Thomas 3/2/2-3; Confederate cavalry Forrest strategy 1, battle 3-3; Stuart strategy 1, battle 2-2.

The module has raw optional-rule properties `OptionalCavGenerals`, `OptionalGeneralCapabilities`, `OptionalOperationsQueue` and `OptionalRailroadLogistics`, each initialized to 1. Bot design must explicitly choose a rules profile rather than inheriting those raw module defaults by accident. Conditional commands and replacement faces must not be treated as unconditional human abilities.

## Reproduce the extraction

From the project root:

```sh
python3 research/module_extract.py /path/For_the_People_3.5.vmod.zip --output .
python3 research/module_manifest_check.py /path/2006FtPcards.pdf
```

The extraction uses Python's standard library, performs no network requests, executes no code from the module, and copies no artwork or embedded rules. The manifest checker additionally requires `pdftotext` and checks only card number/OPS/alignment. Both scripts fail on missing card numbers, duplicates or trait-state parsing mismatches. Metadata files were regenerated in a separate directory and compared byte for byte; the result is recorded in `data/module_extraction_verification.json`.

Original maps, card art, counter portraits, embedded rulebook and the provided module are not included in these generated metadata files. Keep temporary analysis contact sheets and extracted source PDFs outside public deliverables.
