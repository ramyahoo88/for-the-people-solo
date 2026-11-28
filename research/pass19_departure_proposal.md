# Departure choice investigation — unadopted proposal

## Hypothesis and protocol frozen before fixtures

The actual baseline chose general-only reorganization from Winchester, leaving its sole unfortified infantry. The next public Pope six-SP move captured the space and eliminated that infantry. The alternative under investigation is the same card and command-support endpoint, moving J. Johnston with that one infantry as a normal Corps. This is a source-choice proposal, distinct from the earlier endpoint-guard proposal. Neither is adopted into the continuing baseline.

**Hypothesis:** when the only eligible regular general would leave an otherwise unneeded, unfortified one-infantry source, a legal Corps withdrawal using the same actual card and attaining the same command objective may be preferable to moving only the general. It may avoid leaving a vulnerable unsupported infantry and strengthen the destination without additional card resources. This is not a dominance claim: a retained garrison can screen a route, preserve PC, protect a fort or force the enemy to suffer battle losses.

The comparison must satisfy real command restrictions, both movement modes and ranges, actual hand payment, destination capacity, source organization, LOC and the existing common route/response screen. It must preserve every capital/essential-gate guard and required PC garrison. Do not pay a higher card when a cheaper general-only reorganization is available. An Army/protected commander is outside the proposed shortcut. A cavalry brigade cannot be separated into an infantry and regular general.

Before results, the bounded experiment is fixed as follows:

1. **Actual CSA witness:** immutable026, actual card63, J. Johnston; compare the actual four-road reorganization with the shortest legal two-entry Corps route to Manassas. Check the conditional public Pope6 continuation into Winchester, without assuming a counterfactual opponent would repeat its actual choice.
2. **Union component comparison:** construct a legal same-seed physical position with a regular Union general and one infantry at Frederick and an already supplied infantry destination at Baltimore. Check both movement options on the same two-OC card; separately respect the actual cheaper-one-OC reorganization possibility.
3. **Another general stays:** a remaining regular general needs the last infantry; general-only departure can be legal while the Corps withdrawal is illegal.
4. **Capital guard:** the one-infantry source is the current capital; an otherwise legal withdrawal must not evade the existing one-infantry preference.
5. **Fort:** a one-infantry field-fort source can force a real battle, whereas an empty fort may fall to lawful land entry. Do not erase that source benefit or the real fort counter.
6. **Army/protected command:** a source Army commander cannot use either departure to evade5.65/5.36 or deliberate Army loss.
7. **Cheaper reorganization:** a one-OC card can pay the general-only move but not the regular general's Corps activation. Do not treat a two-OC withdrawal as equally priced.
8. **Needed PC garrison:** a lone Confederate infantry in a Border State can retain its PC against a first Union-control sweep. Withdrawing it can lose that real benefit even though a PC initially remains on departure.
9. **Interceptable Corps route:** a public adjacent enemy force can make the Corps transport unsafe while a general alone is noninterceptable. Reuse the existing route screen; add no universal threat search.

All positions are components derived from the existing seed-one world. Constructed positions are not claimed to be historical continuations. No new seed, full-game simulation, hidden-hand actor hint or policy/source/choice mutation is authorized by this experiment. Conditional CRT pair tallies, legal preparations and phase components will be counted separately from games. If a branch cannot be supported faithfully it will be recorded as blocked, not replaced by an easier fixture.

The immutable protocol and actual-witness hashes are retained in `evidence/pass19/departure_protocol.json`. Results will be appended only after that freeze. Planned fixture count: nine; completed fixture experiments at protocol freeze: zero.

## Results of the frozen catalogue

All nine cases were completed. The final run made eighteen candidate preparation/reference-organization checks and passed thirty-nine contracts. It used the existing seed-one state and deterministic components, with **no new seed or completed game**. The immutable initial hypothesis is also preserved as `departure_hypothesis_frozen.md`; the protocol SHA256 remains `35fd0efc5b73c0e66c7ecf5738ba5908f7bc063de2258a3d49a0db66a76582bb`.

| Case | General-only / Corps-with-one legality | Finding |
| --- | --- | --- |
| Actual CSA026 | Both | Same card63 permits four-road reorganization or two-entry Corps withdrawal; Manassas becomes7 or8SP respectively |
| Union comparison | Both on the same2OC | Actual cheaper1OC general-only cards prevent treating them as equally priced best payments |
| Another general remains | General-only only | The infantry cannot be removed while stranding the other general |
| Current capital | Both physically legal | Existing one-infantry capital preference blocks the ordinary withdrawal |
| Source field fort | Both | Garrisoned source capture31/36; empty-fort land entry is automatic, with its real capture consequences |
| Army commander | Neither | Protected command cannot use either departure to evade the Army rules |
| Cheaper CSA reorganization | General-only on1OC | A Strategy2 general cannot take its infantry with that same1OC; paying more is outside the proposed exception |
| Needed Border-State PC | Both | A real first-control phase retains occupied CSA Grafton after general-only departure but converts it after withdrawal |
| Interceptable Corps route | Both bind structurally | Existing route screen rejects the transport's conditional0/36 capture battle; the general alone is noninterceptable |

The actual witness supports a **location/resource tradeoff**, not material dominance. With the one-SP garrison, the specified supplied Pope6/defender1 battle at final5/0 captures Winchester in all36 pairs, but the Union also loses exactly one SP in every pair. The actual outcome left Pope with five infantry. If the source had instead been empty, the conditional same entry would need no CRT and would leave Pope with all six. Withdrawal preserves the Confederate infantry at Manassas but also spares that Union casualty. Infantry without a general is perfectly legal; “unsupported” in the initial hypothesis was informal, not a rule eliminating it for lack of a general.

These are not alternate actor playthroughs. The counterfactual opponent may choose a different action after seeing an empty source or stronger destination. The test does not evaluate future Army formation, battle-size thresholds, attrition, alternate targets, interception probabilities across a whole operation or overall strength. The three unique conditional battle inputs cover108 CRT pairs; the clean run additionally re-evaluates the actual witness's36 pairs to check both sides' casualties. Repeating those pairs adds no independent sample.

The guards are substantive. A fort can force a battle and sometimes survive at zero infantry. A Border-State garrison can retain a marker that would otherwise be swept away. A general-only move can use a cheaper OC or a route where infantry transport would be intercepted. Another regular left at the source requires real support. The test's Union physical comparison is legal, but its actual cheaper-card options mean **no positive live-hand Union preference** was established. Constructed positions, including a card-zone swap for the cheaper-CSA control, conserve physical resources but are not claimed to be historical continuations of the actual deal.

## Design judgment and administrative limit

**Do not adopt an automatic withdrawal rule on this evidence.** Retain it as a candidate exception for a later separately versioned comparison. The one positive structural witness shows that taking the infantry can be legal and useful, while the exchange benefit prevents claiming that leaving it was simply a free loss. Which location or exchange is better remains a strategic judgment.

If pursued, the narrow experimental wording is: “When a general-only move and a Corps move attain the same command objective with the same card, prefer taking the sole infantry only if no other general, cavalry, Army or fort remains, no cheaper general-only payment exists, the infantry has no guard, PC-retention or useful screening/battle duty, and the Corps route passes the existing screen. Otherwise retain the ordinary comparison.” This wording is **unadopted**, including during the baseline pilot.

For an already compared pair the extra administration is one source/price check, reusing existing organization, guard and route screens. Recognizing a useful garrison exchange or PC duty still requires judgment. Adding a new full enemy search or another CRT calculation for every general departure would defeat the proposed simplicity; this experiment does not authorize that burden or implement a complete deterministic selector.

Five early harness runs failed and were corrected: a mistaken combat API name, two mistaken loss-result field names, a Union fixture that had not yet staffed its protocol-specified Baltimore destination, and treating a prepared Corps token as proof that all source-support checks had executed. The last issue was resolved by independently validating the projected organization: movement preparation intentionally defers some checks until displacement. These were checker/fixture corrections, not baseline engine failures or additional game samples. Exact run/repetition counts and omissions are retained alongside the results.
