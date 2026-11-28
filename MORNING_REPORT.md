# A House Divided — verified development result

Historical evidence for the version 0.1.0 snapshot (`c2a90a5`). Current version 0.1.1 player and helper checks are recorded in [the audit follow-up](evidence/audit_followup_20261128/REPORT.md). No additional game or physical playtest is claimed.

The printable development packet for both factions is ready for tabletop trials. The first complete operator-guided1861 scenario finished as a draw. The autonomous simulator and strength study remain incomplete.

| Result | Actual count |
| --- | --- |
| Completed operator-guided1861 scenarios |1: draw under13.2 |
| Union wins / Confederate wins |0 /0 in that guided scenario |
| Accepted transitions / normal card plays |62 /28 |
| Completed unattended games / full Campaigns |0 /0 |
| Physical playtests |0 |
| Win rates / balanced difficulty |Unmeasured |

This is original seed1, shared with earlier development starts. Separate faction operators used own-hand/public views and real human resources. It is not a new independent seed or an unattended game. Normal4/5/6 hands dealt15 cards per faction; USA13 normal plays plus a forced discard and paid response account for all15, and CSA played15 normal cards. Final SW is USA99 minus/CSA103 plus; MissouriCSA, Kentuckyundecided, WestVirginiaUSA. The official13.2 conditions yield a nonambiguous draw after attrition.

## Files

- [Combined44-page print-and-play packet](output/For_the_People_Print_and_Play.pdf): all rules, both decks, quick reference, battle aid and event guide.
- [Rules](output/For_the_People_Bot_Rules.pdf), [Union24-card deck](output/For_the_People_Union_Dispatches.pdf), [Confederate24-card deck](output/For_the_People_Confederate_Dispatches.pdf), [quick reference](output/For_the_People_Quick_Reference.pdf).
- [Battle aid](output/For_the_People_Battle_Aid.pdf) and [event guide](output/For_the_People_Event_Guide.pdf).
- [Offline HTML helper](output/For_the_People_Dispatch_Helper.html): Dispatch draws, references and manual objective bookkeeping. It does not manage concealed Strategy hands or run the research simulator.
- [Detailed evidence report](evidence/pass25/REPORT.md) and [current status](SIMULATION_STATUS.md). The development ZIP retains source, tests, exact game records, audit reports, failures, seeds and hashes.

## Verification

Fresh full verification passed720 unit methods in81.257s; the isolated packaged-source run passed720 in80.254s. All142 source/data/script/test/doc/player files match. The original62-record pilot replays exactly, alongside97 scoped integration-review methods and the same61 historical Campaign contracts. Independent ending and reporting reviews passed139 and32 bounded checks respectively. Seven PDFs rebuild twice byte-identically; the helper rebuild matches; all43 copied packet pages match text, geometry and rendered pixels. Isolated rebuilding uses the same implementation/runtime and supplies no new game sample.

The stale completion report is corrected: one operator scenario, zero unattended/full Campaign/new-replay games,28 lifetime normal plays and11 in Fall. Incomplete prefixes remain incomplete. WorldState, all accepted actions/receipts, public views and game execution are unchanged.

## Supported profile and remaining work

Use GMT2024 core rules and all130 supplied Strategy-card identities with the declared module3.5/2014 map/card-face profile. Full2024 physical component parity is unverified. Optional general capabilities, cavalry replacements, Railroad Logistics and Operations Queue are off; core6.15/dated5.93 permissions remain. The physical game and actual Strategy cards are required. No bonus resources or opponent-hand inspection are permitted.

Full autonomous decisions and material event, Army/naval, route and phase-choice branches still need implementation. Unresolved source questions concern Card78 enemy-general scope, coastal forage8.3/9.2, land-fort mutual elimination and simultaneous13.2 conditions; none changes the reached ending. All130 event guidance rows have static review, not exhaustive effect playthroughs. There is no physical, native-browser, strength or publication certification.

Next tabletop work: play the1861 scenario against each faction, record unclear decisions/overrides and administration time, then stress Campaign-era Army/naval, interrupts, supply and endgame positions. Those tests and fresh held-out automated outcome batches are future work. Both matching project schedules are already disabled; unrelated schedules and the original supplied module are unchanged.
