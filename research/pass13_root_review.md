# Independent Pass13 administration, supply and attrition review

## Verdict and actual scope

The reviewed root modules pass14independent bounded source contracts,0failures
and0errors. These are constructed rule positions and current-source checks, not
game simulations or a complete legal-play audit. `research/pass13_root_review_assertions.py`
writes the actual method output, source hashes and source-stability result to
`evidence/pass13/root_review_results.json`. The accepted run completed14methods
in5.791seconds; all reviewed file hashes stayed unchanged during that run.

The reviewer read the relevant official2024 text and visually viewed rendered
printedpp20/21/35/38. Sources include5.29,5.61–5.66,8.1–8.42,9.1–9.2,
11.22–11.23 and12.6. Official PDF SHA256:
`4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`.
Army density protection was checked against the printedp17text. No official
rule was inferred from the implementation's own tests.

## Confirmed findings and corrections

1. **Previous-turn large-defeat discount.** Initial administration source
   SHA256`b195603b9cf5a0b1e7034afa762d6c5df23552cdbf852734d4777f8bf8f4997f`
   immediately rejected the5.61discount when the current turn's own normal-round
   count was0. `deal()` resets that count, although5.61expressly preserves a
   defeat on the last own strategy round of the preceding turn. A minimal
   previous-turn battle-record witness returnedFalse. That initial minimal
   witness itself omitted the full previous normal-play chronology and is not
   promoted into a complete-game trace. Root's correction consults the actual
   completed normal-play token; the independent postfix check now executes the
   actual new deal and verifies the3SW discounted McDowell relief. Missing
   chronology explicitly blocks; a later enemy-round defeat does not erase an
   actual qualifying own-round defeat. Expected McDowell6→3cost is independently
   derived from the printed rating and rounded-half rule.

2. **Stale second-in-command after relief.** Source inspection showed that
   promoting a designated second changed the commander but retained the same
   name in `second_in_command`. Future excess removal could then reject that
   commander as an invalid noncommander second. Root clears the obsolete
   designation. The independent postfix witness promotesMcClellan, applies a
   subsequent actual2SP physical loss and verifies unique highest-P subordinate
   Grant remains protected while the opponent legally removesBuell. This is a
   source-path finding with a postfix execution; no fabricated prefixed failure
   receipt or historical snapshot is claimed.

## Accepted checks

- Actual new Strategy deal resets current counts without losing last-own-round
  relief eligibility. Ordinary medium defeat still pays the published full6.
- Actual postcapture Richmond flight pays15plus3change of fortune once.
  An actual positively supplied Atlanta replacement adds nothing; supplied
  nondesignated Weldon adds exactly10. Actual SupplyResolver proofs are used.
- Friendly supplied Louisville is still outside the original Union states and
  is rejected as a national-capital replacement. A present capital cannot move
  voluntarily even to an actually supplied designated site.
- Valley8.42benefits only the one chosen Army/Corps, using an actual positive
  `loc_to` path to the controlled Valley. A second force pays real forage.
  The7→5→4source example recomputes forage after normal attrition.
- The two OOS attrition cases explicitly stipulate ordinaryOOS in those named
  constructed positions. They do not treat failed positive searches as negative
  supply proofs. Positive Valley/destination/source paths use the real resolver.
- Defender approach exclusion also reaches the ultimate source's required
  second-resource path; a new actual alternative route is proved withRichmond
  excluded. Whole-Dover-port control cannot certify its westernTennessee bar;
  the exact current edge ID reaches the directional oracle.
- New public event flags and return tracks retain actual consequences. The
  redacted policy view does not expose opposingEmancipationqualification or
  future dice/general RNG. The own-held eligibility flag remains available.

## Remaining limits

This is the same engine/runtime with an independent expected-behavior author.
No completed game, physical test, complete negative LOC proof, browser run or
strength result was performed. Transfer relief5.62, full general reorganization,
caller choices, unmodeled military branches and end-to-end chronology remain
separate integration work. The inherited unresolved coastal8.3/9.2forage ruling
remains explicit; it was not resolved by these tests.
