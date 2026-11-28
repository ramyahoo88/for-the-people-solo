# Formation-shortlist counterexample

This is an exploratory, constructed legal-position counterexample to a paper search heuristic. It is not a complete game, an official scenario, a win-rate estimate or a proof of optimal play. The participating force, route and supply conditions were hand checked using the actual supplied map, the supplied general faces and the 2024 rules. No complete reachability history from the 1861 setup has been reconstructed.

## Frozen inputs and source grounding

`evidence/pass03/formation_fixture.json` contains the complete local input profile. Preliminary hand calculations and exact combat queries preceded the saved fixture; this is disclosed exploration, not a fresh statistical confirmation. `formation_baseline_excerpt.json` retains the paper selection rule and source fingerprint before any parent revision.

Use a later position in which all named Union leaders coexist. McDowell already commands an Army before Grant and Sherman join it. Existing Army command remains fixed until legal relief; Grant's higher political rating does not automatically replace McDowell. Any earlier formation penalty is already part of the constructed position, not waived by this exercise.

| Eligible attacking force | Starting space | Infantry SP | OC needed | Actual offensive contribution |
| --- | --- | ---: | ---: | ---: |
| Banks Corps | Bowling Green, KY | 6 | 3 | 0 |
| Burnside Corps | Franklin, TN | 3 | 2 | 0 |
| Army under McDowell, Grant and Sherman subordinate | Clarksville, TN | 5 | 3 | 1+3+3=7 |

The target is Nashville, defended by Polk with three infantry, no Army marker, fort, cavalry or elite unit. Its resource/capital asterisk protection applies. The actual objective is to dislodge Polk and occupy with infantry; immediate Army-only PC conversion is **not** required. If immediate Army conversion were the task, the other formations would fail the ability-fit filter and this would not be a counterexample.

All three direct entry links are visible on the supplied 2014 map: Bowling Green-Nashville, Franklin-Nashville and Clarksville-Nashville. Union river-crossing permissions permit the entries because Nashville has no enemy fort. No other eligible enemy interceptor is adjacent. The stated response profile is that the defender stands and plays no interrupt; the bot does not inspect the human hand.

All participating forces are in supply. A Union-controlled, one-SP fort at Dover and an unobstructed Cumberland/Ohio route to Union Cairo supply the Union origins through actual friendly connections. Each attacker can trace at the battle through a different friendly adjacent origin, not only its entry-origin space. Confederate-controlled Nashville-Murfreesboro-Tullahoma-Chattanooga-Missionary Ridge-Dalton-Kingston-Atlanta provides the defender's land LOC; a Confederate fort with one infantry at Chattanooga denies Union naval control at its Tennessee crossing, and Atlanta remains an unspent ultimate resource. The two distant garrison SPs do not become part of a moving package. The fixture does not infer edges from coordinates.

The hand includes actual 3-OC card #12, which the Union can use as OC without firing its Confederate event. Each operation would spend one actual card; no extra move, event, SP or SW is supplied. A three-card remaining hand is a normal mid-turn hand, not an extra deal.

The six relevant provided counter faces were visually inspected: Banks 3/0, Burnside 2/0, McDowell 3/1, Grant 1/3, Sherman 1/3 and Polk 3/0 for strategy/offense (Polk defense is also0). All exact source members/hashes are in the fixture. This verifies the supplied-component profile, not every possible 2024 printing. No optional general ability is used.

## Why the attack modifiers are lawful

Each Corps is within its six-SP capacity and has only its active general. The Army contains five infantry and three generals, within its SP/general cap. Its commander is McDowell; Grant and Sherman contribute as the two legal subordinates in an Army versus a non-Army battle under7.43. The Army-to-Army cavalry-intelligence penalty does not apply. All ratios are below3:1, so none receives a force-ratio DRM. Both sides are supplied, the defender has no fort and no interception occurs. Polk's defensive rating is0. The final attacker DRMs are therefore0,0,7 and the final defender DRM is0 for all three alternatives. Each battle has6-19 total SP and uses the medium CRT.

References: 5.14,5.22-5.23,5.33,6.24,7.43-7.44,7.53,8.1-8.3. Temporary map/counter review images are under `tmp/` and are excluded from deliverables.

## Exact conditional result

`scripts/pass03_formation_probe.py` retains all36 die pairs per force using the existing scoped battle evaluator. The source/profile hashes and full outcomes are in `evidence/pass03/formation_results.json`.

| Candidate | Surviving occupation pairs | Passes press18, normal24 or cautious27? |
| --- | ---: | --- |
| Banks,6SP,finalDRM0 | 6/36 | No |
| Burnside,3SP,finalDRM0 | 6/36 | No |
| McDowell Army,5SP,finalDRM7 | 36/36 | Yes, all three |

The baseline first chooses Banks as the largest formation. Its second choice is the cheaper Burnside Corps. Both fail every ordinary Dispatch gate, so the target can be abandoned without examining the smaller, better-led Army. This is a concrete search blind spot, not evidence that the human has a dominant whole-game exploit.

## Smallest bounded remedies

The parent's proposed two-candidate alternative works on this fixture: for a target involving combat, keep the largest first candidate and select the remaining formation with the best actual offensive battle package instead of the cheapest. Compute the actual legal contributions for that matchup; an impressive commander's printed rating alone is insufficient. Break equal package ratings by carried SP, then actual OC, then ordinary name order. Noncombat tasks keep the cheapest alternative. The two retained formation plans per target remain two; comparing legal leader packages adds an assessment cost, not game resources.

This change is **not** proven globally stronger. Different SP totals can change the battle column, and a cheaper adequate force may be more economical than a high-rating Army. A narrower alternative is to inspect one best remaining package only after the original two both fail their battle gate. That preserves all already-acceptable baseline decisions but permits one extra assessment in the failure branch. Do not describe this latter option as only two total formations evaluated.

The study compares the exact same fixed input under the baseline and the proposed second-combat-package rule. At each of18/24/27, baseline finds no qualifying inspected force and the alternative finds the Army. These are three threshold cases, not three independent games. They justify addressing this omission without artificial resources, while subsequent counterplay/administration tests should determine which bounded remedy is preferable.

## Side-effect countercase: do not always replace the cheap force

A second constructed position uses the same target, direct entry links and supplied public-control profile. Replace Burnside with Grant commanding four infantry at Franklin, and replace the middle Army with Sherman commanding one infantry plus McPherson and Thomas at Clarksville. Banks retains six infantry at Bowling Green. The names are unique. Sherman's Army may legally have been reduced to one SP while retaining its three generals: G=3 is within S+3=4. Sherman P5 is above the two subordinate ratings, and the actual offensive package is3+2+2=7. Grant's Corps costs1OC and has offensive3. The held ordinary cards include1OC#15 and3OC#12/#83.

The baseline cheapest choice is Grant: he ties Sherman's1OC activation but carries4SP rather than1. Against Polk's three SP at the protected resource, the mandatory defender3:1 force-ratio bonus applies against the one-SP Army: its final defender DRM is2, while Banks and Grant face0. The conditional surviving occupations are Banks6/36, Grant24/36, Sherman0/36. The high-rating Army fights a small battle and loses its only SP in all36 specified die pairs; a larger modifier is not enough to make it the better package. The Corps fights a medium battle. This is exactly why raw leader-rating replacement is not globally safe. The first exploratory secondary query incorrectly omitted that defender ratio bonus and reported6/36 for Sherman; the parent caught it, and `formation_regression_invalid_omitted_ratio.json` retains the invalid receipt. The corrected0/36 calculation supersedes it.

At press18 and normal24, baseline already finds Grant adequate. Always replacing him with the highest-rated remaining package would remove that useful choice. At cautious27 neither qualifies. The failure-only extra assessment preserves all of those baseline outcomes, while still finding the better Army in the first fixture. `formation_regression_fixture.json` and `formation_regression_results.json` retain this second case, and the same probe script reproduces both.

**Recommendation after the side-effect check:** retain largest-plus-cheapest as the ordinary two assessments. Only if both fail the voluntary battle gate inspect one additional, legal remaining offensive package, ranked by actual matchup-specific offensive DRM, then carried SP, OC and ordinary name order. Apply its actual battle-size/occupation gate; do not assume a high modifier qualifies. This permits at most three formations examined per target only in that failure branch. Keep already acceptable baseline decisions unchanged. This is a bounded local repair supported by these two counterexamples, not a claim that it discovers every strong alternative or optimizes the campaign.

## Limits

The36/36 is conditional on the specified battle occurring. It does not certify every approach, unplayed reaction, retreat, surrender, leader casualty, post-battle control effect or next human move. General-casualty windows from the high Army modifier are flagged by the component but not fully resolved. The physical game remains authoritative for those effects. No campaign, physical playtest, automated legal-action generator or human difficulty estimate was produced.
