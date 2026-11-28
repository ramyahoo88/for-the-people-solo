# Independent eastern map transcription review

**Verdict: the two confirmed omissions are corrected, and the reviewed2014 map transcription passes within this audit's scope.** All84 eastern nodes and their144 original incident edge records were compared with the supplied map image. Two additional roads were found, independently confirmed by the original author, and added. The final146-record graph passes18 version-pinned checks. This is not a complete legal-movement engine or a complete-game result.

## Exact reviewed versions and source

Baseline eastern data SHA-256:
`144d99f9593bed56bba5ca63e3cdb346339e6da001a4914c86c8fdcbb8045acc`.

Corrected final data SHA-256:
`f6f453044ee4eb4d4d7b0ce06445ced2ed85b2d13d6c01ac9e0b6cd8d9cdd4a0`.

The source is the actual supplied2014 map member `images/FTP map-2014C BR.png`,6800×5296, SHA-256 `be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`. I independently opened the source image and compared it with the graph, rather than trusting the author's schema or adjacent coordinates. The B&O and dated-rail rules were also read in the official2024 source text at10.24/5.93, together with6.25/6.63 for the Potomac entry distinction. Physical2024 map-art equivalence remains unverified.

Temporary source crops remain under `tmp/simulation_map_east_review/`, not in the package. Broad review regions were original-map boxes4080,0,6800,1150 for the North;4390,250,5760,1440 for WV/northernVA;4650,550,6550,2050 for VA;3630,1210,5370,2140 for southwestVA;4400,1570,6200,2620 for NC;4100,2070,5460,3140 for SC. Tight source details independently checked Pittsburgh/Uniontown, Wilderness, Richmond/DrewysBluff and the Fisher/Sumter coastal associations. This review added no commercial imagery to a deliverable.

## Confirmed findings and impact

| ID | Baseline defect | Source witness | Effect on simulation | Smallest correction |
| --- | --- | --- | --- | --- |
| ER01 | Pittsburgh–Uniontown road absent | Thick gray connection from Pittsburgh's bottom edge into Uniontown's top edge; tight source box4960,200,5140,420 distinguishes it from the thin blue river | Incorrectly blocks this ordinary land approach between Pennsylvania and the Grafton route | Add one ordinary road record, available turn1, no endpoint blue bar |
| ER02 | Goldsboro–FayettevilleNC road absent | Thick gray diagonal from Goldsboro's lower-left edge to Fayetteville's upper-right; source area5320,1920,5740,2200 | Incorrectly lengthens or blocks a direct NC approach, affecting movement, LOC and candidate discovery | Add one ordinary road record, available turn1, no endpoint blue bar |

The original author independently confirmed both source lines and applied only these two edge additions plus review-status metadata. Postfix checks prove all84 node records and all144 existing edge records are byte-equivalent as JSON objects to the archived baseline. No original edge was deleted or silently reclassified. Final mode counts are82rail,58road,3coastal and3river,146 total.

## Full finite review scope

The node-by-node source comparison covered Virginia29, WestVirginia7, NorthCarolina17, SouthCarolina12, Pennsylvania9, Maryland3, Delaware3, NewJersey3 and DC1. Existing138 road/rail records, all three coastal associations and all three depicted river-port relations were reviewed. No confirmed false edge, incorrect existing mode or wrong endpoint bar was found among those144 records. The finite inspection is not a formal proof that every possible omission has been eliminated; a future observed source discrepancy must still be investigated.

Important controls were specifically examined:

- All five Wilderness roads exist: Culpepper, Manassas, Gordonsville, Fredericksburg and Hanover. The newly included Wilderness–Fredericksburg road matches the image.
- Richmond–DrewysBluff really is a road. It looked faint in a broad crop, but the tight enlarged source shows a separate gray diagonal from Richmond's lower-right edge. This hypothesis was rejected, and the edge was correctly retained.
- Grafton–HarpersFerry is the restricted B&O link. Its data preserves Union-only strategic movement/LOC and the actual Chattanooga Operational Concentration exception, with ordinary Strategy movement, interception and retreat disabled. Section10.24 confirms that this is not a general-purpose rail path.
- Danville–Greensboro retains its initial road and separate rail available at turn10, Spring1864, matching5.93. No premature rail movement is granted.
- The three positive blue-bar land-entry records match the actual printed endpoints: WashingtonDC on Manassas–Washington rail, Wheeling on Zanesville–Wheeling rail, and Parkersburg on JacksonOH–Parkersburg rail. The opposite endpoints are not given reciprocal bars. The river rules still determine legal crossing for the actual side/fort/naval-control state.
- FortMonroe–Norfolk, FortFisher–WilmingtonNC and FortSumter–CharlestonSC remain coastal associations, not invented ordinary land links. Williamsburg–FortMonroe's separately printed land road remains intact.
- The visible20 ports, three resource sites(Richmond12, FayettevilleNC3, CharlestonSC3), five original-Union-state capital markers and four north-exit rails agree with the data. Both Harrisburg and Philadelphia are retained as Pennsylvania capital spaces. Printed state tables VA14/29/SW15, WV4/7/SW5, NC10/17/SW7 and SC9/12/SW7 also match.
- The Potomac's P-coded Washington/Aquia relation and the Ohio O-coded Wheeling/Parkersburg/CharlestonWV relations are valid source water-route observations. They do not by themselves establish full naval-pressure propagation or ordinary land permission.

## Reproduction and limits

Run `python3 evidence/simulation/map_east_review_check.py`. Its18 checks cover the exact corrected graph hash, the archived baseline, unchanged original records, only the two corrected roads, key source controls, properties and retained full-fidelity limits. The script fails before writing a receipt if the data hash changes. It is self-contained with packaged data and the archived own-source baseline; it does not require or reopen the commercial image. Re-running it is therefore a replay of the version binding/postfix checks, not a new visual source audit.

`evidence/simulation/map_east_review_baseline.json` retains all84 reviewed names,144 original edge keys and the two findings. `map_east_review_receipt.json` binds the final source/data hash and18 passing checks. Independent2014 map transcription review is complete at that exact hash. Full2024 physical-art parity, directed naval pressure/ocean movement, actual special-rule traversal enforcement and complete-game competence remain outside this conclusion. Full games0; physical trials0; no win-rate estimate.
