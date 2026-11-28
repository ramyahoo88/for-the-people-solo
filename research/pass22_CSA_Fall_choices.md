# CSA Fall 1861 operator choice

Frozen Step B choice for the existing turn 3 position in `reinforcement_B_CSA`, based solely on `evidence/pass13/operator_pilot/public_CSA_current.json`, public view hash `d43e6852b88082ee7f0979ce881b84effb519ba528f4feb36864240e94f2ebab`. Static policy and map data, plus the official 2024 text in `research/rules_2024_layout.txt`, supply procedure and route permissions. No opposing hand, private state, journal, future draw, general identity or opposing plan was consulted.

The choice is in `evidence/pass13/operator_pilot/FALL_B_CSA.json`. It uses the normal strategic payload, without route keys in transfers.

Richmond is the first need. It currently has one infantry and Stuart's one cavalry SP. The public Union 15-infantry Army can threaten it through Manassas; Pope's four infantry have an ordinary approach through Strasburg, Staunton, Charlottesville, Gordonsville and Hanover, so merely strengthening Manassas does not remove the capital threat. The concrete goal is seven infantry plus existing cavalry: eight total SP, denying the 15-SP Army a 2:1 force ratio. This is a finite defensive deficit of six infantry, not a guarantee that the capital cannot fall. It requires no unknown card or arriving general.

Manassas is the secondary need. Its concrete goal is eight infantry: fifteen attacking SP would then fail the ordinary 2:1 victory-and-continue threshold. Only one strategic capacity remains after Richmond. The selected transfer raises Manassas from one to two; six of that secondary deficit remain unfilled. This limitation is recorded rather than waived.

| Order | Donor | Recipient | Infantry | Donor left | Recipient after | Capacity left |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Mobile | Richmond | 2 | 0 | 3 infantry + Stuart | 5 |
| 2 | New Orleans | Richmond | 2 | 0 | 5 infantry + Stuart | 3 |
| 3 | Charleston, SC | Richmond | 1 | 0 | 6 infantry + Stuart | 2 |
| 4 | Morehead City | Richmond | 1 | 0 | 7 infantry + Stuart | 1 |
| 5 | Chattanooga | Manassas | 1 | 0 | 2 infantry | 0 |

The selected remote donor class has no separately established infantry deficit and no stationary general, Army, capital or essential link to the capital-defense objective requiring infantry left behind. Apply greatest removable surplus first; Mobile precedes New Orleans by theatre order. Among the one-SP sources, the face-up East/Center/West, ascending-name order yields Charleston SC, Morehead City, then Chattanooga. No generic guard is invented at every resource or port. The permanent New Orleans fort persists after its infantry leave. This exposes its empty fort to a possible Union naval response from the captured coastal fort; the higher-priority capital need governs, and its defense is not claimed to remain equivalent. The threatened Charleston WV field force is preserved. Generals at Fayetteville, Memphis, Nashville and Manassas retain their actual support.

## Route witnesses

All named connections below are railroad links available in turn 3 in the static map transcription. Every space is CSA-controlled and free of Union SPs in the sole public view. The sources have a friendly land LOC to resources or the capital. The witnesses are not ordinary activation routes and do not imply an ordinary movement permission where one does not exist.

- **Mobile:** Mobile → Pollard → Greenville, AL → Montgomery → Opelika → Newnan → Atlanta → Kingston, GA → Dalton → Cleveland, TN → Knoxville → Rodgersville → Saltville → Wytheville → Lynchburg → Appomattox Court House → Burkeville → Amelia C.H. → Richmond.
- **New Orleans:** New Orleans → Springfield, LA → Holmsville → Jackson, MS → Canton City → Winona → Grenada → Oxford → Grand Jct → Corinth → Tuscumbia → Decatur, AL → Steven → Chattanooga → Missionary Ridge → Cleveland, TN → Knoxville → Rodgersville → Saltville → Wytheville → Lynchburg → Appomattox Court House → Burkeville → Amelia C.H. → Richmond.
- **Charleston, SC:** Charleston, SC → Branchville → Columbia, SC → Chester → Charlotte → Salisbury → Greensboro → Hillsborough → Raleigh → Weldon → Hickford Jct → Petersburg → Richmond.
- **Morehead City:** Morehead City → New Bern → Goldsboro → Weldon → Hickford Jct → Petersburg → Richmond.
- **Chattanooga:** Chattanooga → Missionary Ridge → Cleveland, TN → Knoxville → Rodgersville → Saltville → Wytheville → Lynchburg → Charlottesville → Gordonsville → Culpepper → Manassas.

Official 10.21 allows in-supply existing infantry to move through friendly railroad spaces. None of these transfers needs the Army receipt exception. Official 10.22 limits CSA movement to seven infantry. 10.23 is not invoked; no sea/river transfer is used. The B&O exception in 10.24 exists for Union strategic movement and LOC and is not an ordinary movement link; this CSA choice does not use it. The Greensboro–Danville and Meridian–Demopolis 1864 rails are not used. Official 10.1B and 10.7 skip Step A in Fall 1861: there is no reinforcement placement or extra SP. Stop once the actual seven-SP capacity is exhausted. No moved infantry is re-donated.

This is one bounded paper-policy operator decision, not an exhaustive optimality claim. No game, source, tests or package execution was performed by this actor. No future identity or card was planned for Step B.

## Step C: blind regular destinations

After the actual strategic transfers and Union's empty Step C, the fresh sole own-public view is in `reinforcement_C_CSA`, hash `165597dd8a645a75c84c9849600af97b980604950b3de68bed7266cee226f8e1`. The separately frozen choice is `evidence/pass13/operator_pilot/FALL_C_CSA.json`.

The printed Fall1861 CSA cohort has two regular arrivals and no cavalry arrival. Announce **Richmond, then Richmond**, each before drawing that arrival's identity; keep both face down until the official simultaneous reveal. The cohort count comes from the static printed turn3 schedule/example, not from future identities or the pre-initialization public pool counts of zero.

There is no CSA Army and no active objective. Under procedure H, the largest supplied infantry field force with capacity is therefore Richmond: seven infantry, compared with four at Charleston WV and two at Manassas. The first face-down placement does not change that infantry ranking. Richmond has a friendly LOC and eight total existing SP including Stuart. Stuart plus both face-down arrivals make three generals, so the combined placement satisfies 10.61's SP-based capacity. No newly revealed rating changes a destination, no cavalry conversion is needed, and no Army creation or command assignment is included. The actor has not executed the general draws or reveal.

## Fall initiative: actual held Campaign commitment

The fresh post-deal own-public view has hash `f2eb42f812e4b44dbb6836ec49190b04031f0ddb285f5aef24f4a59451b58a81`, phase `initiative`, and six actual CSA cards: 78, 99, 90, 130, 103, 76. Publicly revealed new leaders are now usable public facts. The frozen initiative choice is `evidence/pass13/operator_pilot/FALL_INITIATIVE_CSA.json`: **CSA first, committed Minor Campaign99 as event** under official3.31.

The paper exception applies to the public capital crisis. The 15-infantry Union Army can go from Washington through weakly garrisoned Manassas and continue toward Richmond on a qualifying victory. Pope's four infantry have their own six-link ordinary approach to the capital. This is a route-based public threat, not knowledge of the Union hand or a claim of certain battle results.

The actual held Campaign permits a concrete two-force defense. The first contemplated Corps move is Van Dorn with five infantry plus Stuart from Richmond through Hanover–Gordonsville–Culpepper to Manassas. Manassas then has seven infantry plus Stuart, eight total SP: fifteen attacking SP cannot satisfy the ordinary at-least2:1 victory-and-continue condition. Pemberton remains at Richmond with two infantry and its fort. The second contemplated distinct Corps is Smith with Charleston WV's four infantry and Beauregard, through Lewisburg–Wytheville–Lynchburg–Appomattox Court House–Burkeville–Amelia C.H. to Richmond. This is seven land links, within eight, avoiding Pope's adjacent Strasburg route. Richmond then has six infantry and its fort with three regular generals.

The first force's cavalry is a legal sole companion and offers the real7.23 discretionary-retreat benefit. Its combat rating is not added to a regular-led Corps; cavalry intelligence does not apply in an Army-versus-non-Army battle. Both sources satisfy stationary support after departure; both destinations are supplied. No Army marker is created. Every activated component is distinct under4.31, and actual responses must be resolved before committing the second movement. This initiative decision commits the real Campaign card and grants no free action; the normal Campaign play still needs the fresh normal-round public hash.

## Live Campaign99, first activation

The actual first-slot own-public request has hash `045f0708325614bfff3e07807f3cca89a7e37b806438dbce79d0a570f6ce7198`, empty used ledger hash `571eab334e29f288496bdb47c1aaeae760f0faa17dec0ae25913da3ff2526a05`, and Card99 already reserved. `campaign_046/decision_01.json` freezes Van Dorn with five infantry plus Stuart from Richmond to Manassas.

The freshly selected normal route is **Richmond → Hanover → Fredericksburg → Manassas**, source records `east:0036`, `east:0040`, `east:0110`, with modes rail, rail, road. This shorter three-link route supersedes the four-rail-link contemplation above; that earlier route was not executed. No rail bonus is claimed. The native Corps allowance is eight, and neither intermediate space has an eligible adjacent public Union land interceptor. The CSA infantry already at Manassas bar an enemy interception into that destination.

The field package totals six SP, with Stuart as the sole optional companion. Pemberton and two infantry remain in fortified Richmond. The destination becomes eight total SP and the recorded Manassas need is filled; stop there. This freezes no second activation and predicts no response or RNG outcome. All further choices require the actual next public request and used ledger.

## Actual cancellation and fresh second activation

The actual first-slot ledger in `campaign_046/public_request_02.json` records **cancellation at Richmond**, not the contemplated transfer. Manassas remains at two infantry; Richmond remains seven infantry plus Stuart. The cancelled activation still marks Van Dorn, Stuart, and five Richmond infantry used. The preceding first-slot section records the intended result, not an observed result.

The fresh packet hashes are `357ab1015099e8d723e981e82e4e5950ebade42bc0108aa5b8291468101178fd` and ledger `0d640fad65c0be985376e1d91a3c73f4f9dcb1ab4925f878d3537f08f1ee1478`. `campaign_046/decision_02.json` chooses a wholly unused force: Smith with four Charleston WV infantry and Beauregard, moving directly to Richmond through Lewisburg, Wytheville, Lynchburg, Appomattox Court House, Burkeville and Amelia C.H. The exact source records are `east:0103`, `east:0104`, `east:0027`, `east:0030`, `east:0031`, `east:0032`, `east:0035`. Two road links and five rail links cost seven normal Corps movement points; no rail bonus is claimed.

After the failed gate transfer, this fresh choice reinforces the actual capital directly by four infantry. Its intended endpoint is eleven infantry plus Stuart, with Smith supplying the highest-P regular command and its defense rating one. It does not claim that Manassas was strengthened. Both source generals move so none is stranded without infantry or a fort; no first-slot component moves again. Stop at the capital, subject to actual responses. The decision uses the one remaining paid Campaign activation and no additional card or SP.

## Accepted Campaign result and next normal choice

The next actual own-public view confirms the second transfer: Richmond now holds eleven infantry, Stuart and the four regular generals. Manassas remains at two. The preceding cancelled first activation was not replayed. The public Union Army is now at twelve infantry after the actual Fort Fisher operation; two Union infantry occupy Fort Fisher, whose PC remains implicit CSA in this view. No SW change from that operation is assumed.

`CSA_011.json` is bound to fresh hash `e40ee5d595b539fbcb1266ce1fa3fa1635ccdfabc464dadc9fe87af73da043cb`, current CSA strategy round after one completed normal play each. The new Dispatch is CSA-13, press ATTACK, but public capital defense has priority. Use enemy2-OC76 to create the **Army of Northern Virginia in Richmond**, with highest-local-P Smith commanding. Its twelve total SP and five generals satisfy the official creation and organization rules; the marker is absent from public armies and the Army return track is empty. This consumes one OC function and moves no force.

Higher-P A Johnston, J Johnston and Bragg on the map trigger one flat2-SW penalty under5.22. With the actual direction change, CSA103(+) becomes98(-). The penalty is not repeated per higher-P general. The official1861 endpoint checks Union control of MO/KY/WV or CSA SW<80 for Union victory, and CSA control of MO/KY or Union SW<85 for CSA victory; the current position meets neither side's condition. Army creation is a concrete capital-defense choice, not an immediate victory claim, and the known Fall/end-turn effects retain their actual timing. No opponent hand or future card was used, and this actor has not executed the action.

## Next normal event after the actual Fort Fisher PC conversion

The fresh own-public view has hash `f61479124ef8fc318f38c502ff1ace64d250057efd8e0446ed8b9581a278f8a8`, CSA-06 Political Endurance, Union104(+), CSA97(-), and an actual twelve-SP CSA Army in Richmond. Fort Fisher now has USA PC and two USA infantry. The action in `CSA_012.json` is the first useful EVENT purpose: play held90 as the CSA event for direct Union SW pressure.

The verified actual090 face prints **Union SW−2**, with removal after event use. An initial uncommitted recollection of−3 was corrected before freezing or execution. The card's−2 and the separate changing-fortunes−3 reduce Union104(+) to99(-); CSA97(-) stays unchanged. No draw, movement, extra operation or PC effect is granted. The direct effect is completed immediately, rather than establishing a geographic objective. Union99 remains above the1861 CSA victory threshold<85; Fall weariness still waits for its official checkpoint. This is a current-hand event choice, using no opposing hand or future card information.

## CSA-10: useful fort before an attack

The fresh own-public hash `587cfd00225b0abc2c53a67e974fd97d6d47ac789159341c832eaca0805445d8` shows CSA-10 with SECURE/FORT/ATTACK priority, three held cards78/130/103, two opposing cards, Union99(-), CSA97(-), and the supplied twelve-SP Army still defending Richmond. `CSA_013.json` spends enemy3-OC130 to build the one available CSA fort in **Memphis**, keeping Polk and its existing one infantry in place. No source/game execution was performed by this actor.

The concrete public threat is Fremont's one infantry at Union-controlled Forts St Philip/Jackson. Its navigable Mississippi route to Memphis passes New Orleans, Baton Rouge, Port Hudson, Grand Gulf and Vicksburg; New Orleans' actual fort requires Running the Guns. Conditional on reaching battle, unfortified Memphis's resource-protected small CRT at A0/D0 permits three surviving attacking occupations in36 pairs: attacker dice4–6 with defender die1. A fort's real+2 defense removes that one-SP capture prospect. This protects an unspent5-SW resource and creates a real present river gate, rather than receiving credit for post-1861 reinforcements.

Two preliminary ideas remained unexecuted. A legal Van Dorn land attack on Fort Monroe had a31/36 conditional occupation tally, but useful FORT precedes ATTACK on this Dispatch; no attack payload was frozen. A Van-Dorn-alone comparison was raised as an unadopted hypothesis. The literal printed procedureD still defaults a field Corps to one eligible extra general when no cavalry benefit governs; it would therefore carry Pemberton under that default without inventing a current combat DRM or casualty benefit. The sectionF plan comparator did not silently replace that package rule. A preliminary Nashville fort idea failed the final primary6.42 check: against the examined three-SP/O1 naval package, A JohnstonD1 plus resource asterisk cancellation already prevent a formal attacking victory. Amphibious loss forces retreat even if the defender dies; the land eliminated-defender occupation branch cannot supply a defensive benefit there. Nashville was therefore excluded before any artifact or execution, leaving Memphis as the useful next resource/gate target. Card130 is paid only as OC and supplies no Union battle event or replacement draw.

## Approaching the last political check

The next fresh own-public hash is `86f25f18e02befd5fbf22dbf65330a7d750f8145dfb82b0588e0bdbfedb747d6`: two held CSA cards78/103, one opposing card, fresh CSA-24 West/East/Center with ascending ties, Union102(+), CSA96(-), and the capital Army intact. The actual Memphis fort has exhausted the CSA counter pool. Actual Union control of Pulaski has opened its sea gate; no unknown opposing hand or future play was inspected.

Main priority5 applies with two CSA cards and at most one opposing card. `CSA_014.json` spends78 as3OC to place CSA PCs in **Greenville MO, Ironton, Jefferson City**, the first three eligible ascending Missouri names. All are neutral Border State spaces without enemy SP, PC or fort;11.3 permits them with no invented adjacency condition. Missouri wins the theatre tie over equally distant Kentucky and moves from one to four CSA PCs. The finite objective is seven at the actual political checkpoint, with at most one later normal play remaining in its two-play commitment.

Held103 is retained for an actual response or a fresh next decision; its possible3-OC follow-up is conditional on the last opposing action and actual remaining eligibility. No second card is promised, no state/SW effect is awarded early, and the printed78 event does not fire. Reaching Missouri alone would not fulfill the1861 CSA MO-and-KY condition; the real<85 Union-SW alternative and all official end-turn timing remain unchanged.

## Last normal play and mandatory-phase projection

The actual last own-public packet has hash `354011ee6a6995a0c6e1dd5f4b509311b8e3a2c31e0e72a38ff651cf895e3a0d`, held103 only, zero opposing cards, and Missouri still at four CSA PCs. `CSA_015.json` spends103 as3OC to place **Kansas City, Lexington MO, Rolla** in ascending order, reaching seven. It is the second normal play of the written Missouri objective; state control and its effects still wait for the actual phase. The card's concentration/interception event does not fire.

The last Union move has materially changed West Virginia. Its infantry occupy Weston and Charleston WV, both currently CSA PC and both supplied by actual Union connections. Their mandatory conversions give Union five of the seven spaces, meeting control of the former CSA state. A six-space Army from Richmond cannot reach either occupied target, and a detached Corps trying to clear Weston faces a legal successful-interception branch from Charleston that fails the voluntary battle screen. The obtainable Missouri gain is therefore retained after reassessment, rather than pretending the WV threat disappeared.

The known state effects are CSA+10 for first Missouri control, CSA−5 and USA+5 for West Virginia transfer. Under12.4 the affected CSA player prefers WV loss first and MO gain second in the same state/SW segment:96(−)→91(−)→103(+). The reverse ordering would produce100(−), so it must not be silently treated as the owner's chosen order. USA102(+) becomes107(+) from WV and then99(−) after the later Fall−5 weariness and−3 reversal. Confederate War Guilt does not apply without Emancipation; remaining Confederate river forts prevent the Mississippi bonus. No occupied new resource or displaced capital adds another known penalty, and attrition does not eliminate either Army.

With Kentucky still uncontrolled, the actual13.2 state combinations are absent for both factions. Projected USA99 and CSA103 also meet neither scenario SW threshold. This is a **projected draw pending actual mandatory resolution**, not an early victory check or permission to skip phases. Stop at the1861 scenario endpoint after those phases; no1862 deal is promised or permitted by this completed scenario.
