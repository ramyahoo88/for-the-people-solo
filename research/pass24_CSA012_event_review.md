# Pass24 — CSA012 actual event review

**Accepted actual50 correctly plays90EC: Union104 plus becomes99 minus, and Confederate97 minus stays unchanged.** The printed event loss is2; ordinary12.4 plus-to-minus fortunes add3. Card90 is permanently removed after its event, with no replacement draw.

The independent [audit](../evidence/pass24/CSA012_actual_review.py) and [receipt](../evidence/pass24/CSA012_actual_review.json) use only frozen own-CSA public views after049/050, the frozen `CSA_012.json`, the played `CSA012_actual_receipt.json`, the actual090 face and static source. Both own-public hashes validate; the frozen choice binds the exact before view `f61479124ef8fc318f38c502ff1ace64d250057efd8e0446ed8b9581a278f8a8`. No private state, journal, opposing hand, future random value, unplayed Union plan or action executor was read/called. No broad tests were run and no source/test/package was changed.

The actual face `tmp/simulation_events/090.png` was visually inspected. Its SHA256 is `678171d8a66da489910a3400979fc4b7c44077d5ff36541456b0cc822ac4d9b5`, matching the declared card metadata and the actual event receipt. It prints Union SW loss2 and event removal. Existing `events.FIXED_SW[90]` already specifies `("USA", -2)`; the actual receipt records `ordinary_delta:-2`,104 plus→99 minus. The source and actual play agree with the face.

The frozen written choice already uses the printed−2 and explicitly distinguishes the separate3-point fortunes loss. Its note acknowledges an initial rough−3 recollection corrected before this written freeze. There is no conflicting frozen/played amount here, no retrospective rewrite of the actual effect, and no source correction required.

| Actual contract | Confirmed result |
| --- | --- |
| Legal real card/window | Held90 is a CSA event, used as one normal EC in CSA's turn3 Strategy round, with no own mandatory Special or unresolved effect. |
| SW | One USA `set_sw` effect: base−2 plus3 fortune gives104 plus→99 minus. CSA97 minus is identical before/after. |
| Payment/disposition | Exactly90 leaves the own hand,4→3, and is appended to the removed zone. Ordinary discard is unchanged. |
| No replacement/extra payment | Public Strategy draw count and opposing card count are unchanged; no resolving residue remains. Existing adapter authorizes zero replacement draws. |
| Normal clock | CSA normal count2→3; USA stays2; Strategy round4→5; USA is next. |
| No bundled material effect | All spaces, SP, cavalry, generals, Armies, forts, resources, PCs/state control, capitals, event flags and objectives are unchanged. There is no movement, PC placement, infantry grant or new geographic follow-through. |
| No early result | The event receipt leaves13.2 end-turn scoring pending; phase remains Strategy and terminal fields remain false/none. Union99 is above the strict UnionSW<85 Confederate victory branch. |

The entire own-public diff contains exactly six fields: current side, normal/Strategy clocks, SW, own hand and removed cards. Every other own-public field is equal. The effect plan contains one SW effect with no pending randomness or random resolution. Because this audit uses public wrappers, it makes no independent private-random-state assertion.

The separate Army48 report and its eighteen precheck/sixteen actual contracts remain frozen and were not modified or rerun. This event audit confirms that Army48's public physical organization remains unchanged across049→050; it does not reinterpret48 or review the intervening Union action. No global strategy-optimality, future battle, certain-defense or scenario-outcome claim follows. The review stops at accepted50, USA to act.
