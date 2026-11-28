# Pass11 — two normal Union plays completing a coastal gate

## Scope and selection

This is one constructed two-play operation: a complete ordinary naval activation followed by a separately paid normal political play. It is **not a whole turn, scenario, campaign, or strength measurement**. Map/LOC/public-threat facts are hand-grounded; `src/policy.py` ranks supplied legal candidates rather than generating every legal action. The normal coastal CRT branch is the same one in the publisher's pp7–8 Pulaski example already reconstructed in pass02. What is new here is actual Dispatch/Strategy-card selection, explicit held-card follow-through, and the intervening PC/SW distinction.

Reproduce with `python3 scripts/pass11_naval_trace.py`. It writes `evidence/pass11/naval_trace.json`: 28 named checks, plus an independent literal-small-CRT comparison of all36 die pairs. Those36 pairs are conditional outcomes, not games. Python `DispatchDeck` seed6 has prior reveals USA-19(setup response),USA-03/USA-16/USA-09(normal rounds1–3), then **USA-02 River Gates and USA-01 The Border Matters** on normal rounds4/5. The script actually consumes all six reveals in order; it does not give an additional normal draw for a response. Seed6 was the first matching seed enumerated0–6 for fifth/sixth IDs02/01, purely fixture construction, without filtering game outcomes. Earlier Strategy plays/board changes are outside this constructed trace; only their Dispatch reveal history is represented. This seed is not a JavaScript-helper deck seed. Strategy cards are the declared real hand, not a modeled random deal. Dice are an explicitly fixed1/2 pair; no favorable-seed search occurs.

## Declared public position

Summer1863. The Union's normal round begins with actual cards **12 Cabinet Intrigue (3OC),15 Mosby's Raiders (1OC),17 CSA Purchasing Agents (3OC)**. All are Confederate events, so Union ordinary OC use does not trigger those events. The Confederate remaining-hand count is0; no unknown identities are consulted. Such unequal hand counts can result from earlier paid responses, but this trace does not reconstruct a full prior turn. No forced event, immediate victory/defeat, capital/Army threat or other higher-priority emergency is pending. Union capital has not been captured this turn.

Union-controlled Fort Monroe has exactly **2 infantry**, no Army/general/cavalry. No departure organizational floor applies, and its soft guard is0: no current essential threatened objective requires infantry there. Its permanent fort and Union PC remain even when emptied. Fisher and Pulaski are Confederate-controlled coastal forts with0SP, no generals or naval weapons; their associated ports Wilmington and Savannah are still open Confederate Blockade Runner Ports with valid Confederate LOCs. No other public force can legally intercept/enter either coastal route/endpoint before the next Union play. The sea voyages terminate at the forts and pass no Confederate coastal fort, ironclad or noncoastal river fort. No land move, Running the Guns roll or Army-size naval privilege is involved.

Falmouth,KY is an unrelated useful neutral Border-State PC target, still neutral with no enemy SP/fort and not a pending state threshold. It supplies a legal political alternative under11.3A. Other positions/threats are screening stipulations; no full-map action enumeration or historical reachability proof is claimed.

## First normal play — real3OC naval assault

Initial objective is **none**, and three Union cards remain, so the ordinary Dispatch purpose order applies. Inspected naval targets are Fisher(East) and Pulaski(Center), both tier4 gate objectives requiring two normal plays for control. For each target both actual3OC payments12/17 are offered. An unrelated useful Falmouth PC play using15 is also offered.

The actual chooser follows USA-02's **NAVAL** purpose before POLITICS, chooses Fisher through its East-before-Center theatre order, then pays the equal-cost enemy-event card12 by ascending card-number tie. This is not an arbitrarily pre-existing objective. Start Fisher's two-play clock before the selection play; one normal play remains afterward.

The exact field package is all2 available infantry. The light1SP package is unavailable for a battle and independently fails all36 capture/survival pairs anyway. A3SP package is not present. Ordinary naval movement permits up to3SP and an optional general; no general is needed under5.43/6.11–6.12. This is a Division naval move:5.43 supplies naval leadership for enemy-port entry but applies Division restrictions afterward. The combat input uses `attacker_force="division"`.

Final battle modifiers are Union **+4** (ungarrisoned-fort ratio) and Confederate **+2** (coastal-fort amphibious defense), with no other modifier. The2+0 battle is Small. Every one of the36 independent die pairs yields raw CRT1/1. The zero-SP fort actually loses0SP, inflicts1SP, and loses a tied battle to the surviving Union1SP under6.81. The pre-recorded1/2 rolls become modified5/4 and resolve exactly that result. No general is present and these particular modified rolls create no leader-casualty window. Arrival ends naval movement, irrespective of the ordinary land continuation ratio.

| Ledger | Before | After landing |
| --- | --- | --- |
| Union infantry,Fort Monroe | 2 | 0 |
| Union infantry,Fort Fisher | 0 | 1 |
| Union casualties | 0 | 1 |
| Fisher PC | CSA | CSA |
| Union hand | 12,15,17 | 15,17 |
| Union Strategy discard | — | 12 |
| Union SW | 98− | 98− |
| Confederate SW | 100+ | 100+ |
| Naval access into Wilmington | blocked | blocked |
| Wilmington Blockade Runner Port | open | open |

The small battle itself changes no SW. Merely surviving in the fort does **not** flip the fort PC, open its mainland port, or earn fort-capture SW. Coastal control follows its PC under6.82. The publisher's p7 example explicitly demonstrates the same delayed-control result for Pulaski.

## LOC before the second normal play

A coastal fort is a port under6.11. Coastal defenses negate naval control over the *associated mainland port* under6.61/6.62.4; the still-CSA-PC Fisher position continues to block Wilmington. Section8.2 allows a port under Union naval control to act as an ultimate supply source, while8.1 excludes the force's own space from the friendly/neutral-PC path condition. A coastal fort's8.3 immunity to out-of-supply effects alone would **not** establish the LOC required for political conversion.

The strongest explicit source check is the worked example across **printed pp7–8**: Union1SP occupies still-CSA-PC Pulaski after its assault; no intervening Pulaski operation occurs; p8 then explicitly lists Fort Pulaski among the spaces converted by **in-supply infantry**, followed by the fort SW effect. That supports this same ordinary occupied-coastal-fort conversion branch. We do not infer a LOC merely because an SP arrived or silently waive11.3A.

## Second normal play — actual1OC political conversion

No opponent card remains and no public intervention has changed the declared position. Reveal the next real Dispatch, USA-01. The Fisher objective is still live with one play left; actual candidates include Fisher conversion paid by15 or17 and the unrelated legal Falmouth PC paid by15. The actual chooser follows Fisher and spends **15 as1OC**, retaining17. This is a new normal card play under11.3A, not a free conversion on landing and not an event placing forbidden coastal-fort PC under11.3D.

Flip Fisher to Union. Section12.11 gives actual+1Union/−1CSA. Ordinary12.4 fortune changes turn **Union98−→101+** and **CSA100+→96−**. Fisher control now permits naval entry into Wilmington under6.13/6.82 and fails Wilmington's associated-fort Confederate-control requirement in10.52, closing that Blockade Runner Port. No reinforcement SP is removed now, no whole-zone blockade failure penalty is assessed now, and Wilmington itself remains CSA-controlled.

Final infantry remains Monroe0/Fisher1; no additional SP moves. Strategy discard is12,15; real card17 remains in hand. Clear the achieved objective at the second normal play. No attrition, reinforcement, whole Political Control Phase or turn ending is modeled.

## Confirmed paper wording issue

The pre-change FORCE§F.3 final sentence broadly grouped a “legal overrun/ungarrisoned-fort result” under5.72 with no fictional battle. That is correct for land entry into an ungarrisoned fort but can be misread to omit the **real amphibious CRT and its1SP loss**. This fixture makes the practical difference concrete: skipping the assault battle incorrectly leaves2UnionSP at Fisher. Smallest correction is to scope the no-CRT statement to **land** overrun/ungarrisoned-fort entry and explicitly preserve real amphibious6.81/7.31 CRT/casualties. Root owns production and is handling that clarification. No engine change is required by this trace.

## Source inspection and limits

Read the official2024 text at5.43,6.11–6.13,6.41–6.42,6.61–6.62,6.81–6.87,7.31–7.34,7.7–7.81,8.1–8.3,10.52,11.1/11.3 and12.3/12.4/12.11. Original rules SHA4cd9f731… matches the declared baseline. Visually inspected actual cards12/15/17 together and the supplied2014 map coastal strip, crop(4650,1150,6500,3400), verifying Fort Monroe/Fisher/Pulaski sea-facing coastal spaces and associated Wilmington/Savannah ports. Original map member SHAbe718632… is in the receipt. Images stay temporary, not in the development ZIP.

This adds no complete game, balance estimate, browser or physical-table trial. It does not settle land-fort mutual elimination, coastal-forage wording, or full2024 physical-art parity. Every route, supply and absence-of-threat fact remains subject to the actual board; the chooser cannot derive them from its own map engine.
