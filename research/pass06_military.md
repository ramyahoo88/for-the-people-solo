# Pass06 military activation: interception, protected resource, casualties and forced stop

## Scope

This is one complete selected Union activation, including one legal human Confederate response and one fixed battle branch. It is not a full Strategy round pair, full turn, campaign, complete action generator or strength experiment. The named public board and permitted source routes are manually source-grounded; unnamed units are stipulated not to affect this local activation. No full history from scenario setup is reconstructed.

`evidence/pass06/military_plan.json` freezes the executed inputs. Preliminary CRT queries informed this deliberately constructed case; it is exploratory development, not a fresh statistical confirmation sample. Dice are explicit, not random: ordinary interception1, battle1/1, required casualty4/4. One amended execution has30passing checks and repeats byte for byte. Repeating this record does not add another game or independent performance sample.

## Actual local position and sources

An existing Union Army in friendly Clarksville contains6infantry, commanderGrant, subordinatesSherman/Thomas, one existing Unionelite marker, no cavalry. Its command and density are legal. Grant's actual printed strategy/offense is1/3, Sherman offense3, Thomas offense2. All three source sprites were displayed; J.Johnston's face confirms defensive2. Source counter hashes are in `data/module_generals.json`; the script hashes that input.

Unoccupied Confederate Nashville is an unspent5-value Resource Space with no fort. J.Johnston commands4infantry at friendly Murfreesboro. Both forces are supplied. The Army's Clarksville LOC runs through UnionDover, with a suppliedUnionfort/oneinfantry and unobstructed river access toCairo. After entry intoNashville, the attacker can trace through its friendly entry-originClarksville. The defender's LOC is independent of that origin.

BowlingGreen andFranklin are Union controlled. Murfreesboro is the sole legal friendly-controlled supplied defender retreat destination. Its post-retreat CSA supply chain is Murfreesboro–Tullahoma–Chattanooga–MissionaryRidge–Dalton–Kingston–Atlanta, with a CSAfort/oneinfantry atChattanooga and unspentAtlantaResource. No other interceptor, pendingmandatoryevent, elite/cavalry modifier or optionalgeneral ability applies. These complete local supply/control stipulations are caller inputs, not graph-generated conclusions.

The immutable supplied map member `images/FTP map-2014C BR.png` (SHA256`be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`) shows the Clarksville–Nashville and Nashville–Murfreesboro rail links. The short Clarksville–Nashville black rail with ties is above the separate blue Cumberland. Root briefly questioned that first edge after an ambiguous crop, then independently retracted the river-only hypothesis after a fresh source zoom; no edition conflict or nonexistent-edge conclusion is retained.

Union holds actual15(Mosby'sRaiders,1OC),12(CabinetIntrigue,3OC),68(LincolnDeclaresSouthernBlockade,2OC); the public opposing hand count is2. These are a normal mid-turn remaining hand, not an additional deal. Confederate identities are never supplied to `policy.choose`.

## Actual policy choice and human response

The face-up Dispatch is USA-07, whose first purpose isATTACK and actual press gate is18/36. Four useful candidates are supplied: three actual payments for the same Army attack, plus the legal useful68blockade event at a current blockade value below its cap. Thus there are two distinct effects, not four independent military plans. Actual `choose` selects15asOC: Grant's real1OCcost is paid, the card is discarded and its enemy event does not fire. Union retains12/68; no replacement is drawn.

The human Confederate chooses a legal ordinary J.Johnston interception into Nashville as the Army enters. This is not represented as an independently optimized or generated CSA decision. The whole4SPCorps moves; a light package is not substituted. A fixed1roll succeeds against actual defensive2. The one ordinary interception attempt is now spent for this enemy move. It costs no Strategy card and creates no replacement draw. Success causes immediate battle; no retreat-before-battle is inserted afterward.

## Actual battle and stopping

Army-versus-Corps uses Grant3+Sherman3+Thomas2; the existingelite1is committed, giving finalUnionDRM9. Johnston2+successfulinterception2givesCSA4. At6:4 neither side earns a force-ratioDRM. Both are supplied, no fort is present and the Army-vs-Army cavalry intelligence penalty does not apply. Total10SPuses mediumCRT.

ProtectedNashville ignores the printed attacker asterisk. The conditional surviving occupation count is18/36, exactly the actual press gate; it does not meet the24/27ordinary/cautious gates and is not a certified certain win. General-casualty effects outside the scoped forecast are resolved explicitly for the selected branch.

Battle1/1 produces modified10/5: the mediumCRT inflicts3CSA and1Union SP losses. The Union wins3against1without needing the ineffectiveasterisk. Army5occupies Nashville; Johnston1retreats as a whole force to solePriority1Murfreesboro, with its independent LOC and no enemyPCextra loss. No surrender, naval retreat, general transfer or leader reassignment occurs.

Because the Union rolled modified10, both sides require7.7casualty determinations; neither3:1/OOS exemption applies. FixedUnion4avoids its1–3loss; fixedCSA4avoids its1-onlyloss. Grant is also protected as Army commander with actual subordinates and no concentrationcard exception. All generals remain. The committedelite remains because actualUnionSP loss1is less than2.

PrebattleUnion6is less than twiceCSA4, so5.73/7.32ends movement despite the Union victory. The Army has nominally spent only1of6movement spaces, but cannot use the remaining5after the stop. In particular it cannot spend a new point to convertNashville. Its PC remainsCSA; no resource destruction or5SWaward occurs now. A later legal PoliticalControlPhase could change that if infantry/LOC/control conditions still hold, but that future is not executed here.

BothSWstates remainUSA100(+)/CSA100(-), because this is a mediumbattle and no other immediateSWtrigger occurs. Union localinfantry7→6, CSA5→2, exactly1+3losses. Hands and separateDover/Chattanoogagarrisons are conserved. No additionalAction/SP/SW/movement was created.

## Preserved development failure

The first candidate calculation accidentally used the unprotected-space forecast27/36. With the actual ResourceSpaceflag, the Grant+Sherman-onlyDRM6case is15/36 and fails even press18. The initial script correctly stopped on its assertion before saving a valid trace. `military_exploratory_resource_omission.json` retains that initial plan and correction; it must not be counted as a played legal bot attack. The amended constructed case explicitly includes actualexistingThomas andelite, and the new casualtywindow, before its recorded execution. It is not evidence that the bot may add a leader or elite mid-operation.

## Reproduction and limits

Run `python3 scripts/pass06_military_trace.py`. Records: `military_trace.json`, `military_trace_output.txt`, `military_reproducibility.json`. Independent response review checks the source/map/CRT, retreat ownership, continuation and casualty conditions separately.

The script does not enumerate arbitrary targets/routes, generate all legal reactions, calculate LOC from a graph, optimize human defense, adjudicate later political phases or complete a game. It follows only the declared local position and inspected branch. No full campaign, physicalplaytest or real-browser test was performed. Sources: official2024rules5.14/5.26/5.29/5.73/5.81/5.83,7.32/7.43/7.51/7.53/7.61/7.7/7.81,8/11.1/12.2/12.3; suppliedmap andactualcounter/cardfaces.
