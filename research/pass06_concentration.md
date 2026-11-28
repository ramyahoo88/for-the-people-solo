# Pass06 adversarial concentration review

## Result

No additional confirmed policy defect was found. The ordinary Army15SP goal can increase conditional attrition relative to retaining a dispersed force. This is a real resource tradeoff, not proof that concentration is wrong: a stronger Army can accomplish something before the later AttritionPhase, and no future hand or sequence has been modeled. The current default is explicitly provisional and protects higher-priority needs and actual source support floors. No new rule is recommended from this counterposition alone.

## Named original late-game component

Spring1864 Campaign, a normally performed full ReinforcementPhase (not the first-turn1864 scenario shortcut). Nine of the eleven original Confederate states are already Union-controlled; Tennessee and Virginia remain Confederate controlled. There are no returning CavalryBrigade infantry, MO/KY are Union-controlled, and all four blockade zones are closed. The ordinary state reinforcement formula is max(0,9−9−MississippiReduction)=0 for either0or1Mississippi reduction. No blockade SP is received; the four closed-zone penalties total8SW. With supplied CSA100(−), that gives92(−). State-control losses and any one-time Mississippi award are already past effects, not newly repeated here. The remaining undestroyed Tennessee resources mean the all-resources/all-ports automatic victory is not triggered merely by these assumptions.

The compared component has a supplied existing Army commanded by Polk with2infantry in friendly Nashville,TN and6infantry without generals in friendly Clarksville,TN. The Army was created legally earlier and has since declined below5SP; that does not require its destruction. There is no cavalry, elite unit, pending forced march, immediate capital/Army crisis or higher-priority unmet donor need in this component. Other actual forces and protected needs are outside this local comparison; they are not assumed to vanish or become arbitrary donors. No current or future human hand identities are used. The Nashville Army is stipulated to be the ordinary public phase concentration objective, without an independently quantified smaller infantry deficit. This designation is an input to the narrow comparison; no objective generator or guaranteed future activation is claimed.

Nashville and Memphis are friendly, undestroyed5-value ResourceSpaces. The friendly land supply chain is Nashville–Franklin–Dover–McKenzie–Humboldt–Memphis. A friendly fort at Dover denies the relevant Union naval control for the crossing. This fort is not moved or counted as infantry. It may be ungarrisoned for this local arithmetic. The two resource endpoints support the actual8.2 requirement that a Confederate ultimate supply source connect to another undestroyed resource/open port; Nashville is not treated as an isolated self-sufficient resource.

The strategic transfer into the existing Army uses Clarksville–Dover–Franklin–Nashville. Rule10.21's special Army receipt can use the actual friendly/neutral LOC; this route does not need to be an all-rail ordinary strategic route. No general or CavalryBrigade moves. All spaces and the Dover connection are taken from the actual supplied module map, not geometric proximity.

**Retracted preliminary map inference:** This reviewer misread the broad crop and initially inferred that Clarksville–Nashville lacked a direct land edge. Root independently read the exact same original ZIP/member (fullSHAbe718632…) and a tight crop (2860,1645,3010,1745) clearly showed the direct rail with two full perpendicular ties and a third partial tie. Official5.26 also directly describes that move. The river-only hypothesis is retracted; there is no demonstrated edition/file conflict or defect in the older direct-route examples on this basis. The local concentration comparison remains valid: it uses the separately visible Clarksville–Dover rail and Dover–Franklin–Nashville road, plus the Nashville–Franklin–Dover–McKenzie–Humboldt–Memphis resource chain. No main project rule was changed from the mistaken inference.

The position is an original deliberately extreme late-game component, not a reconstructed reachable campaign history or a claim about common frequencies. Actual public threats, the rest of the board, legal phase membership and all routes remain manually certified inputs; no full graph or complete phase allocator is implemented.

## Concentration versus dispersion

With no smaller quantified deficit, the ordinary concentration goal requests13additional infantry at Nashville (15−2). Only Clarksville's6unprotected infantry are in the compared donor set. The actual Confederate strategic limit is7, so the concentration instruction transfers6, leaving Army8/Clarksville0 and1unused strategic capacity. It grants no units or card actions.

If those two stacks remain supplied and unchanged through the Strategy rounds until normal attrition:

| Alternative | Nashville Army | Clarksville | Strategic SP moved | Conditional normal attrition | Total SP after attrition |
| --- | ---: | ---: | ---: | ---: | ---: |
| Retain dispersed |2|6|0|1|7|
| Concentrate available donor |8|0|6|2|6|

This is a one-SP conditional attrition cost. It cannot establish a campaign disadvantage because no intervening maneuvers, enemy attacks, events, force exchanges, PC gains or eventual supply changes are simulated. In particular, the policy must not inspect the unrevealed Strategy deal to decide that all infantry will certainly remain idle. A new default stopping at6SP solely from this calculation could understrengthen a useful operation, so it is not adopted.

## Existing rule guard control

Change only the donor composition: Clarksville6now contains the already-known regular generals Bragg,Hardee andPemberton, with no fort. Under5.29 the stationary stack needs at least2SP (G≤S+1, and no unsupported general-only stack). Strategic movement cannot take these generals. The maximum removable donor surplus is4, so the policy's existing official-support guard leaves2atClarksville and produces a6SPNashvilleArmy, using4of7capacity. Conditional future attrition is1total. A naïve transfer-all implementation would strand the generals; the current text expressly excludes it. This is a source-floor control, not proof that4is strategically optimal.

The broader capital/supply-emergency protections also precede ordinary concentration in the current text. Their numeric defensive need is externally quantified; this review does not invent a general defense oracle or claim those priorities always identify the best emergency response.

## Reproducibility and limits

Run `python3 scripts/pass06_concentration_probe.py`. Receipt: `evidence/pass06/concentration_results.json`; retained output: `concentration_probe_output.txt`. The script checks two normal-arrival formula branches, the four-zone SW arithmetic, three stated allocations, SPconservation,7SPstrategic limit, Army15cap, general-support control and the conditional attrition totals. It does not generate or prove the stipulated legal board/LOC, implement an entire allocator or model any intervening play.

Sources read: official2024 rules5.29,8.2,9.1,10.21–10.23,10.42–10.54,12.1.1,17.22; currentFORCE§I; original module map `images/FTP map-2014C BR.png`, SHA256 `be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`. Map was visually inspected in a temporary crop; no commercial art is added to the deliverable. Named general availability/side/non-cavalry identity is retained in `data/module_generals.json`.

No full campaign, strength trial, holdout experiment, physical playtest or empirical timing measurement was performed. The main policy/files were not edited by this reviewer.
