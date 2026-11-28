# Pass 10 — primary-source edition compatibility check

Checked 2026-11-25 UTC. Scope: the declared `GMT2024-core-130-actual-cardfaces` profile used with the supplied VASSAL 3.5 source. This is a bounded source audit, not component certification or a new legal ruling. No main data, policy, packet or output files were changed.

## Finding

**No additional specific 2024 map-topology or card-effect change was confirmed in the primary sources retrieved during this pass. That is a research limit, not a finding of full parity.** Keep the actual-card conditions and the seven recorded boundaries (#39, #40, #42, #69, #71, #102 and #114), the existing 2014-to-2024 rule concordance, and the explicit optional-rule settings. Do not label the module's 2014 bitmap or 130 card faces as fully matched to the 2024 physical printing.

One additional component correction is now supported by a direct primary document: GMT's **2024 errata-counter manifest identifies a misspelling on the Schofield leader counter**. It does not state a rating or ability correction. This upgrades the spelling correction from the prior community-only note; it establishes no new mechanical limitation for the present profile.

## Primary evidence and its bounds

| Source | Exact URL and date | What it establishes |
| --- | --- | --- |
| Current GMT product page | https://www.gmtgames.com/p-1161-for-the-people-25th-anniversary-edition-2nd-printing.aspx — accessed 2026-11-25; page lists publication years 2000/2006/2015/2024, without a dated change log | Lists 130 cards and a Terry Leeds mounted map. Links 2024 rules, 2014 rules and a **2006** card list. It now describes a forthcoming 25th Anniversary **second printing**, with a general errata-correction promise. Neither that promise nor the old card-list link certifies 2024 physical faces. |
| GMT Rules of Play, 2024 Edition | https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf — cover/copyright 2024; production footer 2023-11-17; accessed 2026-11-25 | 48-page edition, 130-card inventory (p.2); core rules and explicitly optional rules. The local PDF SHA-256 is `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`. This is the declared rules authority, not a complete image set of the new map/cards. |
| GMT 2024 replacement-counters page | https://www.gmtgames.com/p-1122-2024-replacement-countersheet.aspx — accessed 2026-11-25; undated body | Includes For the People among games corrected and directly links the manifest below. |
| GMT errata-counter manifest | https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/GMT_2024_ErrataCounters_manifest.pdf — copyright 2024; PDF creation/modification 2024-10-15; HTTP Last-Modified `2024-10-23 20:12:56 GMT`; accessed 2026-11-25 | The sole For the People entry is Schofield's name spelling. PDF SHA-256 `83ecc1b6c01eea34680d4b20cdd2c1863371ffd913e26ab47f458aab9336d1d8`. Download and text extraction succeeded; the web parser could not open this asset. |
| Historical GMT 2006 update | https://www.gmtgames.com/nnfp/ftp2_main2006.html — explicitly dated 2006-02-26; accessed 2026-11-25 | Describes twenty then-new optional cards, numbered 111–130, and revisions to older cards. This is historical 2000-to-2006 information, not evidence of a 2014-to-2024 card redesign. The present all-130 profile is explicit; the historical wording does not require silently removing those cards. |
| Publisher-linked 2006 manifest | https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf — labeled 2006 by current GMT page; previously inspected locally | Remains the comparison source for card OPS/alignment and the already recorded face/list differences. A 2006 manifest cannot itself establish complete 2024 card wording. |

## Optional rules and core permissions

The current profile's four separate false settings remain appropriate for an explicit baseline: optional general capabilities (5.67), cavalry replacement counters (p.20), Railroad Logistics (19) and Operations Queue (20). Their presence in a module or counter inventory does not enable them.

Do not interpret “optional general abilities off” as disabling every named general's core permission: 5.67 explicitly preserves McClellan's ordinary special naval ability in 6.15a. The existing rule concordance also remains necessary for the core Aquia Creek/Potomac, reinforcement, command-density and other 2024 clarifications. These are rules requirements already recorded in `rules_audit.md`, not newly proven map edits. The normal dated rail construction in 5.93 is also a core map-state rule, distinct from the optional section 19 logistics variant.

## Map and printing claims that remain unverified

The current publisher page and rulebook establish that a new/double-sided board exists; they do not supply a verified complete movement graph or show that every line, blue river bar, port designation, resource value and name on the module bitmap matches both board faces. The module has no adjacency graph. No topology change should be invented from the new-art announcement, and no parity should be inferred from it.

Searches found secondary reproductions of the original fourth-printing announcement describing new map/box art and correction of known errata. They are useful discovery leads, but were **not** substituted for a retrieved primary fourth-printing change log. The historical GMT URLs `p-853-for-the-people-4th-printing-25th-anniversary-edition.aspx` and `p-1001-for-the-people-4th-printing-mounted-map-and-3-box.aspx` returned 404/inaccessible results in this pass. The GMT 2024 releases index still lists the latter product, which does not restore its missing detailed page. The product-linked old designer Tripod site was inaccessible. No publisher/designer 2024 card-face replacement list, complete current English card-face set or explicit map-edge errata list was obtained. These unsuccessful searches cannot establish that no additional official ruling exists.

## Recommended support statement

> This development profile uses GMT's 2024 core rules with all 130 supplied Strategy-card identities, the actual physical card's conditions, and the listed optional rules off for both sides. The source module bundles 2014 rules and map artwork; known face/transcription differences are recorded. Full equivalence of the module's map and card artwork to the 2024 physical printing has not been verified. Use the official rules, applicable verified corrections and actual game components to resolve play.

This statement permits the current paper-policy work without promoting two-field manifest checks, partial face inspection or an unmodeled map into a claim of complete 2024 conformance.

## Reproduction and retention

The counter-manifest PDF was downloaded only to `/tmp/pass10_edition-counter_manifest.pdf`, then inspected with `pdftotext -layout` and `pdfinfo`. No commercial source asset was added to public outputs. `evidence/pass10/edition_sources.json` records source identity and the bounded conclusions. This pass ran no games, simulations or rules-engine tests.

## Postfix review — 2026-11-25 UTC

Reviewed the actual current §1, force-procedure §C and profile after the root edits. **No edition overclaim or optional/core misclassification found in these changes.** The user-facing baseline now states all 130 identities, actual physical conditions, 2014 module assets, all four options off and unverified full physical parity. The force paragraph preserves core 6.15 Army naval permissions with actual Campaign costs/conditions and includes dated 5.93 construction. These classifications agree with the official 2024 source: 5.67 does not disable 6.15a, and 5.93 is a core rule.

The Schofield entry records only the publisher-confirmed spelling correction and does not alter or certify leader ratings. The raw `Scofield` record, sprite identity and `current_edition_verified: false` remain. Its current file hash exactly matches the earlier deterministic-extraction receipt. The profile still labels land-fort handling as inference, #78 ownership as unresolved source interpretation, and coastal forage as unresolved; this edition check supplies no new ruling on them. `component_support` describes the verified rules source and bounded component support; it does not claim a complete engine or component comparison.

Receipt: `evidence/pass10/edition_postfix_review.json`. The following SHA-256 hashes identify the exact reviewed postfix files; a later change requires a new review receipt.

| File | SHA-256 |
| --- | --- |
| `docs/DESIGN_SPECIFICATION.md` | `617d380a9069007d7ea92ffe95cfc694fdce63b9cb00c6296ad4c17b2c2e10c7` |
| `docs/FORCE_PROCEDURE.md` | `5c9210546428e744ddeae01b87673ab358775bc2d416648663e5e52cdbcbbbb7` |
| `data/rules_profile.json` | `dc2cca2f01022ae17640a0efc7cb82e2a690c4d1c905ca399ce86333fd00a362` |
| `data/module_generals.json` | `9a03bd2db5faddcc7f075a6afc31b02ea31be200e173bbcec3cb7c70103dd501` |
| `data/module_extraction_verification.json` | `717fea824d29d99b1221638b7c6ebd16674f896d227c28c5fcfd14bb60834282` |
| `research/rules_2024.pdf` | `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4` |
| `research/pass10_advisor.md` | `ef6b9470bd2b1605c708a1f0ba5779701466e66eaf08649c531d876eb16473b7` |
| `research/pass10_fort_ruling.md` | `d9a9ccbd4c6409fdf75613537496d01e25e278c5d8fff047499a034d02802d65` |

Verification was manual source/document comparison plus narrow metadata consistency assertions. No games, gamecode edits or card changes were performed.
