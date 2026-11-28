# Ordinary phase arithmetic component

The new `src/phase_math.py` implements a deliberately small accounting component. The actual GMT 2024 rulebook pages35 and40 were rendered and read, including both columns. `phase_receipt.json` retains the source and code fingerprints, runtime and32 diagnostic attrition rows; those rows are numeric examples, not games.

## Evidence

Sixteen tests pass in `tests/test_phase_math.py`; the actual test output is retained in `phase_test_output.txt`. Independent expectations include the rulebook's two explicit forage examples:3SP without a LOC becomes2 with no second loss;7SP becomes5 then4. Normal attrition boundaries0/1/2/3/6/7/15 and the8→6→5 versus9→7→5 discontinuity are checked.

The ordinary change-of-fortune examples reproduce the printed +5 large-battle gain after a previous loss and−8 large-battle loss after a previous gain. Separate tests check the known opening's same-direction +1/−1 events, resource transactions for each faction's own direction, and the mandatory Army-penalty-before-large-win ordering. A supplied ordinary transaction list can cross zero and later finish positive; the primitive returns every intermediate state and does not declare a game ending before the correct external checkpoint.

An Army elimination paired with a large win is only an accounting fixture. This component does not prove the battle was legal or that the supplied outcome can occur in a particular position. Likewise, `destroyed_resource` does not inspect the board or remember a previous destruction; the caller must supply an actually new destruction and the printed value.

## Contract and exclusions

`compute_attrition` receives a real force size and supply status plus explicit normal/forage exemption flags. It cannot identify cavalry, coastal forts, card exemptions, railroad supply or any actual LOC. In particular, it does not resolve the recorded8.3 lone-cavalry/coastal-fort forage wording question. The default is ordinary arithmetic, not a conclusion about a real unit's eligibility.

`StrategicWill` and the gain/loss functions model ordinary12.4 effects. No SW floor is imposed. A zero transaction leaves its state unchanged because no marker movement is represented. Scenario-specific adjustments which exclude fortune effects are deliberately unsupported; do not use these ordinary functions to calculate them.

No map conversion, state control, Mississippi qualification, reinforcement, simultaneous-effect grouping, actual transaction ordering choice or victory condition is generated. `apply_transactions` takes the caller's already legal order, including the owner's allowed ordering within a political step under12.4. It neither treats every intermediate value as an ending nor overrides the immediate-ending cases outside that step.

## Reproduce

```sh
python3 -m unittest discover -s tests -p test_phase_math.py -v
```

Full campaigns and physical playtests:0.
