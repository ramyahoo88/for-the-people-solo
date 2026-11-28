# USA007 bounded pre-execution review

Frozen 25 November 2026, 18:35 UTC. The revised proposed Pope activation passes the bounded source, public-position and conditional-combat review: **46 checks passed, 0 failed**. No card was paid and no live action or die was executed by this review.

The sole position/hand input was USA's current own-public view, canonical hash `133b447db7e7243d30fdbcb6a9e61cb20f57b081549ee583d82c7018656864d1`. The frozen revised choice SHA256 is `aaa56d07d39b01f569324dd4602612532735cc0850aa51f3a23474b23b307fbd`. Copies, source hashes, all assertions and all conditional pairs are in `evidence/pass18/USA007_preplan_*`.

## Pre-execution correction

The original explanatory text allowed a possible Pope casualty in the unchanged six-to-one battle. Rule7.72 exempts the attacker from general-casualty rolls at odds of three-to-one or greater. I reported this before execution; the actor corrected the explanation while preserving the selected physical payload. A real event changing the battle must be assessed from its actual changed conditions, but the ordinary unchanged battle must **not** roll an attacker-general casualty. No engine correction or additional broad test run was needed.

## Selected activation

Card13 is the only actual held card with enough OC to activate Pope's Strategy2. Its Confederate event is not triggered by this OC use. Pope is neither the Army commander McDowell nor the protected highest-political subordinate McClellan. Every other Washington general has political rating above Pope's4, so no origin companion is eligible. Taking six infantry leaves the Army at Washington with five infantry and five generals, within5.29 and the policy's capital guard.

The three recorded edges are real, available ordinary land connections: Washington–Frederick (`east:0089`, road), Frederick–Harpers Ferry (`east:0017`, rail), and Harpers Ferry–Winchester (`east:0091`, road). This spends three ordinary movement spaces and earns no exclusive-rail bonus. The Grafton–Harpers Ferry B&O line is not an ordinary Strategy-round alternative.

Frederick's existing Union infantry blocks Confederate interception into that space. Harpers Ferry and Winchester have no actual eligible adjacent Confederate general-led force. Manassas is adjacent to neither. This establishes absence of an ordinary adjacent interception into the recorded route; it does not establish absence of a legal held event.

Attacker battle supply is established through the actual friendly approach at Harpers Ferry, then Frederick–Baltimore–Wilmington DE–Philadelphia's north-exit rail. The projected occupation also has this LOC without placing an immediate PC. The defender's LOC excludes Harpers Ferry and instead uses Winchester–Strasburg–Manassas–Culpepper–Gordonsville–Hanover–Richmond. Richmond remains connected to the second undestroyed resource at Fayetteville NC through Petersburg–Hickford Jct–Weldon–Raleigh. Thus no out-of-supply DRM or Shenandoah attrition-only supply substitution belongs in the unchanged battle.

## Independent conditional CRT calculation

I transcribed the medium columns from the primary rule7.10 table and checked their per-pair raw results, formal winner and survivors against the older separately transcribed `src/combat.py`. I did not use the new `src/simulation/battle.py` to generate these forecasts. The selected row contains36 ordinary die pairs; the five bounded forecasts together contain180 conditional pair evaluations, **not180 played battles or games**.

| Conditional encounter | SPs | Final DRMs, attacker/defender | Surviving formal attacker wins |
| --- | ---: | ---: | ---: |
| Selected Pope–Winchester | 6/1 | 5/0 | 36/36 |
| Pope–Manassas | 6/7 | 1/2 | 9/36 |
| Burnside–Manassas | 5/7 | 0/2 | 4/36 |
| Deliberately optimistic Pope–Richmond bound | 6/2 | 3/4, protected | 8/36 |
| Burnside, successfully intercepted at Strasburg | 5/6 | 0/6 | 0/36 |

The selected total of seven SPs uses the medium table. Six-to-one is below the ten-to-one overrun threshold. Pope's offense1 plus the ratio DRM4 produces5; the supplied leaderless unfortified defender has0. Every ordinary pair formally wins, eliminates the one Confederate infantry and leaves five Union infantry. The18/36 gate therefore passes. Actual response windows and real dice must still be resolved; this is not a complete-operation probability or immunity to an event.

The conservative Burnside route rejection has a concrete legal interceptor rather than a fictional seven-SP moving Corps. A Manassas package can move six infantry with J. Johnston and one regular companion, leaving one infantry with the other two generals. This uses5.81's capacity/organizational exceptions and satisfies the Corps two-general movement cap and the source's5.34 support requirement. Moving only one general with six infantry would strand three source generals and is not the validated package. The tied highest political ratings permit J. Johnston's actual defense2. Its successful interception adds2; Burnside's hostile Franklin/Staunton approach adds the actual out-of-supply2, yielding the stated conditional0/6 rejection. The review does not assume a successful interception die or an enemy card.

No PC is placed by this Corps' entry, no resource/fort effect applies at Winchester, and a medium battle gives no large-battle SW. Any later Winchester PC and valley/state consequences require their actual separate play or phase. Voluntarily stopping at the recorded objective adds no movement or action.

## Provenance and limits

I authored the response and Campaign services, so the interception/response portions are **not an independent algorithm audit of my own source**. I did not author the military, new battle or legacy combat module. This review uses primary rules, current public pieces, source-map edges and independently transcribed CRT columns; it does not execute either response policy or the new battle resolver.

No private snapshot, opposing hand, future choice or RNG was inspected. No live replay, completed game, win rate, exhaustive all-map policy optimality proof or physical playtest is added. Enemy event branches and changed-force inputs remain actual execution responsibilities. An initial exploratory reader incorrectly addressed the public wrapper before selecting its `view` member; it was corrected without simulation or artifact mutation and is retained as an audit-harness error in the receipt.

Frozen receipt: `evidence/pass18/USA007_preplan_review.json`. Reproducer: `python evidence/pass18/USA007_preplan_check.py`. This is a bounded pre-plan check, not a project-wide test count.
