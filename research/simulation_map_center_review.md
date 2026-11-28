# Independent central-map incident-edge review

The central graph passes this independent2014-map transcription review **after one false rail edge is removed**. The final data has100 owned nodes and179 connection records. Twenty-four pinned structural postfix checks pass. This review adds no complete game, legal-action generator or naval-control pressure certification.

## Exact reviewed versions

Baseline data SHA256: `3ab487bd46ef167c3886993a0c9294827cbc466a97a053baaf1daf9190ba309d` (100nodes,180records). The reviewer preserved it in `evidence/simulation/map_center_review_baseline.json`.

Final accepted data SHA256: `2d2fb49b05b7042f839e2c1b149d4c51c821ae6d928264ac77e56d83b1815233` (100nodes,179records). The author removed only center-090; node data and all other edge records remain identical. The author separately archived its original graph and validator receipt.

`evidence/simulation/map_center_review_check.py` checks that final hash before writing its receipt. A changed graph fails rather than silently inheriting this visual review. It runs without commercial artwork; running it repeats structural postfix assertions, not the historical source-viewing work.

## Actual visual scope

I independently opened original-source crops from module member `images/FTP map-2014C BR.png`, SHA256 `be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`, and compared all100 owned nodes' ordinary land/special/coastal incident lists to the data. I did not rely on the author's completed crops alone or infer lines from coordinates. Temporary crops remain under `tmp/simulation_map_center_review/` and are not deliverable artwork.

| Owned state | Nodes visually covered |
| --- | ---: |
| Illinois | 11 |
| Indiana | 8 |
| Ohio | 8 |
| Kentucky | 9 |
| Tennessee | 23 |
| Alabama | 15 |
| Georgia | 26 |
| **Total** | **100** |

Source bounds: northwest `(1550,0,3700,1090)`, northeast `(3400,0,5000,1120)`, Kentucky/Tennessee `(2050,700,4400,2020)`, central Tennessee `(2320,1330,4280,2380)`, Alabama `(2000,2100,3700,3840)`, Georgia `(3250,2090,4870,3710)`, southern border `(2650,3500,4900,4150)`, west Tennessee `(1750,1400,2860,2300)`, and tight checks at Dover/Nashville `(2600,1510,3180,1910)`, Georgetown `(3480,3010,3930,3450)` and Montgomery/Union Springs `(3030,3000,3510,3320)`.

This covers the161 pre-fix non-river records (ordinary roads/rails, two special paths and three coastal associations), with one rejected rail. The19 river records remain outside a complete, blocker-preserving naval-route/pressure audit. A visually plausible navigable port-to-port reachability line alone does not prove that every intervening fort, river junction or pressure origin is modeled.

## Confirmed finding MC-01 — nonexistent ColumbusGA–Georgetown rail

**Observed:** Baseline center-090 records an ordinary rail edge from `Columbus, GA` to `Georgetown`.

**Expected:** The tight original crop `(3480,3010,3930,3450)` shows no printed ordinary road or rail between those boxes. Georgetown's real rail curves northeast to **Smithville**, which is already recorded. Columbus has its actual rail connections to Opelika, Macon and Union Springs; proximity along the Chattahoochee does not create a fourth connection to Georgetown.

**Impact:** The false edge could create an illegal ordinary/strategic shortcut and LOC path, including from a valuable resource/port into southern Georgia. That would contaminate simulated movement and supply even if SP accounting remained correct.

**Smallest fix and observed postfix:** Remove only center-090. The author applied that change and reran its validator. The independent postfix confirms all other180-baseline records except this one remain identical, the real Georgetown–Smithville rail remains, and no road/rail/special edge replaces the rejected shortcut.

No other confirmed missing/false ordinary land edge, mode, directional blue bar or special-path restriction was found within this finite visual review.

## Critical boundary checks

- Both Cairo–Paducah brown-road arcs remain distinct: one crosses Paducah's bar, the other Cairo's bar. They cannot collapse into one undirected crossing flag.
- McKenzie–Dover rail and Paducah–Dover road cross Dover's west bar. Dover–Clarksville crosses Clarksville's bar rather than Dover's; Clarksville–Nashville crosses Nashville's left bar.
- Bowling Green–Nashville enters Nashville through its **top** blue bar. The tight crop shows that top bar as well as the left one, so it must not be removed as a mistaken flag.
- Alton–StLouis rail crosses Alton's bottom bar; the StLouis top entry does not cross its right bar. Salem/Vandalia–TerreHaute/Vincennes cross the Indiana endpoints' west bars.
- PittsburgLanding–Waynesboro road crosses PittsburgLanding's right bar. PittsburgLanding–Corinth does not.
- Zanesville–Wheeling and JacksonOH–Parkersburg have the eastern port endpoint bars. Thin geographical rivers on other connections do not automatically create a bar.
- The two dotted northeast-Alabama paths remain `special_path`, with CSA/general/3OC-or-Campaign permission and no LOC/interception/retreat. They are not unrestricted roads or rails.
- Meridian–Demopolis is road before turn10 and rail from Spring1864 under5.93; the source's dated construction is retained independently of political control.
- Coastal associations Morgan–Mobile, Pulaski–Savannah and Gadson–ColumbusGA remain separate from ordinary land paths. No land movement is inferred across those associations.

## Acceptance and limits

Run `python3 evidence/simulation/map_center_review_check.py`. All24 checks pass at the final hash. The receipt records the false-edge correction, baseline/final hashes, actual scope, counts and limits. Source-map equivalence to the physical2024 printing remains unverified. The review does not implement directional crossing rules, naval pressure, LOC, event permission, movement budgets or strategic choices. Those remain engine acceptance gates; a structurally accepted edge list must not be reported as completed campaign testing.
