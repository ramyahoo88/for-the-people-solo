# USA009 naval audit — frozen precheck

**Rules-legal conditional action; execution blocker found before actual47.** The unchanged source permits normal naval EC only for #57/#58 and rejects the actual #93 with `RulesBlocked(subsystem="naval_event")`. The frozen source hash and exact branch are in `evidence/pass22/USA009_naval_precheck.json`. No game execution, source edit, future RNG or private/opponent-hand inspection was performed by this reviewer.

## Source and actual permission

Frozen own-public hash `efa5a6f4ac3c38a6330ee57f00b41207a5cd016be77c695bddeba27a9cc93531` matches the frozen own plan `evidence/pass13/operator_pilot/USA_009.json`. The original unmodified module's `images/093.png` was extracted and freshly viewed: Strategy Board is a Union 2OC event granting one naval move of up to three SPs plus one optional general. There is no admiral/gun bonus or starred removal. Card56 was separately viewed: CSS Hunley is 1OC, a CSA event; a later Union OC conversion would not invoke its event. Face/map member hashes and all static dependencies are retained in the JSON.

The permitted force is the actual three Washington infantry, no general/cavalry. Rules5.43/5.44/6.11/6.12 allow ungeneral naval entry and detachment; Washington retains its Army,12 infantry, all five regular generals, fort and capital. This is ordinary small-force event movement, not a Campaign or Army-size move.

## Positive route, control and arrival

I independently viewed the original map's Washington–Aquia Potomac mouth and Fort Fisher labelled WILMINGTON. The network's Potomac chain is Washington,DC → Acquia Creek → sea; its sea link reaches Fisher, and its coastal guard binds Fisher to Wilmington,NC. These internal sea stations describe water access and are not invented playable spaces. Rules6.11/6.13/6.22/6.63 support that route. Acquia has no Confederate fort/ironclad or other naval weapon in the frozen public view: Union sea pressure reaches the Potomac, and no Running the Guns roll is due. Fisher is assaulted as the coastal endpoint, not passed to reach Wilmington. Its hostile control blocks its associated mainland port under6.61/6.62.4/6.82; that does not bar the direct fort assault.

Washington is a friendly port with public northern rail/port supply connections, so the naval attack carries its real source LOC under8.12/8.3. The landing's future conversion LOC is positively supported by the outward coastal connection and the official printed pp7–8 Pulaski example, which expressly leaves the fort enemy-PC after its amphibious occupation and later converts it with supplied infantry. Coastal OOS immunity alone is not treated as an LOC proof.

## Conditional CRT, occupation and payment

Official2024 printed p29 and p34 were freshly rendered and read. An empty coastal fort still requires the amphibious CRT: nominal0 defenders, Small3SP, automatic ungarrisoned-fort force-ratio +4, actual amphibious track0 and card93 bonus0 against fort+2. Final DRMs are **4/2**. No general, weapon, resource/capital or invented bonus applies.

All36 independent d6 pairs were enumerated from the printed Small table and compared exactly with the pure conditional `src.combat.resolve_roll`, without using a game/RNG object. The attacker reads SmallDef at modified5–10: raw1 or1*. The fort reads SmallAtt at modified3–8: raw1 in every pair. Rule7.32 compares those raw results;6.81 gives every tied result to a surviving attacker. Under7.81 the zero-SP fort nevertheless inflicts one real Union loss, while its own actual loss is0. Every pair leaves **two Union infantry occupying Fisher**, no continuation. A one-SP attempt loses its sole SP and has0/36 surviving occupation, without mutual-elimination rescue. Full36-row evidence is in the JSON.

Occupation retains Fisher's implicit CSA PC and Wilmington's guarded-port status. It produces **no fort-capture SW**; both sides stay103(+). A later actual lawful OC/phase PC conversion is separate under11.1/11.3A and6.82, and only then triggers12.11 plus12.4 as applicable. No future56 play, future reinforcement phase or scenario result is credited now. Actual responses that alter the battle require recalculation; no hidden card is presumed absent.

## Execution gate and next review

The immediate required correction is exact #93 normalEC permission with zero guns/assault bonuses, preserving the ordinary3SP cap, source/route/response guards and real one-card ledger. Root owns the coherent checkpoint, unchanged-source atomic attempt/halt and any code correction. This review is not clearance to replace93 by an OC, simulate a future battle, or advance around an unsupported gate. Revised source and actual47 remain to be reviewed after root supplies them.
