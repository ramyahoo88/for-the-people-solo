# Accepted record 39: Union Fall Step B actual review

**PASS: record 39 implemented exactly the seven approved infantry transfers.** Washington's existing Army rises from 4 to 15 infantry; Union infantry remains 28. This is a targeted audit of the accepted phase, not another game or a claim that the concentration is optimal.

Inputs are immutable `private_after_038.json`, `private_after_039.json`, journal record 39, the frozen approved `FALL_B_USA.json`, the restored original own-public file `evidence/pass22/public_USA_before039.json`, prior frozen pre-plan evidence and static sources. Private deck and RNG structures were compared opaquely; their values were neither displayed nor used for choices. No other actor plan or later record was inspected. No game code was imported or executed.

## Exact effect

| Donor | Before | Moved to Washington | After |
| --- | ---: | ---: | ---: |
| Urbana | 3 | 3 | 0 |
| Zanesville | 2 | 2 | 0 |
| Pittsburgh | 2 | 2 | 0 |
| Columbus, OH | 1 | 1 | 0 |
| Springfield, IL | 1 | 1 | 0 |
| Indianapolis | 1 | 1 | 0 |
| Philadelphia | 1 | 1 | 0 |

The entire resulting board equals the original board with only these seven decrements and Washington's +11 increment. No other infantry, PC, home control, fort, resource, general, cavalry or Army field changed. Every donor began with precisely its transferred existing infantry and no general, cavalry or Army marker, so evacuation strands no general and empties no Army. Their `pc:null/home_side:USA` control remains unchanged. Washington retains five generals, its fort and Army organization; 15 infantry plus zero cavalry meets the 15-SP cap and 5 <= 15+3 general limit.

The Union used ledger was empty before acceptance and contains exactly eleven unique tokens afterward, matching the receipt's ordered original-source tokens one for one. The Confederate ledger remains empty. No incoming infantry was reused as another donor. The receipt uses 11 of the Union's 15 strategic capacity, leaving four unused. This closes the private-ledger validation boundary explicitly left open by the public-only pre-plan review.

Rules 10.1.B and 10.7 permit Fall 1861 B/C while skipping A. No infantry arrival occurred. Accepted transfer fields match the approved `origin/destination/infantry/mode:ordinary` list exactly; there is no free card, general, cavalry or organizational move.

## Actual route evidence

All seven receipt routes are allowed friendly rail witnesses of lengths 12/6/6/7/14/9/3 in the reviewed supplied graph. Independent assertions verify each edge's exact endpoints, rail mode, turn-1 availability and Union control, with no enemy SP or fort. Source and receiving-Army supply have positive friendly rail paths to Union north-edge rail sources under 8.1–8.2; infantry evacuation changes no control along those paths.

Eight infantry across five transfers use Grafton–Harpers Ferry (`east:0139`). Its ordinary Strategy-round movement prohibition remains in force, while 10.24 expressly permits this Union Strategic Movement and LOC. The only recorded blue-bar crossing is Zanesville–Wheeling (`center:0117`); Wheeling has no Confederate fort, so 6.24 allows the Union crossing without a naval-control or gun roll. No sea passage, Army-LOC special case, neutral rail or future rail construction is used; 10.23's naval exception is unnecessary.

Philadelphia's runtime proof uses Wilmington, DE, whereas the approved explanatory metadata uses York. Both are legal shortest three-edge friendly rail paths. `StrategicTransfer` has no route argument: its actual instruction is the unchanged origin, destination, quantity and mode. The different eligibility witness is therefore permitted and is not a changed actor choice.

## State and evidence binding

Exactly four top-level fields change: `spaces`, `used_strategic_infantry`, `phase`, and `logs`. There is one appended `phase_complete` log containing the same transfer details and rule sections as record 39's implemented receipt. The phase alone advances from `reinforcement_B_USA` to `reinforcement_B_CSA`; turn and normal/strategy round counters are unchanged. SW remains unchanged, including Union 103(+). The full Strategy deck, both empty hands, discard/removal/resolution data, general pools, generals, cavalry, Armies, Dispatch state, general RNG and dice RNG compare equal. All other state fields compare equal.

Canonical snapshot hashes match the journal:

- Before: `b020fe5396283b934d25dd475b340b4762b410b6111b4b2859b2da01ae103f43`
- After: `4caea7d32010fb6c9fd35d726869750260595482f6fddade30519cd5796e4fd3`
- Record 39: `1aba2dea29ddb3dae933becdd03e76bdcdd9dc08a2a2f672cfd7623efe7570c7`

The frozen choice byte hash remains `66a9a48210a1efbdd491f85f358e3bbe3e394fe817ab33c93a03354eacb58209`. The recovered own-public bytes hash to `678ea6982a69a3c7622882212847310aa709e4c89745408ba561dc8d93c6a6b3`; its canonical public hash is `f8abe2aed6db9c4aa97cfc23b4b8a52a36a613757476d74d83843fa4fb0057e9`, and its board matches immutable 038. Every static source hash recorded with accepted record 39 matches the current file bytes. Full byte hashes and route/LOC witnesses are in `evidence/pass22/union_strategic_actual_audit.json`.

`python evidence/pass22/union_strategic_actual_review.py` passes these targeted assertions. The original pre-plan JSON and script bytes were preserved; the pre-plan reproducer now reads the immutable public copy and writes a separate `union_strategic_recheck.json`, which also passes. No full-suite rerun, replay, RNG draw, live-state mutation or new policy search was performed. This shares rule/map inputs with earlier checks and adds observed accepted-phase deltas; it establishes neither full physical-2024 map parity nor campaign strength.
