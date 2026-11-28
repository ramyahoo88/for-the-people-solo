# Independent live Division review — pass13

The independent checker passes **21 methods, zero failures, zero errors** against
the frozen live Division adapter and the actual shared services. No confirmed
engine defect was found in these cases. This checks constructed actions and
component composition; it does not certify a completed game or bot strength.

Run from the package root:

```sh
python3 research/pass13_division_live_review.py
```

The checker was written separately from the author suite and imports no author
tests. It uses the real state, map, Strategy deck, payment clock, Dispatch setup,
supply and directional crossing services, ResponsePolicy, interception and CRT.
Most adversarial fixtures clear field forces and rebuild a small exact position;
they are legal state fixtures, not assertions of historical reachability. The
opening-route case retains the complete initial 19 Union/13 Confederate infantry
and original generals/Armies. Seed 713 supplies the world/Dispatch setup. A single
specified Strategy card is placed in the current side's hand for each unit
action; this is not represented as a randomly dealt game hand.

## Distinct checks executed

| Area | Methods | Concrete boundary checked |
|---|---:|---|
| Initial-board action | 1 | Union Cincinnati 1 → Washington, OH → Jackson, OH → Parkersburg → Charleston, WV, four real edges, actual #64 OC1; nineteen/thirteen infantry, all PC, all general locations and RNG preserved except the actual paid card/normal clock and moving infantry. |
| Actual Division resources | 4 | Three exact drops without pickups or PC; pickup/PC instruction rejection; actual OC count; arrival at a friendly Army 15 permits a space total 18. |
| Movement and control | 5 | Seven entirely friendly rail MP, eighth denied; neutral rail does not confer bonus; captured-state entry distinction; neutral Border enemy PC denied; sixth-MP pre-existing enemy garrison prevents bonus. |
| Source organization | 2 | Last infantry cannot abandon a general without a fort; actual last-SP Army detachment returns marker/generals and costs Union 10 SW. |
| Empty fort and river gate | 2 | Enemy fort at the crossed Washington entry denies Union river crossing atomically; legal empty land fort removal pays actual SW and permits continuation without CRT. |
| Real battle and interception | 4 | Whole J. Johnston 4 intercepts/defeats Division 1; winning Division 2 defeats CSA 1 but stops immediately; sixth and seventh rail-bonus entries still expose the actual interception and immediate CRT. |
| Interrupts and rollback | 3 | Actual held #1 cancels Confederate Division before displacement and pays both real cards on their proper clocks; injected unknown after an actual successful interception die rolls the entire attempted action back; missing response service cannot consume the OC. |
| **Total** | **21** | **No completed games counted.** |

The winning 2:1 test uses illustrative Python dice seed 25, producing attacker 4 /
defender 1. It leaves both attacking infantry at Frederick, destroys the defending
infantry, retains the Confederate PC there and does not execute the planned next
step to Baltimore. It is the unconditional Division stop, not merely a losing
battle stopping movement.

The actual interception cases use illustrative dice seed 2, yielding 1/1/1. These
seeds are selected test fixtures and are never supplied to the bot policy as
future-die knowledge. The independent post-die rollback test records that the
tentative clone really changed its dice state before the injected unknown, then
asserts complete original serialized-state equality, including cards, clocks,
board, logs and RNG.

## Late rail response timing

The sixth- and seventh-MP cases use only the printed friendly Baltimore–Frederick
rail and then Harpers Ferry. J. Johnston starts at Winchester with 4 infantry; none of
the earlier destinations is adjacent to him, so no earlier opportunity is
silenced by the fixture. The real response service relocates his whole force,
applies the interception DRM, conducts the actual CRT and eliminates the moving
Division. Exactly one normal #64 is paid. A companion test with a defender
already at Harpers Ferry rejects the same six-step bonus plan before payment.

The implemented timing treats 5.92 as forbidding voluntary entry into an already
enemy-occupied space. A lawful announced empty-space entry remains subject to
5.81's mandatory battle after successful interception, including the bonus MP.
The 5.82 play note preserves one interception opportunity per enemy move. This
is a source-based interpretation, not a separately located designer ruling
specifically reconciling 5.81 and 5.92. The current official Q&A page was checked
and targeted searches with both search engines found no additional primary
clarification. The two tests establish executed behavior and real response
composition, not independent settlement of that interpretation.

Primary rules read: retained official 2024 PDF, 5.41–5.44, 5.72–5.92 and the relevant
6.24–6.26/6.81 fort/crossing rules. The retained PDF is authoritative for this
test baseline; graph edges remain source-mapped from the supplied 2014 module.
The retrieved legacy Q&A self-identifies as official but its obsolete 2014 latest
edition statement was not adopted.

- Rules: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
- Q&A checked: https://forthepeopleqa.wordpress.com/qa/

## Evidence and source bindings

`evidence/pass13/division_live_review_initial_output.txt` and
`division_live_review_initial_accepted.json` preserve the first 17-method run.
The later four distinct methods were added before the 21-method run recorded in
`division_live_review_output.txt` and `division_live_review.json`. Both runs
passed; there is no concealed prior engine or fixture failure in this audit.
The later receipt also records actual route outcomes, post-state hashes, seeds
and the precise late-rail interpretation limit. This is 21 unique methods, not
38 unique checks and not 38 games.

| Bound source | SHA256 |
|---|---|
| `src/simulation/division_live.py` | `719b16a3c52e4c53d3eef185b42880eccf9625310b1dde779c507aeec03b98cd` |
| `src/simulation/military.py` | `feea80354df9ff7087840ccd0730352f05ea4bf6c2d176e69f7954479df8cdae` |
| `src/simulation/response_policy.py` | `939e070f43ac69ffd4df80a2cfc5c5ce6d20764c92e5f976dd022d1ffcd96a76` |
| `src/simulation/responses.py` | `e858ee10da90d5bc00ebf9f859374fbffffa81c8922fa8b608c5d59a723b37fa` |
| `src/simulation/battle.py` | `c5d6e475df9cd8784c541440bf4af9daf47e7ec419f04a7b2f16c5a8472e8797` |
| `src/simulation/services.py` | `344e070bc5a85ab69b767feea3c08f1feb11af9344935dc94b590c6ba575fc22` |
| Independent checker | `3bfd421b938073115d37e1e616c2116a493c6ece5c5a363745be0e6f5a95c87b` |

Campaign Division outer-slot/component integration and temporary organizational
repair loops remain explicit unsupported boundaries of the adapter. This review
does not certify complete Campaign timing, every event/response combination,
all force mergers, 2024 physical-map equivalence, exhaustive route enumeration,
full simulator acceptance, win rates or physical playtesting. Independent
service/planner integration and actual complete-game acceptance remain separate
work. No engine, shared checkpoint, planner or package file was changed here.
