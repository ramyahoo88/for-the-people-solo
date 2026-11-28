# Pass 11 independent naval trace review

Reviewed the completed, corrected trace on 2026-11-25. **Pass within the declared two-play scope.** Nine independent review tests passed. Reproduction matches the author's completed JSON exactly, including its 28 named assertions. No full game, physical trial, or route/supply oracle is claimed.

Reviewed script SHA256: `2582226ef5cbcd48ca2257b3cf3eaad3598412df14156370aa8262b9b590b081`.
Reviewed trace SHA256: `8a608bd78a971832ef6461ae902c3723f50fc9e50fc0a8e9d93a6d715c2941c9`.
All source and report hashes are in `evidence/pass11/naval_review_receipt.json`.

## Independent source and legality assessment

Primary source: [GMT 2024 Rules of Play](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), matching local SHA256 `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`. Printed pp8/34 were rendered and visually read; relevant pp7/24/27–29/35/39–40 were also read in searchable text. The supplied original map and actual faces of cards12/15/17 were independently viewed. No commercial image is included in this review's deliverables.

- 5.43/6.11–6.13 permit this ordinary naval Division move: two infantry, optional general absent, real3OC, sea route ending at the enemy coastal fort.
- 6.81/7.31/7.81 and printed Small CRT show one actual Union casualty and one survivor throughout the specified dice ranges; no fictional land-entry shortcut applies.
- 6.82 and the pp7–8 Pulaski example separate surviving occupation from later PC/control and fort SW.
- 11.3A permits the supplied-infantry OC conversion; 11.3D's ordinary-event restriction is not used as permission.
- 12.11 gives base±1 and 12.4 adds direction changes2/3, yielding101+/96−.

The coastal map shows Fisher associated with Wilmington, Pulaski with Savannah, and both as sea-facing coastal-fort destinations. Fisher is NC/East and Pulaski GA/Center under the bot's published theatre labels. The voyages do not pass those forts to reach their mainland ports. A general is not invented; an empty Monroe retains its fort and PC. Absence of enemy forces, weapons, interventions and source guard requirements is explicitly stipulated for this constructed position, not established by a complete map generator.

## LOC assessment before conversion

I independently raised the same potential circularity: occupation does not make Fisher Union-controlled, and8.3's coastal OOS immunity alone is not an actual LOC. The completed author report now avoids both assumptions.

The strongest external witness is the official worked example: p7 leaves a Union infantry at still-CSA-PC Pulaski; p8, without an intervening Pulaski operation, includes it in the supplied-infantry conversions. The general reading is consistent with6.11 treating coastal forts as ports,8.2's naval-control port supply category, and6.61/6.62.4 distinguishing the coastal destination from its blocked associated mainland port. Therefore the later Fisher conversion is supported by the ordinary published coastal example. This finding does not convert OOS immunity into a general LOC rule for other units or positions.

## Actual choice, payments and ledger

The corrected trace consumes the actual Python seed6 sequence: setup response19, prior normal03/16/09, current normal02, then normal01 after landing. An independent shuffle calculation and `DispatchDeck` both reproduce that prefix. The seed selection is declared fixture construction for Dispatch IDs; neither a random deal nor a performance sample is claimed. Earlier Strategy-card plays and historical board reachability remain outside scope.

At the first choice there is no objective override. Actual USA-02 ranks NAVAL over the useful unrelated political option, Fisher's East theatre over Pulaski's Center, and equal3OC enemy payments12 before17. Reversing candidate enumeration preserves that result. An explicitly underpaid1OC naval candidate is rejected. The actual supplied card faces confirm3/1/3OC and CSA events; using12/15 as OC triggers none of those enemy events.

After landing, the Union has Monroe0/Fisher1 plus one casualty, hand15/17 and discard12. Fisher still has CSA PC; SW remains98−/100+ and Wilmington remains blocked/open to Confederate blockade running. The second real normal play spends15, clears the achieved objective, changes only Fisher's PC, and moves no SP. Fortune-adjusted SW becomes101+/96−. Wilmington itself retains CSA PC, while the changed fort control opens its naval approach and ends its associated-fort blockade-runner eligibility. No reinforcement or whole-zone failure penalty is applied immediately. Card17 remains, so this is not a whole turn.

## Corrections and verification

Two provenance issues were corrected before this verdict: the ungeneral force now uses `attacker_force='division'`, and the Dispatch stream now consumes setup/prior-normal reveals rather than labelling a fresh first draw normal round4. The landing ledger is also bound to actual combat survivors/casualties. Those changes are reflected in the hashes above; the review does not certify the earlier intermediate files.

The recorded original review ran all **nine tests**, including direct hashes of the original supplied module's card-face images. `evidence/pass11/naval_review_receipt.json` retains that source-audit record. Default `python3 research/pass11_naval_review_assertions.py` remains strict: it requires the original supplied module ZIP and commercial rules PDF and explicitly reruns/replaces that audit receipt. Its manual-source observations describe the recorded visual review; a programmatic rerun does not perform a fresh visual inspection.

For the packaged source, run `python3 research/pass11_naval_review_assertions.py --components-only`. This runs exactly **eight component tests**, excluding only the ZIP face test rather than reporting it as a skip. It writes the separate `evidence/pass11/naval_review_components.json`, preserves the original nine-test receipt, and omits the commercial PDF hash when that PDF is absent. If the PDF is locally present, this mode merely hashes it. This mode is not a fresh commercial-source audit and makes no new visual-inspection claim. The reviewer-owned reproduction JSON remains byte-identical.

Tests check seeded reveal history, candidate-order stability, rejection of insufficient naval payment, source-derived CRT ranges for one/two-SP forces, actual SP conservation, delayed control, separate second-play payment, unchanged mainland PC and both fortune directions. The original ninth test adds actual face hashes/payment values. These checks do not merely assert the author's reported check count. Both modes write only reviewer-owned evidence.

The physical correction prompted by this example is appropriate: reserve the no-CRT shortcut for actual land overrun/ungarrisoned-fort entry; retain the real amphibious CRT and casualty. Production files remain root-owned. This review changed no production code, policy, or output files.
