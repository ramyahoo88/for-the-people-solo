# Central map transcription for the simulation foundation

This is a source-grounded graph/data milestone, not a complete-game simulation or a certified legal-movement engine. It preserves the original2014 module map as evidence. The declared2024 core rules supply dated-rail and Northeast Alabama restrictions; full2024 physical-map equivalence remains unverified.

`data/simulation/map_center.json` contains **100 owned spaces and179 edge records**. Every endpoint uses the exact name in `data/module_spaces.json`; spelling is retained, including Steven, Screvern and Lantin. No original image or module was changed. Commercial map crops remain only in `tmp/`.

| Owned state | Spaces |
|---|---:|
| Alabama | 15 |
| Georgia | 26 |
| Tennessee | 23 |
| Kentucky | 9 |
| Illinois | 11 |
| Indiana | 8 |
| Ohio | 8 |
| Michigan | 0 |

| Edge-record mode | Count |
|---|---:|
| Rail | 124 |
| Road | 31 |
| Restricted Northeast Alabama path | 2 |
| Navigable-water reachability | 19 |
| Coastal-fort/guarded-port association | 3 |

Counts describe records, not unique ordinary movement permissions. Cross-region duplicate edges and parallel Cairo–Paducah routes are intentional. The two dated Meridian–Demopolis records have different availability and are the same physical connection before/after its upgrade.

## Sources actually inspected

Original module `For_the_People_3.5.vmod.zip`, SHA256`a0ce1251e7858f48f68e2274ddb1a508a2557f77540681946d64e21fc3455224`, member `images/FTP map-2014C BR.png`, SHA256`be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`.

I visually traced the original map in regional crops for Illinois, Indiana, Ohio/eastern Ohio, western/eastern Kentucky, western/eastern Tennessee, northeastern Tennessee, northern/southern Alabama, northern/southern Georgia and Georgia/Carolina/Florida borders. Further tight crops checked Cairo–Paducah, Cairo–Ironton, Clarksville–Nashville, Pittsburg Landing–Waynesboro, Memphis–Madison and Albany–Thomasville. Endpoint names and coordinates were checked against the module catalog. Connections were not inferred from geometric proximity.

Official2024 sections5.93 and5.10 were read directly. Section5.93 names Meridian–Demopolis and Greensboro–Danville as the two road-to-rail constructions; it does not add a separate Tennessee/Georgia upgrade. Only the first is incident to this region. Rail becomes available in Spring1864/turn10 regardless of control. The road record ends with turn9 and the rail record begins turn10.

## Material representations

- **Clarksville–Nashville is a confirmed land rail edge.** Black track/ties appear above the blue Cumberland connection. A previous missing-land-edge hypothesis must not be revived.
- **Cairo–Paducah has two printed gray road arcs.** The upper arc leaves Cairo east and crosses Paducah's northern blue bar; the lower arc crosses Cairo's southern blue bar and reaches Paducah from the west. Distinct`route_variant` records preserve these endpoint masks. The actual6.24–6.26 directional exceptions remain mandatory.
- Endpoint blue bars are stored as`blue_bar_at_endpoints`. They record printed geometry, not faction movement permission. For example, Salem/Vandalia's rails to Terre Haute and Vincennes enter their west-side blue bars. Memphis–Madison crosses Memphis's western bar; Pittsburg Landing–Waynesboro crosses Pittsburg Landing's eastern bar.
- The dotted Jacksonville,AL–Decatur and Jacksonville,AL–Kingston,GA links use`special_path`, with explicit Confederate-side/general/3OC-or-Campaign conditions and LOC/interception/retreat prohibitions. They are not ordinary roads or rails.
- Fort Morgan–Mobile, Fort Pulaski–Savannah and Fort Gadson–Columbus,GA use`coastal`. These are guarded-port associations, not land edges. Their actual naval permissions come from6.13/6.53/6.82.
- River records describe visually traced port reachability. Their endpoint masks remain null. They do not establish directional naval-control pressure, permission to pass forts or a complete junction topology. No speculative direct Memphis–Arkansas Post or Cairo–Evansville bypass is added.

## Space properties

Every owned space has visually checked resource/port/coastal-fort/Union-state-capital properties. Additional properties retain river-port letters, north-edge rail exits and Unionist half-blue spaces.

The seven printed Resource Spaces in this region are Memphis5, Nashville5, Selma2, Atlanta5, Macon2, Columbus,GA3 and Augusta4. Mobile and Savannah are ports without printed resource values. Brunswick is not made a port merely because it lies on the coast. The four half-blue Tennessee Unionist spaces are Clinton, Knoxville, Cleveland and Rodgersville; those blue halves are not port/crossing bars. The observed northern rail exits are Peoria, Bloomington,IL, La Fayette and Sidney.

## Validation and limits

Run `python3 evidence/simulation/map_center_validate.py` to reproduce the author checks. `evidence/simulation/map_center_validation.json` records the exact graph hash, counts and15 passing author structural/provenance checks. These validate exact catalog coverage, real endpoints, unique record IDs, mask keys, the critical double-road/datum/path/association cases, and absence of isolated owned nodes. They are not an independent map audit.

The graph explicitly remains`graph_complete:false`. Separate naval-pressure junctions, directional exceptions and cross-region merge audit are unresolved. Wabash/Ohio and Cumberland/Ohio branching cannot be certified by these reachability records alone. No full-scenario admission or game win rate follows from this transcription. A separate reviewer may inspect and bind a narrower independent result to this exact version.


## Independent source correction

A separate reviewer read incident land connections for all100 owned spaces and identified one false transcription: center-090 Columbus,GA–Georgetown rail. The source has no land link between those boxes; the real curved rail joins Georgetown–Smithville. The author confirmed the tight crop and removed only that record. The initial180-record graph,14-check receipt and validator are retained separately as `evidence/simulation/map_center_before_review.json`, `map_center_validation_before_review.json` and `map_center_validate_before_review.txt`. Structural checks had passed the false edge, illustrating why endpoint/schema checks alone do not certify geometry. The current179-record graph adds an explicit absent-edge regression and passes15 author checks. The independent postfix receipt is separate and does not certify river-pressure completeness.
