# Pass07 independent movement-example review

Scope: inspect the actual module map and retained official2024 rules for one paper example and its related tactical fixture. No full map graph, route generator, campaign or physical trial is claimed. No main files were changed by this reviewer.

## Confirmed original mismatch

FORCE_PROCEDURE example1 starts Grant's six-infantry Army in friendly BowlingGreen, targeting unoccupied Confederate Nashville. Its route goes through Clarksville and converts both Clarksville and Nashville for4MP. The printed map also has a direct BowlingGreen–Nashville railway edge. With the example's no-interception/no-public-endpoint-threat and actual friendly origin LOC assumptions, direct entry plus Nashville conversion costs2MP, achieves the same target and passes the same light-package screen. The longer route is legal, but conflicts with the bot's shortest-legal-route/stop-after-objective policy.

The pass05 tactical position repeats a friendlyClarksville detour from BowlingGreen, taking3MP rather than the direct2MP. This does not change its declared policy priority alternatives or the96 ranking contracts; it does invalidate describing that route as the shortest policy implementation. Earlier evidence should be archived, then source/position amended transparently and receipts refreshed. A passing ranking test did not derive or independently verify its route inputs.

## Proposed Dover repair: map passes, supply premise needs rejection

The module map crop confirms Dover–Clarksville–Nashville and Dover–Franklin–Nashville land routes, with no direct Dover–Nashville land edge. The first route is rail/rail, the second road/rail; Armies receive no rail bonus, so both contain two movement entries. Lexicographic ascending order prefers Clarksville over Franklin when all other route fields tie. The one-SP Grant Army and five stationary infantry satisfy the stated organizational constraints.

However, it is not enough to declare Clarksville/Franklin/Nashville enemy-controlled and empty to require the intermediate conversion for supply. All three relevant Cumberland spaces are riverine ports. Official6.26 explains that without a Confederate fort/ironclad in Dover, the Cumberland ordinarily has Union naval control (subject to the described unusual Ohio-control case). Under8.12 Union LOC can pass through enemy-controlled navigable-river spaces with Union naval control, and8.2 makes a port under that control an ultimate Union supply source. Thus ordinary friendlyDover does not establish a need to convert Clarksville before supplying the Nashville conversion. Merely making BowlingGreen Confederate-controlled does not fix that supply premise either.

A contrived upstream/downstream fort/ironclad situation would require independently establishing real naval-control denial, valid origin LOC, all land restrictions and whether capture removes that blocker. This is unnecessary complexity for an introductory light-package example.

## Recommended smallest repair

Keep the original BowlingGreen position, move directly to Nashville, spend the conversion point, and stop:2MP. Leave five infantry at BowlingGreen and carry Grant/Army with one infantry only because the actual public threat screen passes. This preserves the example's instructional purpose—legal light Army, no invented garrison drops, actual activation and conversion costs—while removing the spurious supply-chain demonstration.

If a two-conversion chain is desired instead, select a separately map-verified inland chain whose intermediate enemy PC actually blocks its only LOC. Do not present the unqualified Dover variant as that example.

## Sources inspected

- Supplied module original map `images/FTP map-2014C BR.png`; temporary TN crop retained only under `tmp/pass07_example_review/` and excluded from the package.
- GMT2024 printedp17:5.26 Army conversion cost/supply before1864 and its illustrative longer conversion route (an illustration is not a shortest-route requirement).
- GMT2024 printedp16:5.25 Army land/naval/rail restrictions.
- GMT2024 printedp26:6.26 Dover/Cumberland naval-control explanation.
- GMT2024 printedpp34–35:8.1/8.12/8.2 LOC and Union river/ultimate-source conditions.

No new land connection was inferred from geometric proximity. Module coordinates were used solely to locate the actual printed lines for visual inspection.

## Post-fix review

Root applied the smallest direct-route repair. Current example1 uses the directBowlingGreen–Nashville edge, one entry plus one conversion (2MP), oneGrant/Army infantry and five stationary infantry. The actualLOC and no-public-threat conditions are explicit. No Dover or intermediate-LOC claim remains. The related pass05position and report also use the direct2MProute; its refreshed96priority contracts all pass, and the result now hashes the exact position file. The four earlier files are retained under `evidence/pass07/route_example_before`. Eight focused post-fix assertions pass; updated source hashes are appended to `evidence/pass07/example_review.json`. This review confirms the bounded textual/fixture repair, not general route generation or complete campaign legality.
