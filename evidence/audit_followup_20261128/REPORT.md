# A House Divided v0.1.1 audit follow-up

28 November 2026. Base: v0.1.0, GitHub commit `c2a90a5c24fbf04d5af1e8961d4e77e62ccb7636`.

**Verdict: continue as a playtest build; hold a finished-opponent release.** The supplied findings have concrete corrections or explicit limits below. There is still no physical playtest, new complete game, completed full Campaign or measured human difficulty.

This is a follow-up to the audit excerpt supplied in the conversation. The linked full report could not be retrieved and `ftp_audit_bundle.zip` was not available. This does not certify closure of the full reported three major and seventeen minor findings. The identifiers below belong to this follow-up.

## Corrections and remaining limits

| ID | Finding and player impact | Current behavior and evidence |
| --- | --- | --- |
| D01 | Interception, retreat and some interrupts relied on undefined acceptable defense. Different operators could make opposite responses. | The printed rules and response procedure now expose the numeric convention already used by the research response policy. Enemy capture with surviving attackers must occur in at most 9/36 pairs for cautious, 12/36 steady, or 18/36 press; equality qualifies. Retreat and applicable interrupt decisions use the same test, with the stated immediate-result exceptions. The helper shows the current Dispatch's limit. See `docs/DESIGN_SPECIFICATION.md` section 7, `docs/REACTIONS.md`, the quick reference and the browser result. |
| P01 | POLITICS did not determine how many placements to purchase before choosing a payment card. | Build a sequential useful/legal placement list, then select the largest eligible held OPS value which can be fully used. Pay that exact value; apply normal payment ties. The hand examples cover values 1/3 with three or two available placements, and an added 2-OPS card. The seeded execution below verifies the three-placement branch. Partial OC spending remains a source question; this policy does not require it. |
| W01 | Force/package/route combinations could multiply the table work; usefulness depended on operator judgment. | Define a useful play by a named change in control, SW, supply, force deficit, command, battle prospect or legal distance to an objective. Inspect targets in order, stop at the first qualifying target, select one applicable package, and stop at the first passing route. Cap ordinary work at six distinct battle forecasts per purpose, including conditional interception forecasts. Mandatory instructions and immediate-defeat rescues are exempt. This is a provisional workload reduction, not a measured physical-usability result. |
| E14 | Red River guidance omitted adjacency and the card's optional objective-space conversions. | Guidance now accepts a Union SP on or adjacent to Grand Ecore, including one already in place, and ranks the permitted optional conversions after the OC. No additional activation is created. Confirmed against the official card-list row 14; the helper and PDF use the same updated data. Actual physical card conditions remain controlling. |
| E42 | Kentucky Anarchy guidance referred to both enemy removals, implying two. | Guidance considers up to three eligible enemy removals and the compulsory friendly removal as one complete result. A new execution regression removes three enemy markers plus the required friendly marker with one real card. The existing event adapter already allowed three; no new event-engine capability is claimed. |
| S01 | The reported Summer/Fall SW example could be misread as applying War Weariness in Summer. | The arithmetic was already correct for the supplied ordinary transactions. The rewrite identifies legal same-step Summer effects explicitly: first control of West Virginia (+5) and Confederate control of three spaces in an original Union state (-5). It states that Summer has no War Weariness and separates the Fall Step 3 example. All eight independent arithmetic witnesses pass. This is a clarification, not a changed SW formula. |
| H01 | Helper lookups exposed internal selector names while the PDF used numbered target routines. | Both builders share routine numbering and text conversion. All 130 lookups render without internal routine identifiers, and all 42 routine numbers agree with the printed guide. Reproduce the old mismatch with card 42's guidance. |
| H02 | One damaged Undo entry caused startup restoration to abandon a valid current deck. | Restore the validated current deck first, validate Undo entries independently, skip damaged entries and explain the repair. The browser fixture preserves the exact current state and all retained valid Undo entries. |
| H03 | Startup immediately overwrote an unreadable local save with a fresh deck. | Keep the original untouched at startup and offer an unchanged recovery download. Before a deliberate replacement, retain a separate recovery copy; if that write fails, keep the old record and tell the player to save the new deck to a file. The browser checks the original bytes, recovery download and subsequent backup. |
| H04 | An asynchronous file read could finish after a newer action or a newer selected file. | Refuse a load if play changed while the file was read, and discard results from superseded load requests. Both interleavings are exercised in Chromium. |
| H05 | A successful action notice could hide a local-storage failure notice. | Storage failures use a separate persistent status message. A quota-error fixture confirms both the completed reveal and the unsaved-deck message remain visible. |
| H06 | File loading accepted a mismatched app identifier when the inner state happened to validate. | Reject a supplied identifier belonging to another app, with no mutation. Existing schema-1 saves without the optional identifier remain supported. |

The version is marked **Playtest 0.1.1** in player-facing outputs. The one-page quick reference and the helper include the essential new decision reminders. Historical game and verification records remain identified as evidence for the earlier snapshot.

## Reproductions and validation

Run `python3 scripts/verify.py` with a real browser available as described in `REPRODUCE.md`. The current verifier replaces frozen-snapshot receipt checks with fresh current-source checks; its original predecessor is retained as `scripts/verify_snapshot_0_1_0.py`.

| Check | Result |
| --- | --- |
| Original baseline suite, before edits | 720 passed |
| Current complete unit suite | 723 passed |
| Real Chromium, including all lookups, files, Undo, reload, recovery, quota errors and load races | 39/39 passed; Chrome Headless Shell 136.0.7103.25 via Playwright |
| Actual helper JavaScript in minimal DOM | 151/151 passed |
| Objective-clock transitions and legacy saves | 37/37 passed |
| Fresh HTML build | Byte-identical to the shipped helper |
| Seven PDF outputs | Two separate builds match each other and all shipped bytes |
| Complete packet | 45 pages; all 44 copied component pages match text, geometry and rendered pixels; bookmarks match |
| Event identities and printed routines | 130 factual identity rows, 48 Dispatches, 42 matched routine numbers |
| Independent battle-aid check | 600 raw table entries and all 180 printed minimum cells match; survivor shortcuts also pass |
| Independent policy, combat, retention and SW witnesses | Pass; raw logs retained alongside this report |
| Rendered layout review | Changed rule/guide/reference/cover pages and desktop/mobile helper inspected; exact output hashes in `LAYOUT_REVIEW.json` |

The first full follow-up suite detected an outdated generated event-coverage source fingerprint after the guide data changed. Regenerating `data/simulation/event_coverage.json` refreshed that binding. Coverage remains 27 prepared, 5 partial and 98 blocked identities; this patch does not turn those statuses into complete game support.

`verification.json` contains current material-source and artifact hashes. `helper_browser_results.json` in the parent evidence directory contains the individual browser assertions. `battle_aid_verification.json` records the independent table sweep. These checks do not demonstrate strategic strength.

### Seeded political-play trace

`politics_trace.json` records a constructed position using the 1861 starting board, seed **28761**, the supplied printed **USA-01** priorities, Union hand **#15 (1 OPS), #12 (3 OPS)** and a declared opposing hand count. It is one operator-ranked play, not an autonomous opening or a complete turn.

Three useful legal placements exist. The printed rule selects **#12 as a 3-OPS OC**, placing PC in **Charleston, WV; Franklin, WV; Grafton**, in order. Execution spends one actual normal play, leaves #15 in hand, adds no SPs and does not grant an immediate state-control award. The trace retains before/after states and the actual action receipt.

## Sources and open work

- [GMT 2024 rules](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf): 11.3 for political placement, 12.1/12.4 for the same-step SW example, 3.42/12.9 for Fall timing. The downloaded rules' SHA-256 is `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`, matching the retained source baseline. Relevant rendered pages were read.
- [GMT official card list](https://www.gmtgames.com/nnfp/ftp2_cards.pdf): rows 14 and 42, read from the rendered first and second pages. This public list is not verification of every 2024 physical card face.
- `src/simulation/response_policy.py`: the existing numeric defensive convention; publishing it is an original bot-policy decision, not a new official rule.

Still needed: the complete external audit and bundle to assess the remaining reported findings, physical 1861 playtests against both factions, later-Campaign usability checks and the outstanding edition/rules-source questions. The earlier operator-guided 1861 draw remains one historical game. No new full game, unattended sample or win-rate evidence was added, and the revised paper choices are not validated by that earlier result.
