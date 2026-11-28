# Campaign Division activation — pass13

The live Division adapter now supports an activation inside an already paid
Major or Minor Campaign. It uses the same movement, response, crossing, battle
and organization effect as the ordinary Division adapter. It does not pay a
second card, advance a normal round or draw another Dispatch.

```python
plan = prepare_campaign_division_move(
    state, graph, side, card_number, origin, infantry, steps)
receipt = execute_prepared_division_activation(
    state, graph, plan, loc,
    crossing=crossing, response=response, battle=battle, context=context)
```

Preparation requires the acting faction's strategy phase and exactly one actual
resolving normal Campaign EC. Held cards, Campaign OC, response-kind reservation,
wrong faction/phase, ended game and non-Campaign cards do not supply authority.
The plan records `activation_use='EC'`; the executor atomically clones the
reserved state and leaves the outer card resolving. Ordinary and Campaign plans
must use their separate executors.

The outer Campaign ledger remains responsible for consuming the activation slot
and unused physical component identities **before** response resolution. The
effect executor is not a replacement for that ledger. It preserves the actual
indexed drop steps, endpoint, surviving formation and stop reason so the outer
facade can reconcile exact infantry tokens. No Division pickups are permitted.

Source basis: official 2024 rules 4.25 and 4.31–4.32 permit distinct Campaign
forces and retain used components after cancellation; 5.41–5.44 retain the
Division's infantry-only payload, drop/entry restrictions and battle stop.
Movement remains five MP or seven on an entirely friendly rail route. Actual
interception, interrupts, CRT, fort/capital consequences and source organization
are performed by the existing live dependencies, without assumed quiet passage.

## Verification actually performed

The final combined run passes **50 methods, zero failures, zero errors**:

| Group | Methods | Scope |
|---|---:|---|
| New Campaign Division author tests | 15 | Actual outer EC authority, card/clock separation, selected two-SP route, actual ledger composition, cancellation, drops, state/crossing restrictions, battle stop and atomic rollback. |
| Existing ordinary Division author tests | 14 | Regression on the shared effect and unchanged ordinary API. |
| Previous independent Division checker, unchanged | 21 | Current-source regression of the earlier audit; this is not a new independent review of the Campaign extension. |

```sh
python3 -m unittest tests.simulation.test_campaign_division tests.simulation.test_division_live research.pass13_division_live_review -v
```

The exact selected branch is tested as a constructed position: two unused
infantry at Harpers Ferry move via Frederick to Washington, DC in two MP,
increasing an existing nine-SP Army to eleven. The test begins after the
purported earlier detachment; it does not claim to have replayed that preceding
move. PC, all generals, Dispatch state, RNG, normal clocks and the real resolving
Campaign remain unchanged. This fixture does not claim a complete historical
game or create additional game resources for the bot.

A separate test retains the complete initial 19 Union/13 Confederate infantry
and actual generals/Armies. One actual #84 EC moves three distinct Divisions:
Cincinnati → Washington, OH; Cairo → Jonesborough; and Harpers Ferry → Frederick
→ Washington, DC. The actual Campaign ledger reserves their existing tokens,
tracks relocation, consumes three slots and finishes exactly one normal card.
No new PC, infantry, general displacement or Dispatch draw occurs. This is one
constructed Campaign card resolution, not a completed Campaign Game.

Adversarial checks also verify that:

- A second activation of the same real infantry token fails through the outer
  ledger and rolls the whole attempted card back.
- Actual held #1 cancels a Confederate Division before movement, consumes its
  Campaign slot/components, pays the response card and leaves the Campaign
  resolving with no extra normal round.
- A winning two-to-one Division battle ends movement after the real CRT and
  retains the enemy PC rather than executing a planned second entry.
- An injected unknown after an actual successful interception die restores the
  complete reserved pre-activation state, including cards, board, logs and RNG.
- Campaign status does not allow a fourth SP, pickups, enemy-state PC entry,
  enemy-fort river crossing or the Northeast Alabama generals-only paths.

The fixtures use world/Dispatch seed 713, illustrative interception dice seed 2
and illustrative winning-battle dice seed 25. No policy receives future dice.

## Retained failures and bindings

The first 12-method run had one failure and one error, retained in
`evidence/pass13/campaign_division_initial_output.txt`. Both were checker defects:
an unchanged Dispatch RNG had tuple/list representation differences after
serialization, and a guessed Cairo–Centralia edge did not exist. Canonical JSON
comparison and the actual Cairo–Jonesborough edge corrected the fixtures;
the engine required no change. Three distinct source boundaries were added
before the final 15 Campaign methods. These runs are not additional unique
methods or games.

Root's subsequent exact replay found a receipt-only difference: the extension
had also added the Campaign 4.31 citation to ordinary OC receipts. Root retained
the mismatch at ordinary Division record 5 in
`evidence/pass14/replay_division_extension_failure.json`; the physical, card and
RNG fields matched. The citation is now conditional on actual Campaign EC, and
the original ordinary source-section tuple is restored. A fresh 50-method run
passes after that correction. The preceding receipt remains in
`campaign_division_before_conditional_citation.json`. This correction changes
source attribution only; it does not change resources, movement or decisions.

The final output and hash-bound receipt are:

- `evidence/pass13/campaign_division_conditional_citation_output.txt`
- `evidence/pass13/campaign_division_receipt.json`

| Source | SHA256 |
|---|---|
| `src/simulation/division_live.py` | `e20e8eb1b5c96985fddd11eec66703c498135cad8761be9e38630ab455bd8d87` |
| `tests/simulation/test_campaign_division.py` | `2c58b50609eb4ca1411a88740b5cfac1d779320c2a0f5cf60820ac9d070da14a` |
| Receipt | `e9d1b5eb74a8b3dfb040f0868eba40f2489878794b1bd2d14e71f5a9d4e0c390` |

The earlier independent receipt remains untouched and bound to its historical
Division source `719b16a3…`. The new receipt records all current dependency
hashes and the unchanged review checker hash.

Temporary organizational repair loops remain explicit unsupported scope.
The declared interpretation of sixth/seventh-MP rail interception remains in the
independent review. The broader adaptive Campaign facade, naval Campaign
execution and actual pilot replay are separate peer-owned work. This report
claims no complete games, full paper-policy parity, win rates, physical tests or
independent review of this extension. No shared checkpoint, service, Campaign
facade, naval source or package was changed here.
