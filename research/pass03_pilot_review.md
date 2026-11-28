# Independent review of the restricted generated-turn pilots

Scope: the candidate provider and execution in `scripts/pass03_generated_turns.py`, its report/plan/receipt, retained seeds32001/32002, the actual card-text metadata, and relevant GMT2024 rules. This is a bounded source and ledger review. It is not an independent full-map legality engine, a strength trial, or an audit of every possible candidate in the real game.

## Result

No confirmed rules violation was found in the reviewed retained pilots. Their report appropriately describes a restricted provider and development fixtures. The two sequences are genuinely selected through `policy.choose`; the script does not assign a desired selected action or copy the official example's play order. Each action is regenerated from current public board, own hand and current Dispatch, applied, and then the next decision is made from the changed position.

Read-only independent ledger checks are in `research/pass03_pilot_assertions.py`. One test exercises the two fixed records with multiple explicit accounting assertions; it passes. This is not an additional simulated game count.

## Card use, information and action economy

The starting infantry dictionaries match the printed Spring1861 setup (Union19, Confederate13), with normal four-card hands, Union initiative and no first-turn reinforcement phase. The selected hand identities are an ordinary legal printed-example deal; using them does not prescribe the action order. All eight selected card identities are unique, actually held and removed from the correct hand. EC/OC use is separate. #43 and#68 used as OC remain discards; #42 is permanently removed only in seed32002 where its event is played.

The actual source text for#12 is a three-point Union SW loss, so that event does not secretly remove a human hand card. #29 permits the specified two placements/flips in eligible Border State spaces; #44 permits its West Virginia placements/flips; #43's Kansas City unit and#68's blockade increase are their actual options. The provider's two/three distinct-destination checks are conservative declared-profile choices, not a demonstration that partial fixed-quantity events are universally forbidden.

`candidates` has no opponent-hand or future-deck argument. The wrapper passes only the active faction's hand and a copy of public board to it. The controller receives the public opposing card count. The redaction assertion substitutes the opposing identities and compares candidate objects. Retrospective private hands in JSON are reproduction evidence, not input to the opponent's policy. This is a useful boundary check; it does not prove every future provider will maintain that boundary.

## Reviewed board and phase permissions

OC placements offered by this provider are neutral eastern Kentucky/West Virginia spaces. Enemy occupied spaces are excluded; no fort can be built in these pilots, and the initial enemy fort at ColumbusKY is excluded from political targets. No Missouri political action or western-Kentucky target is offered. These omissions are stated restrictions on the provider, not new restrictions on the player or bot rules.

The one permitted Division subroute is the published ColumbusOH-to-WheelingWV connection. It moves one actual infantry, no general, with a real affordable OC; no pickup is performed. Wheeling must remain neutral/friendly and free of enemy infantry. Its arrival is not treated as immediate political control. No supplied response card in these hands modifies this move, and the published initial enemy generals are not ordinary adjacent interceptors into that subroute. This confirms this specific declared route, not a general map resolver.

The supply assumptions are transparent: existing starting lines remain externally grounded, Missouri is untouched, and western Kentucky is excluded to preserve the initial Confederate chain. The script's universal `in_supply=True` phase calculation would be unsafe on an arbitrary position; it is justified only by this fixed provider's stated unchanged LOCs. Expanding targets/movement requires re-auditing those assumptions.

PC step1, first Border State control and Spring's no-Fall/no-Emancipation step3 precede attrition. Both retained pilots have at least four actual Union WV PCs before conversion. The phase then converts WV and awards its real5SW; it does not invent a separate bot reward. Both pilots reach Union97(-) before that award, hence104(+) after the +2 fortune change. Confederate SW remains100(+). No Kentucky conversion occurs. Ordinary attrition removes one Union SP from Washington's five and one Confederate SP from Manassas's three, giving totals18/12. Both hands are empty; no full campaign ending is inferred.

## Reproducibility and remaining limits

The reviewed receipt names policy `cf4ec0c47ab54ec546aa0d70c9e86645015e0af420666cd27197da2ab3b227da`. The script captures its policy hash at import and checks it again at the end, rejecting concurrent policy edits. The plan retains the earlier source version, exploratory outputs and an explicit amendment. Seeds and hands are unchanged. Each record is repeated canonically within the invocation. These are exploratory development results, not an untouched confirmation sample.

Root is making separate non-pilot guard changes and will preserve the old receipt before a fresh rerun; that new execution's hash/parity must be checked independently of the retained receipt reviewed here.

Important omissions remain: military attacks, commanders, forts, most movement routes, most event families, Campaign/response choices and unrestricted political combinations. One packed political proposal per state/card plus the forced provider omissions can determine which strategies are visible. Neither WV conversion in both seeds nor the final SW margin supports a faction-strength or human win-rate claim.

Python Dispatch seeds use the harness's own shuffle implementation. The helper's separately tested JavaScript shuffle need not produce the same sequence for the same numeric seed; these pilot seeds alone are not an app-session save/reproduction format. No cross-runtime seeded-deck identity was established in this review.

Reviewed provider SHA256: `69b5a72a559c16470d97bbc1f1393088c1ffc35da757128b8fd2d382d413e6c8`.

Primary authority: GMT2024 rules2/3/4/5.41-5.42/9/11.3/12.1.3/12.4 and the actual supplied Strategy card faces. No browser, complete campaign or physical playtest was performed for this review.
