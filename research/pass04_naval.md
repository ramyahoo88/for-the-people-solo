# Independent naval boundary audit — pass04

Audited the actual current `docs/DESIGN_SPECIFICATION.md`, `docs/FORCE_PROCEDURE.md`, `docs/REACTIONS.md` and relevant event guidance against GMT's 2024 rules, especially 4.32,6.1–6.8,7.62,11.1 and12.2/12.8. Source PDF SHA256: `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`. Reopened the official URL on25November2026 and visually checked the retained printed page26, including Dover commentary and gun-running/assault columns. No main files were modified.

## Verdict

No confirmed rules violation was found in this bounded audit: the procedure repeatedly makes actual movement permissions and printed events prerequisites. This does not establish full naval legality or strategic strength. The policy has no route graph and depends on the operator checking the board.

Two improvements are recommended, both explicitly **policy/usability improvements**, not corrections of a demonstrated illegal instruction:

1. **Separate riverine passage from land crossing.** Event guidance for ironclad cards53/54/55 says “Union access across a key river.” An operator could read that as forbidding Union land movement. At Dover, an ironclad blocks passage beyond the port but does not prevent a Union land crossing from Paducah or McKenzie. A fort affects those entries differently. Smallest wording change: replace that phrase with “Union riverine passage past the placement; an ironclad does not prohibit Union land crossings.” The existing IRONCLAD selector's generic instruction to trace the real rules remains binding, so this is ambiguous wording rather than a confirmed illegal result.

2. **Acknowledge gun-running risk when choosing between otherwise comparable plans.** The existing attack gate is deliberately conditional on battle occurring. Consequently an ordinary gun-running route with a perfect conditional landing has only18/36 complete-operation success, whereas a direct landing with24/36 prospects reaches its objective more often. Present policy warns not to assume survival but does not resolve this comparison explicitly. Recommend a narrow tie preference: between otherwise equal objectives/plans, prefer the higher probability of actually reaching and securing the objective, including a required gun roll. Do not silently change the battle thresholds into operation thresholds; that would be a separate strategic policy change requiring tests.

The retained probe enumerates16 conditional combinations (four gun modifiers times four supplied favorable-battle counts). Each has216 gun/battle triples. These are small probability calculations, not naval battle simulations or campaign results. No new difficulty or resource bonus is proposed.

## Compact reminder proposed for the printed procedure

The reminder should point to the actual rules for quantities and permissions rather than become a second rulebook. Separate ordinary Union, Confederate one-SP riverine and special Army moves; declare the mode before tracing a route. Distinguish a coastal-fort bypass, an ironclad blockage, a single gun-running attempt, arrival ending movement and later PC/SW consequences. Campaign usage is a piece ledger, including cancelled activations. A successful landing does not by itself imply resource-destruction PC or the one-time Mississippi award.

## Retained concrete boundary positions

`evidence/pass04/naval_boundaries.json` contains12 hand-checked, source-referenced boundary pairs. They are constructed declarative inputs and expected rulings, not outputs from a legal-action engine. The central map-sensitive distinction uses the official Dover example; other pairs isolate capacities/windows and stipulate an otherwise legal route. Current code cannot automatically prove those stipulations.

## Limits

No full-map route search, all-port coastal audit, all130event playthrough, actual battle-strength calibration, physical timed play or complete campaign was performed. The probability probe assumes the supplied battle fraction is correct and independent of the gun roll; successful gun-running itself causes no attrition. It does not model post-loss extra SP, leader casualties, return-space organizational consequences, naval retreats, unknown response cards or future turns. A direct-versus-gun comparison is an original policy experiment, not an official recommended strategy.

Official source: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
