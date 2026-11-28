# For the People: independent rules research for solo-bot design

Research date: 2026-11-24 (America/Chicago). This is an internal design/conformance reference, not a replacement rulebook. No games or simulations were run for this research.

## Authority and edition

**Recommended baseline:** GMT's *Rules of Play, 2024 Edition*, 48 pages, downloaded directly from GMT. The PDF's internal production footer says 2023, but its cover and copyright explicitly identify the 2024 edition. Use its printed page numbers (PDF page number is the same).

Primary URLs:

- Current publisher product page: https://www.gmtgames.com/p-1161-for-the-people-25th-anniversary-edition-2nd-printing.aspx
- 2024 rules: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
- Publisher-linked 2014 rules: https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/FTP-rules-2014.pdf
- Publisher-linked 2006 card list: https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf
- 2024 replacement countersheet publisher page: https://www.gmtgames.com/p-1122-2024-replacement-countersheet.aspx

The current publisher product page links both rules editions and labels its card list as 2006. It does not, in the page inspected, link a separate later English errata sheet. That is a search result, **not proof that no later ruling exists**. The publisher replacement sheet confirms that For the People has replacement components, but its general product description does not identify a mechanical change. Community reports mention a Schofield spelling correction and older Hooker counter striping; these were not promoted into rules changes because no specific primary counter correction was obtained.

**User attachment:** `For_the_People_3.5.vmod.zip` is directly a VASSAL module ZIP (not another ZIP containing a module). It bundles `help/FTP-rules-2014.pdf` and four scenario saves. Its own changelog is evidence about module bookkeeping, not rule authority. In particular, 3.5 corrected Mississippi SW bookkeeping to add 10 Union SW rather than subtracting 10 Confederate SW. 3.3 corrected extra Army-elimination SW when opposing rather than friendly Armies shared a battle space. These are regression targets if module helpers are reused.

**Precedence:** declared edition and applicable official errata; exact official card text as modified by those rules; scenario exceptions; optional rules only when explicitly selected for both sides. Bot instructions choose among legal actions; they never supersede legality. Section 1.4 expressly rejects invented permissions for unmentioned combinations.

## Material 2014-to-2024 additions/clarifications found

A lexical comparison was made between the attachment's 2014 PDF and the downloaded 2024 PDF. The raw diff includes formatting artifacts and is only a discovery aid; the following were checked in the 2024 text.

| Area | 2024 conformance requirement | Rule/page |
|---|---|---|
| Emancipation | Its qualifying victory must occur while the card is held; an earlier turn's victory does not qualify | 4.41 / 14 |
| Concentrations | Every concentration-rail space, including both endpoints, is friendly controlled | 4.51 / 14 |
| Forward to Richmond | No event if there is no Union Army within four spaces of Richmond | 4.61 / 15 |
| Army command density | Apply the cap throughout voluntary card play; commander and second-in-command are protected from excess-general selection | 5.29 / 17 |
| Corps detachment | Taking an Army's final SP eliminates it and incurs SW; this is an express command-density exception | 5.36 / 18 |
| General movement | A general alone is not a force and cannot be intercepted | 5.66 / 21 |
| Optional cavalry | Van Dorn's conversion requires a discrete 1-SP activation; Sheridan cannot command an Army after conversion | 5.67 / 22 |
| Potomac | Aquia Creek fort/ironclad denies Potomac naval control; ironclad bars amphibious movement into/out of Washington and its ultimate supply-source status | 6.63 / 28-29 |
| Naval weapons | A Union PC placed in any weapon space removes the weapon, not only in coastal forts | 6.7 / 29 |
| Army merger | Elite units of the Army removed for co-location are removed, not transferred with its SP | 7.51 / 32 |
| Battle tie geography | Washington retains its capital status for the CRT asterisk rule after its national-capital marker is displaced | 7.10 / 34 |
| Supply wording | The 2014 note about an uncontrolled port supplying only its occupant is absent in 2024; use current 8.1-8.2 definitions rather than silently carrying that note forward | 8.2 / 35 |
| SW ordering | For an Army destroyed while winning a large battle, assess Army loss before the victory gain | 12.7 / 40 |
| Automatic victory | Stop after the PC-determination step that reduces Confederate SW to zero or below; do not process later PC steps | 17.21 / 44-45 |
| Railroad optional rule | Applies all turns; an in-supply friendly port qualifies for railroad LOC; river adjacency can qualify subject to side-specific naval-control conditions | 19 / 45-46 |
| Ops queue optional rule | Failed intercept or successful prebattle retreat alone does not break it; participation in a battle does, even if the general's rating was unused | 20 / 46 |

These additions make it unsafe to claim that the module's built-in rules or scripted event text automatically represent 2024. They do not establish that the underlying module map requires a topology change; map metadata still needs an independent audit.

## Rules fidelity boundary for the bot

- Give both sides the actual scenario's resources, legal hand sizes and victory conditions. No extra bot Strategy Cards, free event firing, free movement, waived activation costs, phantom reinforcement, combat bonuses or artificial SW.
- A separate bot decision deck may choose priorities and tie-breaks. It does not pay costs and is not a substitute Strategy Card.
- The bot may consult its own complete hand, public board, public history, its own prior decisions and legal reaction windows. It may not consult the human's hand, future Strategy Cards, future bot cards, future random numbers or future dice.
- Face-down blind Strategy Card selection needs a lawful exception procedure for mandatory special cards. A paper design that asks a human to inspect the bot hand should disclose the handling burden and information tradeoff. A digital hand manager can keep it hidden. Never invent a free reaction merely because an interrupt might have been in the hand.
- Evaluate all reactions before consuming a once-per-move opportunity, and charge them to actual held cards. Reactions are optional policy decisions; legal card instructions and mandatory events retain priority over the bot deck.
- Use exactly the same selected optional rules for both sides. The clean baseline has optional general abilities/replacements, railroad logistics and Operations Queue off; enabling an optional rule requires a supported policy, not just a legal engine flag.
- Do not claim a complete engine or campaign strength if naval control, reactions, political conversion, command restrictions or end-game conditions remain delegated/unmodeled.

## Turn and action economy

A turn consists of reinforcement placement, strategic movement and general arrival; deal; alternating single-card strategy rounds; capital replacement/political control; attrition; end check. Reinforcement substeps occur Union first, then Confederate. No reinforcement phase in the first 1861/campaign turn. Fall 1861 skips SP reinforcements and blockade running, but retains strategic movement and general arrival. First turn of the later scenarios performs only general arrival. [3.1-3.6, 10.1, pp.12,36]

Hands are 4 cards in turn 1, 5 in turn 2, 6 in turn 3 and 7 thereafter. No carryover. Played/unplayed remaining cards are reshuffled when required, excluding permanently removed events. Confederate initiative requires playing an actually held Major/Minor Campaign as an event; otherwise Union starts. A strategy round is one card play. Unequal hands after reactions/removals produce consecutive rounds for the side with cards remaining. [3.2-3.3]

A played Strategy Card is OC or event, not both. OCs permit movement, Army creation, command relief, reorganization, fort construction or PC placement. Enemy-affiliated events used as OC do not fire. Voluntary discard is allowed except special events and Union Red River Campaign. Event removal from the game occurs only when the event fires, not when the card is used as OC. [4.1-4.2]

Interrupts spend a held card and do not cancel the interrupting player's subsequent ordinary round. Campaign activations finish before that round. Naval moves need an explicit permitted interrupt. Removal cards normally leave the victim's next round intact; Forward to Richmond is a specific replacement exception. Reinforcement events cannot place SPs in enemy-SP/fort spaces even when a card omits the restriction. Events removing SPs remove infantry, with chooser governed by the specific card. [4.24-4.27]

Campaign cards resolve activations sequentially including battles; no SP, general or Army marker may move twice. A canceled activation still makes its components unavailable for later activation under that Campaign. At most one activation is naval. A special Army naval move consumes the whole Campaign. [4.3]

Emancipation fires at the first legal opportunity; if not qualified, retain to last card (and play OC under its exception), causing reshuffle if unimplemented. When both special cards are held and unqualified, Emancipation is last. Foreign Intervention may be delayed until the last round when qualified; if unqualified it is retained to last except Emancipation priority. Forced random discard still fires either special event when qualified. [4.4]

Concentrations move infantry by friendly-controlled rail only, no generals; the destination is in an original Confederate state. The force can instead concentrate no SPs and activate to attack, removing the rail requirement. The activated force must attempt an enemy-force attack; an enemy prebattle retreat satisfies the mandate. A movement interrupt removes the attack mandate but does not undo prior concentration. [4.5]

Forward to Richmond follows its special shortest-route, pickup/dropoff and Army-selection instructions even if Richmond is already Union controlled. Default commanders are unaffected. The Confederacy cannot play it as event when the Union has no hand card to discard. [4.6]

## Conformance and targeted test matrix

Every row below is a **proposed assertion, not an executed test**. Preserve distinct source rule references in runnable tests; do not let policy code serve as its own independent rules oracle.

### Movement, command and reactions

| ID | Fixture/action | Required outcome | Source |
|---|---|---|---|
| M01 | Army, corps, division, cavalry activation | Respect 6/8/5/10 movement limits and 15/6/OC-value/1-SP carrying limits | 5.13-5.14 |
| M02 | General strategy 3 on 2 OC | Activation illegal; strategy 1 on 1/2/3 OC legal | 5.14 |
| M03 | Division passes friendly infantry | May drop its own SP; cannot pick up another SP | 5.15,5.41 |
| M04 | Cavalry-alone activation passes friendly infantry/general | No pickup/dropoff; no conversion into infantry to evade raids | 5.15,5.5 |
| M05 | Army creation with 4 SP, 1 OC, enemy PC or no LOC | Reject; legal baseline needs 2/3 OC, controlled space, general and ≥5 in-supply SP | 5.21 |
| M06 | Army's final SP lost in battle, retreat or detachment | Eliminate immediately, before attempted retreat to friendly SP | 5.21,5.36 |
| M07 | Multiple generals available when creating Army | Highest political rating commands; tied highest is owner's choice | 5.22 |
| M08 | A higher-P general elsewhere on map at Army creation | One 2-SW cost, regardless of count of higher-P generals; Army displays excluded | 5.22 |
| M09 | Two friendly Armies end a move/retreat in one space | Remove one, associated general-return handling, Army SW plus commander political penalty; consolidate SP≤15 | 5.24 |
| M10 | Two opposing Armies share battle space | No friendly-Army-merger penalty | 5.24; module changelog regression |
| M11 | Army uses friendly rail all move | No +2 rail bonus | 5.25 |
| M12 | Infantry Army converts starting/entered hostile PC | Costs one movement; 1861-63 needs supply, 1864+ does not | 5.26 |
| M13 | Army comprises cavalry only | Cannot place/flip PC, either during activation or PC phase | 5.26,11.1 |
| M14 | Commander lost, another general present | Highest-P replacement; with none, default commander cannot move/intercept | 5.28 |
| M15 | Army has 1 SP and five generals | Density violation; protect commander/second, opponent selects eligible excess | 5.29 |
| M16 | Activate low-P corps general with higher-P subordinate from origin | Cannot take higher-P subordinate initially; later pickups have different rule | 5.32 |
| M17 | Corps has cavalry brigade plus a second extra general | Reject: cavalry consumes both an SP and the one subordinate slot | 5.33 |
| M18 | Inactive general abandoned with no SP and no fort | Illegal; zero-SP fort can support one general, empty space cannot | 5.34 |
| M19 | Corps passes through Army versus ends there | Passing does not merge; ending does | 5.35 |
| M20 | Corps detaches Army commander/second-in-command | Illegal | 5.36 |
| M21 | Division enters enemy PC in enemy/neutral-controlled state | Illegal; friendly PC in such state remains eligible | 5.42 |
| M22 | Union division enters CSA PC in original Union state | Allowed, subject to other movement rules | 5.42 |
| M23 | Cavalry raids enemy PC in original friendly/border state | May remove enemy PC; never places its own | 5.53 |
| M24 | General casualty kills cavalry versus SP loss destroys brigade | Different SP return handling; CSA general return 3 turns, Union 1 | 5.54 |
| M25 | Any-value OC relieves commander | Charge political SW, half rounded up after last-round large defeat; charge 2 per higher-P bypassed subordinate | 5.61 |
| M26 | Reorganization moves commanders, seconds or cavalry | Those pieces cannot move by reorganization; other general routes cannot mix road/rail/naval | 5.65 |
| M27 | General alone passes hostile PC, enemy SP or enemy fort | Illegal; cannot be intercepted on otherwise legal route | 5.66 |
| M28 | 10:1 attack without fort | Overrun, no battle; defender may retreat before battle; overrunning fort capture can qualify EP | 5.72 |
| M29 | Army/corps wins at prebattle 2:1 versus 1.99:1 | First may continue if MPs; second stops | 5.73 |
| M30 | Intercept succeeds, then attempt prebattle retreat | Retreat forbidden after successful intercept | 5.81 |
| M31 | Intercept fails, defender then attempts prebattle retreat | Retreat attempt allowed | 5.81 |
| M32 | Another force attempts second intercept during same enemy move | Illegal: once per player per move, not once per general | 5.82 |
| M33 | Campaign starts next activation after previous intercept attempt | Fresh interception opportunity | 5.82 |
| M34 | Rail-bonus route touches neutral/hostile PC or enemy unit | Cannot claim +2 bonus; hostile-unit entry barred on bonus route | 5.91-5.92 |
| M35 | Spring1864 rail construction | Meridian-Demopolis and Greensboro-Danville switch road→rail automatically | 5.93 |
| M36 | Northeast Alabama dotted connection by Union, LOC, intercept or retreat | Illegal; Confederate general activation requires 3 OC/Campaign | 5.10 |

### Naval movement and battle

| ID | Fixture/action | Required outcome | Source |
|---|---|---|---|
| N01 | Ordinary Union naval move on 2 OC | Illegal; needs 3 OC/permitting event; destination completes move | 6.11 |
| N02 | Ordinary naval force 4 SP/two generals | Illegal; max3 SP+one general, cavalry counts both | 6.12 |
| N03 | Pass CSA coastal fort or ironclad | No passage except specified Farragut permission; moving into blocking location is distinct | 6.13,6.23 |
| N04 | SP occupies CSA coastal fort but PC still CSA | Occupation alone does not open associated port | 6.13,6.82 |
| N05 | Ordinary land activation crossing blue bar into enemy fort | Neither side can enter; exiting a fortified port is distinct | 6.24-6.26 |
| N06 | CSA crossing blue bar under Union naval control | Illegal even without fort | 6.25 |
| N07 | Cairo-Paducah both forts | Test two routes independently; Union always has legal non-crossing-entry route | 6.26 |
| N08 | Paducah fort but no Dover fort | Dover port may retain Union naval control via Cumberland while western blue bar is denied | 6.26,6.62 |
| N09 | Run guns through two distinct fort locations | Cannot attempt more than once per move | 6.31 |
| N10 | Run guns fails or loses subsequent amphibious attack | Return origin; latter loses additional SP after successful gun passage | 6.31-6.32 |
| N11 | Amphibious ratings +1 vs CSA defenses+6 | Net CSA+3 cap for amphibious category only; add other battle DRMs separately | 6.41 |
| N12 | Union loses amphibious battle but all CSA infantry eliminated | Union still returns origin; cannot use ordinary winner-eliminated occupation exception | 6.42,7.33 |
| N13 | CSA 1-SP river move on 1 OC | Legal where naval control denied; cannot pass enemy SP/fort or intentionally assault | 6.51-6.53 |
| N14 | Aquia fort versus ironclad | Fort requires run-guns and denies DC sea supply/strategic transfer; ironclad prohibits amphibious passage | 6.63 |
| N15 | Build fourth ironclad/seventh torpedo/second of either same space | Reject; no movement of placed weapons; Hunley consumed on use | 6.7 |
| N16 | Union SP ends move on naval weapon or Union PC placed there | Remove weapon under appropriate timing | 6.7 |
| N17 | Coastal fort loses garrison while associated port changes to Union | Auto-convert coastal fort; garrisoned one does not auto-convert | 6.84 |
| N18 | CSA fort construction on 2 OC versus Union1 OC | CSA reject; Union permit if controlled, supplied, no enemy and fort pool available | 6.86 |
| N19 | Fort removed and immediately rebuilt | Reject until prescribed return window; forts not voluntarily removable | 6.86 |
| B01 | Sole cavalry defender retreat | Automatic option; with infantry must roll discretionary retreat | 7.21-7.23 |
| B02 | Defeated corps chased again during same enemy move | Automatic prebattle retreat option; resets next Campaign activation | 7.22 |
| B03 | Retreat-before-battle destination enemy PC | Illegal even where normal postbattle retreat might permit | 7.24 |
| B04 | Combined SP=5,6,19,20 | Small,medium,medium,large CRT columns respectively | 7.31 |
| B05 | Unequal actual losses caused by strength cap | Winner uses CRT losses, not actual casualties | 7.32 |
| B06 | CRT tied with asterisk in resource/capital | Defender retains tie; destroyed resource still qualifies; DC qualifies after relocation | 7.10 |
| B07 | Both forces eliminated in small/medium battle | Apply special 1-SP survival and winner rule; do not simply wipe both | 7.34 |
| B08 | Winning defender eliminated; fort/no fort+general/no fort+no general | Apply three distinct 7.33 branches; amphibious exception takes precedence | 7.33 |
| B09 | Army vs Army lacks cavalry | Reduce commander rating by2 floor0 before Union subordinate-count comparison | 7.42,7.52 |
| B10 | Army fights corps | Both may select two subordinates where available; cavalry-intelligence penalty does not apply | 7.43,7.52 |
| B11 | Force-ratio ≥3:1,4:1,5:1 | Add +2,+3,+4 respectively; mandatory applicable DRM | 7.53 |
| B12 | Elite committed with two SP losses | Remove one elite in addition to SP losses; elite DRM may be withheld | 7.51,7.82 |
| B13 | Defender retreat multiple equal-priority spaces | Retreating player chooses priorities1-4; victor chooses priorities5-6 | 7.61 |
| B14 | Defender retreats onto friendly SP then loses1 for hostile PC | Consolidate before loss; possible survival rather than premature elimination | 7.61 |
| B15 | Legal Union naval retreat and only lower-priority land escape | Naval retreat must be used; cannot pass enemy fort/ironclad | 7.62 |
| B16 | No legal retreat | Surrender, including correct general-return schedule | 7.63 |
| B17 | Modified10 in battle, attacker odds≤1:3 or OOS | Defender exempt from casualty roll; attacker not automatically exempt | 7.71 |
| B18 | Modified10 in battle, attacker odds≥3:1 or defenderOOS | Attacker exempt; defender may still roll | 7.72 |
| B19 | Army commander casualty eligibility | Normally protected unless sole general or concentration exception | 7.73 |

### Logistics, reinforcement, politics and victory

| ID | Fixture/action | Required outcome | Source |
|---|---|---|---|
| L01 | LOC includes hostile PC/enemy fort | Invalid absent explicit naval exception; start-space control is distinct | 8.1 |
| L02 | CSA isolated sole undestroyed resource | Not valid ultimate supply source without connection to another source | 8.2 |
| L03 | Defender supply only through attack-origin space | Defender OOS; attacker supply tested through its origin | 8.3 |
| L04 | Sole cavalry OOS or SP in coastal fort | No battle OOS penalty; verify any claimed forage exemption against the open wording issue below | 8.3 |
| L05 | CSA controls full Shenandoah | At most one Army/corps supplied for attrition only; not battle | 8.42 |
| L06 | Force3 SP OOS versus7 SP OOS | Attrition then recomputed forage: 3→2, 7→5→4 | 9.1-9.2 |
| R01 | Strategic infantry movement across neutral rail | Ordinary transfer disallowed; Army-receipt special LOC case distinct | 10.21 |
| R02 | Strategic move cavalry/general or exceed15 Union/7 CSA | Reject | 10.21-10.22 |
| R03 | B&O connection during ordinary strategy movement | Reject; special concentration exception only | 10.24 |
| R04 | Washington lacks rail exit while otherwise supplied | East reinforcement4 elsewhere eligible PA/DE/NJ, not8 in DC | 10.31 |
| R05 | CSA state placement | At most1 ordinary state reinforcement/state, no pro-Union space except named event | 10.43 |
| R06 | CSA controls MO/KY with placement having no LOC | Border reinforcement may still place, unlike ordinary rule | 10.44 |
| R07 | Closed whole blockade zone | No roll but assess2 SW; failed roll also2 SW | 10.51,10.54 |
| R08 | Port CSA PC but associated fort lost or no source connection | Closed for blockade running | 10.52 |
| R09 | General placement | Announce space before blind identity draw; separate regular/cavalry blind pools; sufficient infantry; reveal after placement | 10.61; official historical Q&A June2013 |
| R10 | In-supply leaderless Army awaiting arrival | Must allocate general there first; first becomes commander with no Army-creation promotion cost | 10.62-10.63 |
| R11 | Cavalry general arrives | Consume existing SP and replace with brigade; do not conjure extra SP | 10.64 |
| P01 | In-supply infantry chain through hostile PC at PC phase | Sequential conversions may extend LOC to next unit | 11.1 |
| P02 | Capital captured without permanent PC change | Immediate government flight and SW; OC PC placement unavailable that turn | 11.21-11.22,11.3 |
| P03 | Capital replaced in wrong-designation eligible home-state space | Additional10 SW; cannot reposition voluntarily or to original enemy/border state | 11.23 |
| P04 | Event PC destroys resource/fort or captures coastal fort indirectly | Reject except specific Farragut/Wilson permission; indirect associated-port capture matters | 11.3D |
| P05 | State threshold met but remaining undestroyed resource/open port | Original CSA state not converted yet | 12.1.1 |
| P06 | Converted original CSA state recaptured entirely | State remains permanently Union controlled | 12.1.1 |
| P07 | Border first captured Union versus first CSA then Union | Different irreversible control and campaign denial status | 12.1.3,17.3 |
| P08 | Resource captured, recaptured, captured again | Destruction/SW only once; resource never repairs | 12.2 |
| P09 | SW direction changes −→+ or+→− | Extra+2 or−3 applied; each side tracks own last direction | 12.4 |
| P10 | Multiple SW effects in same PC segment/step | Affected player chooses sequence; bot must explicitly resolve its own order | 12.4 |
| P11 | Union Mississippi completion | +10 Union SW once, no automatic−10 CSA; reinforcement penalty uses current control separately | 12.8,10.42 |
| P12 | Fall attrition after emancipation | War weariness/guilt happen in PC step3 before attrition, not vice versa | 3.42,12.9 |
| V01 | CSA SW hits0 in PC step1 then would gain later | Stop before later step; cannot rescue through subsequent-step gain | 17.21 |
| V02 | CSA SW>2×Union midround | Campaign comparison waits end of turn; Confederate≤0 Union victory timing distinct | 17.21 |
| V03 | Fall1864 Union SW49 versus50 | First triggers CSA auto win; equality does not | 17.21 |
| V04 | All CSA resources destroyed and blockade ports closed | Immediate Union automatic victory | 17.22 |
| V05 | Final Spring1865 9 states andSW differential25 | One equivalent state; meet10 unless Union-state denial offsets | 17.3 |
| V06 | 1861 Union all3 border states/CSA SW<80; CSA MO+KY/Union SW<85 | Use scenario conditions, not campaign10-state test; otherwise draw | 13.2 |
| V07 | 1862 equal SW | CSA wins | 14.7 |
| V08 | 1863 final strength differential35±4 | No increment adjustment; ±5 begins differing asymmetric SW awards; no fortune adjustment | 15.7 |
| V09 | 1863 first-turn naval/reorganization | Seaborne move barred but riverine permitted; neither side reorganizes | 15 opening exceptions |
| V10 | 1863 Union held blockade event but never raised blockade | End penalty10 SW without fortune; no-card case exempt | 15 opening exceptions |
| O01 | Optional railroad-logistics on | Apply all modifications together, both sides and all turns; off-rail movement and forage change | 19 |
| O02 | Optional queue designated general fights without using rating | Queue lost; failed interception or successful prebattle retreat alone preserves it | 20 |

## Scenarios and scoring to support explicitly

- Campaign/1861 setup: ordinary home-state control; neutral MO/KY/WV except Union St Louis; 100 SW each with opposite initial fortune signs. Initial commanders are designated by the setup, not reassigned by policy. Detailed Army subordinate designation comes from underlined names in the rendered setup, not plain-text extraction.
- 1861 finish: border-control or SW thresholds, with draws possible. Simultaneous fulfillment is not expressly ordered in 13.2; record as an unresolved scenario adjudication question rather than inventing a winner.
- 1862 finish: Union must strictly exceed Confederate SW.
- 1863: special first-turn and blockade constraints plus final SP-differential adjustment. Differential is Union minus Confederate SP against baseline35; each full5 below baseline gives CSA10 SW; each full5 above gives Union5 SW, without fortune. Tied final SW favors CSA.
- 1864 start runs through Spring1865 and uses campaign victory, including Fall1864 Union SW<50 test.
- Campaign: Union needs10 controlled Confederate/border states plus virtual states for full25 positive SW differential, minus denials for specified3-CSA-PC original Union/Union-first border states. Do not treat three PC as control of an original Union state or let CSA-first borders produce the same denial.

## Independent board and policy checks with highest value

1. **Directed blue-bar edge legality** at Cairo/Paducah, Dover, Aquia/Washington and the Potomac must be checked from rendered map/diagrams. An undirected adjacency graph is insufficient. Space-level naval-control flags alone are insufficient for Dover.
2. **Joint supplies and conversions:** supply before/after Army PC and sequential end-turn infantry conversions; defender's blocked origin; CSA two-source condition; blockaded ports; captured capitals.
3. **Hand budget:** all cards and reactions logged with origin hand, event/OC use, removal, available counterplay window, and no use of human hand. Recompute after random discard.
4. **Campaign identity locks:** track actual moved components, not just activating leader; SP picked up after an earlier move can otherwise be illegally moved twice.
5. **Command integrity:** force composition legal after pickups/dropoffs/retreats and at mandated timing; protect second-in-command and charge all replacement costs.
6. **Fort/amphibious truth table:** 1 versus2+ attacking SP, garrisoned/ungarrisoned, resource/capital/noncapital, asterisk/nonasterisk, winner eliminated. Read section18 with7.32-7.34 rather than flattening into generic combat.
7. **SW event ordering:** separate current amount and fortune sign; distinguish base effect from fortune bonus; resolve eligible simultaneous effects in policy order; stop at legal victory checkpoint.
8. **Purposeful policy baselines:** border-state control, economic destruction/blockade, counter-concentration, capital defense, state-count endgame and CSA survival/Union SW pressure. These are design hypotheses, not measured claims of strength.

## Open rulings and limits

- 7.32's last sentence contains a self-comparison wording error (attacker less than twice the winner). Use the explicit prebattle 2:1 criterion in5.73 and7.32's immediately preceding sentence; retain a note so this interpretation is transparent.
- 8.2's old port-note deletion was observed, but no independent official explanatory ruling was found; use 2024 controlled-port/supply definitions and test examples rather than importing 2014 note verbatim.
- 13.2 does not explicitly order simultaneous Union/CSA scenario win conditions; leave as a documented question until a primary ruling is found.
- 8.3 exempts lone cavalry and coastal-fort SP from out-of-supply effects, immediately followed by an all-units forage sentence. The battle modifier exemption is clear; whether that sentence gives a blanket forage exemption should be checked against an authoritative ruling before a numeric engine silently assumes one.
- No exhaustive search of all designer answers was possible in this pass. The linked legacy designer Tripod site and tournament material may offer later useful rulings, but they need explicit date/authority/edition checks.
- Card-specific event preconditions, cavalry replacement/general values, full map connectivity, all scenario SP positions and all naval-control configurations still require separate source-data validation. This research alone does not certify complete implementation.

## Evidence created

- `rules_2024.pdf`, `rules_2024_layout.txt`, `rules_2024_raw.txt`.
- `rules_module_2014.pdf`, `rules_module_2014_raw.txt`.
- `rules_2014_2024_diff.txt` (discovery aid with layout artifacts; not a clean official change log).
- Rendered PNGs of printed pages25,26,28,34,39,45,46. Pages25/34/39/45 were visually inspected for blue-bar explanation, CRT column headings/asterisk, state table alignment and terminal scoring/amphibious exception ordering.

## Follow-up: publisher-linked historical official Q&A

Located https://forthepeopleqa.wordpress.com/qa/ after this first report. The page labels itself official Rules Q&A and is reachable from the publisher-linked tournament site. Its claim that2014 is latest is obsolete; evaluate each dated ruling against2024 rather than treating the whole page as current precedence. Full text saved in `rules_legacy_qa_text.txt`.

Useful additional proposed checks:

- Fort removal occurs after retreat resolution. A losing CSA garrison may use that fort's naval-control denial when selecting a river retreat (May2011).
- Regular and cavalry arriving generals are sorted into separate blind identity pools; they are not mixed together (June2013).
- Non-navigable upstream continuations can transmit naval-control pressure and be blocked by a fort, such as Pittsburgh on the Ohio system (March2017). Distinguish pressure topology from actual navigable movement topology.
- Union Siege Guns suppresses the fort DRM but does not turn a garrisoned-fort10:1 attack into an overrun (March2013).
- The page confirms prior EP, Army destruction SW-ordering, Aquia Creek, separate general status, naval-weapon PC elimination, elite merger, PC-step victory and concentration-origin findings.

The separate narrow review `rules_fort_elimination.md` recommends excluding standing forts from7.34 mutual-SP rescue in land as well as amphibious battles; amphibious is explicit, land is a documented inference from general fort definitions.
