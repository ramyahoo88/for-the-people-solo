# Complete-turn accounting trace: Spring and Summer 1861

## What this demonstrates

This is a deterministic accounting reconstruction of GMT's 2024 extensive example, printed pages5-8, initialized from page11. It completes the Spring turn and then the entire Summer turn, including reinforcement/strategic movement, a naval battle, a paid interrupt, ordinary movement, command changes, political control, Strategic Will, attrition and the required reshuffle.

It is **not bot-generated play**, an autonomous game engine, an independent topology oracle, a full campaign, a strength experiment or a physical playtest. The published example expressly uses historically illustrative, sometimes suboptimal moves. Its move choices therefore cannot establish that A House Divided chooses good moves. Both hands appear in the research ledger for audit; they are not provided to the bot's decision policy.

Run from the project root:

```sh
python3 scripts/pass02_trace_check.py
```

The script regenerates `evidence/pass02/turn_trace.json` and executes95 named accounting/inventory assertions. Repeated nonnegative-stock checks are included in that count. No random seed is appropriate: these are the source's supplied hands, placements and dice, not independently sampled games.

## Sources and interpretation

- GMT, *For the People, Rules of Play, 2024 Edition*, section1.3, printed pp5-8; initial setup2.3-2.7, p11; relevant mechanics3.1-3.6,4.21,4.25,4.3,4.42,5.15,5.22,5.61,6.4,6.81,7.31-7.34,9.1,10.6,11.1,12.1,12.4,12.11.
- Primary PDF: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf . Its SHA256 is retained in the JSON.
- The rendered two-column pages6-8 were inspected, including the Price route diagram on p7. Internal renders are in `tmp/pass02_trace/`; they are not deliverables.
- Actual supplied card faces11,42,71 were inspected in `tmp/pass02_cards/`. #11 has no removal instruction and is discarded; #42 is removed when its event is played. The worked example and #11's depicted face agree on the absence of any instruction to remove it. No alternate #11-removal profile is justified or retained.
- #71's actual face permits blockade+1 **or** amphibious modifier+2. The module XML's internal text omits the second option, while its actual image and the 2024 example's pictured card show both. The existing bot event policy already covers both choices; this is further evidence that XML event summaries must not become executable authority.
- Published-route endpoints are used as supplied legal fixture inputs. Where the narration skips intermediate spaces (for example St Louis to Kansas City), the script does not infer adjacency, a shortest route or movement cost from map coordinates. The independent graph remains unmodeled. It checks conservation along the declared operation, not every map edge.

## Initial setup and Spring completion

The initial occupied stocks contain19 Union SP and13 Confederate SP. All are infantry. Washington has5 Union SP and the Army of the Potomac under McDowell. Manassas has3 Confederate SP under Beauregard. Other starting stacks match2.3-2.4; explicit border/exception PCs are retained separately from ordinary original-state control.

There is no Spring Reinforcement Phase. Each side has four actual Strategy cards:

| Faction | Hand |
| --- | --- |
| Union | 29,43,44,68 |
| Confederate | 91,12,50,42 |

The Confederacy holds no Campaign, so Union plays first. All eight actual cards are consumed:

| Play | Result checked |
| --- | --- |
| U29 EC | Union PCs in Lexington and Louisville, KY;29 removed. |
| C91 EC | Confederate SW100(+) to101(+);91 removed. |
| U43 EC | Kansas City gains1 Union infantry; no immediate PC;43 removed. |
| C50 EC | Union SW100(-) to99(-);50 discarded. |
| U44 EC | Union PCs in Parkersburg, Grafton and Weston;44 removed. |
| C42 EC | Remove the two Union KY PCs and Confederate Columbus PC;42 removed. |
| U68 EC | Blockade0 to1;68 removed. |
| C12 EC | Union SW99(-) to96(-);12 discarded. |

The Political Control Phase restores Confederate Columbus, KY and places Union Kansas City. No Border State converts: West Virginia has3 Union PCs, Missouri2, Kentucky no Union PCs and Confederate Columbus. Normal attrition reduces Washington5 to4 and Manassas3 to2. Spring ends with Union19 SP, Confederate12 SP, Union SW96(-), Confederate SW101(+). The Kansas event's one new SP offsets the Union attrition loss. The game continues to Summer.

## Summer reinforcement and actual hands

Union receives18 SP: Washington8, Cincinnati6, St Louis4. Confederates receive9 state SP and3 blockade-runner SP. The four printed blockade dice are1,2,3,6 against level1. North Atlantic fails; the2-SW penalty plus negative change-of-fortune adjustment3 changes Confederate101(+) to96(-). The other three runners place one SP each in New Orleans, Mobile and Savannah.

Before strategic movement the totals are37 Union SP and24 Confederate SP. Union moves10 SP within its15 capacity; the Confederacy moves7 within7. The full source/destination ledger is in the JSON. Washington sends2 to Fort Monroe and3 to Cairo; Pittsburgh's2 go to Columbus, OH; Springfield IL, Philadelphia and Cincinnati each send1 to Cairo. The Confederate transfers give Manassas6 total SP, Nashville3, Columbus KY3 and Knoxville1.

The specified arriving-general destinations are fixed before the given identities are revealed. The example's known reveal is a fixture, not permission for the bot to choose a placement using an unrevealed identity. Stuart converts one existing Manassas infantry into his cavalry brigade; Manassas stays6 total SP, not7. The type/identity conversion is distinct from reinforcement.

| Faction | Summer hand |
| --- | --- |
| Union | 11,83,84,56,71 |
| Confederate | 88,41,60,102,82 |

## Complete Summer Strategy phase

| Normal round | Card and checked operation |
| --- | --- |
| C1 | Actual Minor Campaign88 establishes Confederate initiative. Price moves his2 infantry from Fayetteville via Clarksville/Little Rock, picks up Little Rock's1, returns via Clarksville/Fayetteville and ends Springfield MO with3. Polk moves Memphis's1 to New Madrid. Components are distinct. |
| U1 | Nathaniel Lyon11 places three legal Missouri PCs: Ironton, Lexington and St Joseph. With St Louis/Kansas City, Union has5. The card is discarded. |
| C2 | Tennessee Confederate41 adds2 infantry in Nashville, making5. |
| U2 | Major Campaign83 uses three distinct forces: Fremont's Missouri operation, a3-SP Division from Columbus OH, and a2-SP naval assault from Fort Monroe. Only one activation is naval. |
| C3 | USS Monitor60 is spent as2OC to create the Army of Tennessee with Nashville's5 SP under A S Johnston. Its event does not fire; there is no invented ironclad removal. Creation incurs no SW penalty in this fixture. |
| U3 | Major Campaign84 activates the AoP, Banks and Buell separately. The AoP's Manassas attack draws actual held interrupt102; details below. |
| C4 | Foreign Intervention82 is the last Confederate card. SW96 is below its event threshold, so it is used asOC to create Northern Virginia under J Johnston, with5 SP including Stuart. No event effect or card removal occurs; reshuffle is required. |
| U4 | Hunley56 is used as1OC to relieve McDowell. Medium-battle defeat gives no large-battle discount: Union loses full6 SW,96(-) to90(-). McClellan commands the AoP; McDowell returns next turn. |
| U5 | Anaconda71 increases blockade1 to2. It does not also grant amphibious+2. Confederate hand is empty, so Union plays these final rounds consecutively. |

### Campaign83 conservation and amphibious result

Fremont starts in St Louis with6 available infantry, takes4 and leaves2. He collects Kansas City's1, drops2 at Jefferson City,2 at Rolla,1 at Ironton, and returns to St Louis where the2 originally left remain. The source's final St Louis2 is not an unexplained new unit or an extra pickup from another location.

The Division moves Columbus OH's3 infantry, drops1 in Wheeling and ends Lewisburg with2. It never picks up. The naval force takes2 from Fort Monroe, leaving1 with Butler, and attacks ungarrisoned Fort Pulaski. Published dice are Union1 plus4 and Confederate2 plus2. The CRT shows1/1, but the fort has zero actual SP and the Union keeps1; the surviving attacker wins the ungarrisoned-fort tie and occupies. A Union PC is not placed until the later Political Control Phase. The fort's nominal defense is not counted as a lost Confederate reinforcement SP.

### Campaign84, real-card response and unequal hands

The AoP leaves Washington with6 of7 infantry, retaining1 garrison. It goes through Frederick without collecting its existing1 yet, then attacks Manassas. The Confederacy spends actual held102 to bring J Johnston's1 from Winchester through Strasburg into Manassas, making7 Confederate SP including Stuart. This is a response card, not a free reaction deck effect.

The given battle dice are Union5 plus1 and Confederate3 plus4. Both lose2 SP; the unstarred tie is a Confederate victory. Union's surviving4 retreat to Frederick and combine with McClellan's existing1, making5. Confederates remain5 total, one being Stuart. Neither modified roll reaches10, so this battle does not trigger a general-casualty roll.

Banks moves2 from Harpers Ferry into emptied Winchester. Buell takes6 plus Rosecrans from Cincinnati along Falmouth/Lexington/Somerset/back to Lexington/Frankfort/Louisville/Lebanon, leaving one infantry in each of the six distinct occupied KY spaces. Rosecrans is the Corps' single companion. No component from the AoP or Banks operation is reused.

After interrupt102, the Confederacy has only82. It still takes normal C4, then has no fifth normal play. Union still plays U4 and U5. Each faction has spent exactly five real Summer cards: Union five normal plays; Confederacy four normal plays plus one interrupt. Both hands end empty.

## Political Control, SW and attrition

Step1 places Union PCs at Jefferson City, Rolla, Wheeling, Lewisburg, the six occupied KY spaces, Winchester and Fort Pulaski. Confederate Springfield gains a PC. Capitals have not been displaced.

The Fort Pulaski PC/capture effect yields Union+1 and Confederate-1. Applied at the capture/PC placement, the Union's negative-to-positive fortune adds2:90(-) becomes93(+); Confederate96(-) becomes95(-). The printed narrative groups this fort accounting with the following state accounting; the final total is identical.

Step2 gives the Union first control of West Virginia (+5) and Missouri (+10), reaching108(+). WV has5 PCs before automatic fill, exceeding its4 requirement. Missouri has7, meeting7. Automatic Union PCs appear at Franklin and Charleston WV and Greenville MO. Enemy-occupied Springfield/New Madrid are excluded. Kentucky has6 Union PCs and needs7, so it does not convert. The step3 Fall weariness/guilt charges do not occur in Summer.

| Attrition location | Before | Normal loss | After |
| --- | ---: | ---: | ---: |
| Union AoP, Frederick | 5 | 1 | 4 |
| Union Cairo | 7 | 2 | 5 |
| Confederate Nashville | 5 | 1 | 4 |
| Confederate Manassas | 5 including1 cavalry | 1 infantry | 4 including1 cavalry |
| Confederate Springfield MO | 3 | 1 | 2 |
| Confederate Columbus KY | 3 | 1 | 2 |

All other occupied stocks have at most2 SP. The example assigns no additional forage loss; this trace does not generalize that result to arbitrary detached cavalry/coastal/OOS cases. The JSON retains every changed infantry stock and the cavalry separately.

## Terminal accounting and retained limits

- **Final Summer stock:** Union31 SP; Confederacy20 SP, including Stuart exactly once.
- **Final SW:** Union108(+), Confederate95(-), matching the printed result.
- **Blockade:**2; amphibious modifier unchanged0.
- **State control:** Union Missouri and West Virginia; Kentucky remains uncontrolled.
- **Cards:** all hands empty; removed IDs29,42,43,44,68,91. Twelve of the18 played cards are eligible to return with112 unplayed cards:124-card reshuffle. Foreign Intervention82 and Lyon11 are among them.
- **Ending:** no campaign automatic victory, Summer is not the final1861 scenario turn, advance to Fall. The deck requires reshuffling because82 wasOC. No random reshuffle order is manufactured by this accounting script.

The script does not validate every omitted intermediate map edge, general eligibility from a complete board, supply path, event condition, Campaign component identity at per-SP-ID granularity or the bot's choice generation. It validates actual-hand spending, declared movement conservation, given combat accounting, known political thresholds, direction-sensitive SW arithmetic and the final phase totals for this explicitly supplied fixture. Broader response and phase-math components should be audited independently rather than treating this single trace as proof of all rules.
