# Pass 04 independent event-guidance review

## Coverage and method

Read all130 original policy guidance rows, their windows/selectors/global guards, and all130 retained module XML event descriptions. Compared exceptional timing and source restrictions against official2024 sections4.21–4.65,5.72, and retained publisher card-list entries. This is substantive static decision-guidance review, not execution of130 effects or a complete legality oracle. Independently displayed module faces3,69,71,75,78,100,101,107,123 and rendered official2024 rulebook page15. Prior visual reviews are distinct and not counted as new work. A coverage receipt records input hashes and all130 row IDs.

Sources: [official2024 rules](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf); [publisher130-card list](https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf); actual supplied VASSAL3.5 faces. The [historical official Q&A](https://forthepeopleqa.wordpress.com/qa/) was freshly opened on25November2026; no Personal Advisor clarification was found there, and its2014-current label remains stale.

## E01: missing public-hand gate in Forward to Richmond checklist

**Classification:** confirmed guidance omission, with potential illegal-event impact if the operator relies on the abbreviated entry. This is not a demonstrated engine violation: the global rules-precedence guard still requires actual legal play, and there is no complete event engine.

**Expected:** official2024§4.65 prohibits Confederate EC play when Union has no card to discard. Section4.61 also requires an eligible Union Army within four spaces;§4.63 excludes a default-commander Army.

**Observed:** `data/event_policy.json` card3 guidance (baseline line137) names an eligible Union Army and a desirable forced advance, but does not state the nonempty Union-hand prerequisite. `FORCED_RICHMOND` selector likewise omits it. The cardface describes drawing/discarding from the Union hand, but the explicit no-card prohibition is in the rulebook. The entry is therefore especially likely to miss this rule-only gate.

**Reproduction:** Confederate holds3, a Union Army with a regular commander is within four spaces of Richmond, a forced march would expose Washington, and Union has zero cards. The abbreviated choice condition is strategically true, but EC is prohibited. Use ordinary legal OC instead; no random card, no forced extra Union round.

**Smallest fix:** add to card3 guidance: Confederate requires a nonempty Union hand as well as the eligible nondefault Union Army within four spaces. Mention this public-count gate in the selector or central event checklist. This uses public information and does not inspect identities. Preserve the one-card-random-discard/forced-next-round exception when legal. `evidence/pass04/events_gate_fixtures.json` records exact boundary cases as manual expected outcomes, not executable game-engine results.

## E02: another XML omission, policy already correct

Card69's actual module face and publisher list offer blockade+1 OR amphibious+2. Its XML transcript only gives blockade+1. The original policy already offers both legal alternatives. Card71 has the same XML issue already identified in the previous pass. Add69 to the source-discrepancy inventory; do not change correct policy or claim a newly fixed event effect.

## E03: casualty-risk reminder consistency

Actual faces75,100,101 all expose the commanding general to casualty in the stated battles. Only101's original guidance explicitly reminds the operator. This is an optional consistency improvement, because global actual-card effects already apply and the battle model expressly excludes leader casualties. Add the reminder to75 and100 or the shared concentration selector. Do not fabricate a numerical casualty allowance in the battle gate; retain its conditional scope.

## E04: unresolved Personal Advisor reading, no change recommended without clarification

Face78 says either player and refers to ANY non-commanding general. The original guidance says only own printed-eligible generals. Historical Q&A does not clarify this wording. The historical purpose and ordinary command procedures favor the own-side reading, but the bare sentence can prompt a question about an enemy subordinate. This audit does not assert enemy removal is legal, does not classify the existing policy as a confirmed defect, and recommends recording the question rather than granting a new assassination power. The card itself remains the physical authority with current official clarification when obtained.

## Remaining limits

No new illegal-event execution has been demonstrated. General partial fixed-quantity placement remains unresolved and conservatively handled. Card114 geography remains edition-specific. All card source conditions still require the physical card and board. This review does not establish campaign strength, complete legal candidate enumeration, a2024 physical-deck face match, or that every policy choice is strategically best.

## Snapshot provenance and independent postfix review

The original semantic read began with durable-v4 event policy `7b4fc961013a94d12a2816f83cfa24fa4493e17da5421877de26da8e8f88c0a3`. Root was already correcting the main file when this reviewer wrote the initial receipt; its `dfd416...` hash is a live intermediate close-time hash, not a frozen all130-row baseline. The v4 ZIP retains the original baseline. This audit does not claim frozen all130 execution.

Independently rechecked the six changed rows3/53/54/55/75/100 and FORCED_RICHMOND after integration. The first correction accidentally added a supplied-only requirement to Forward to Richmond. No such general gate exists in4.61–4.65; this would allow an isolated Army to evade a compelled move. The reviewer rejected it and root removed it before packaging. The resulting public-hand, within-four and nondefault restrictions are supported. Ironclad rows now correctly distinguish denied riverine passage from Union land crossing. Added casualty reminders match actual faces75/100. No new defect found in those final changes.

Postfix-reviewed live policy SHA256: `36356199032e5daf92c0b53d6894fc6d4312819bf0a6d6a8dc78a0846c3d2270`. Targeted content assertions pass; these are documentation-contract checks, not actual event execution or games.
