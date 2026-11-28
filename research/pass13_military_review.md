# Independent military/Campaign review, pass 13

The current military adapter passes 12 independent constructed-position contracts in `research/pass13_military_review.py`. The accepted run completed at 2026-11-25T15:45:14Z with zero failures/errors. The script constructs its own positions from physical metadata and does not import the military author's fixtures. These tests are additional bounded checks; they are not twelve games.

Reviewed source: `src/simulation/military.py` SHA-256 `2f5ac27a7537c850a9838b61ac8aad013d19a902f43ba38bd71f8382b16161f1`. Source-derived expectations use the official 2024 rules, especially 5.14–5.15, 5.21–5.29, 5.32–5.36, 5.53–5.55, 5.65–5.66, 5.91, 6.86 and Campaign 4.31–4.32. The existing graph and factual card/general metadata remain declared dependencies.

## Confirmed findings and corrections

### M13-1 — cavalry has no political rating

At source `4ab2102c92fb90c13d1f9bb1ee77f3b5c6f81fa58dcd36b6ee3dad004d36d953`, two actual repros raised a Python TypeError when a cavalry general's `political=None` was compared with a regular general's integer political rating.

1. Union Grant and Sherman with five infantry plus Pleasonton Brigade at Cincinnati, Falmouth controlled by the Union, actual card 9: preparing an Army move with the Brigade failed in `_second` rather than identifying Sherman as the protected regular subordinate.
2. Burnside with two infantry at Cincinnati, a default-command Army with one infantry at Union-controlled Falmouth, and an independent Pleasonton Brigade at Cairo: executing the actual Corps entry failed in `_final_membership` when evaluating external political precedence.

This prevents common cavalry-bearing Army operations and an otherwise legal command entry. The author fixed the coherent rank-query set to use actual regular generals, including Army creation, Corps companions and dynamic second-in-command queries. Independent checks now complete both operations, preserve Brigade/general/SP identity, and complete a separate Army-creation control with external cavalry. The initial failed repros and exact before hash are retained in `evidence/pass13/military_review_before.json`; no pre-fix source copy is claimed.

### M13-2 — general-only rail permission

At source `827d6890fe8e946898c39bec954698b7ae2c24d5d18d9e2ecb99c8a62b30007a`, an independent regular general's wholly friendly-rail move was incorrectly limited to the ordinary Corps eight-plus-two allowance. The concrete witness is Burnside alone in a zero-SP friendly fort at Cincinnati, another friendly zero-SP fort at Falmouth, both spaces Union-controlled, actual card 9, and eleven rail steps alternating between those connected spaces. The initial and final organizational positions are legal; 5.91 permits unlimited rail movement for an independent general. The original error was `ValueError: Recorded movement/conversion instructions exceed the actual allowance`.

The author now stops whole general-only plans with `RulesBlocked: general_only_reorganization` and directs them to the separate 5.65 any-OC/unlimited-rail adapter being implemented by the parent. This is an explicit unimplemented-operation boundary, rather than an assertion that the ordinary movement cap is a rule. The military review verifies the precise delegation and unchanged state. It does not certify the separate reorganization adapter. Temporary zero-SP departure followed by the actual 5.32 pickup example remains within the military adapter's different contract.

## Accepted independent contracts

The twelve current tests verify:

- Army second-in-command selection with a real cavalry Brigade and preservation of every moved component;
- regular entry into a default Army when unrelated cavalry exists elsewhere;
- Army creation without comparing unranked cavalry as political competitors;
- explicit delegation of whole general-only rail moves;
- a real fifteen-SP Army moving while two excess SP remain at the source;
- Corps pickup of a Brigade, preserving its linked general and single SP;
- rejection and full-card rollback of an independent Cavalry Brigade trying to pick up infantry;
- actual Army conversion's pre-1864 LOC restriction and its 1864 lifting;
- Confederate fort cost requiring three OC;
- one actual Minor Campaign executing two distinct real Corps moves with only one Strategy-card payment and one normal-play count;
- full outer-card rollback when a second Campaign activation tries to reuse the same general and infantry.

The Campaign checks call the real `CampaignLedger`, actual already-paid military activation executor and actual TurnDriver. Their response oracle is limited to a constructed world with no opposing cards or field forces. It is not a universal no-response assumption and refuses a changed fixture.

## Source question resolved during review

The default-Army normal movement entry's possible two-SW political-precedence cost initially appeared uncertain when reading only the lower half of 5.22. The paragraph continues into the top of the adjacent column on printed page 16 (layout lines 1008–1013). It explicitly applies the relevant SW penalties to the first unrestricted general entering a default-command Army. Rule 10.63 supplies the separate reinforcement-arrival exception without SW cost. The parent rechecked those actual source lines. This is not an unresolved ruling and is not reported as an invented penalty.

## Evidence limits

The first executable review pass retained in `military_review_initial.json` had three issues: the source's now-explicit general-only delegation required an updated expected exception; the review fixture mistakenly identified card 64 as two OC (its actual value is one, corrected to card 11); and a forbidden cavalry-pickup test initially had no displacement, so the more basic no-operation guard rejected it before reaching the intended pickup prohibition. The corrected test includes a real subsequent map step. Only the source findings above are attributed to the engine.

Army merging, every map crossing, all battle/response branches, full candidate generation and full-game scoring are outside these twelve tests. No full scenario, campaign, human strength, physical timing or tabletop-playtest result is asserted. The current receipt pins the military/Campaign/shared-state sources actually executed; subsequent source changes require a fresh justified run before citing this review as current.
