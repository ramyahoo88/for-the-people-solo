# Western map transcription for the simulation foundation

This is a source transcription for the new complete-game validation effort. It does not make the existing policy harness a complete simulator, and it does not certify a complete legal map. No game or win-rate result is produced here.

## Scope and actual source inspection

I visually read the supplied map member `images/FTP map-2014C BR.png` from the immutable original `For_the_People_3.5.vmod.zip`, SHA-256 `be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`, dimensions6800×5296. Exact node identifiers and coordinates come from `data/module_spaces.json`; spelling is preserved, including Gaineville, Nacodoches, Holmsville and Fort Gadson. Module state `DC` is excluded from the western fallback because it belongs to the eastern worker.

Owned states are Missouri, Arkansas, Mississippi, Louisiana, Texas and Florida: **60 nodes** in total. The working map was inspected in five large regions and several tight details rather than inferring connections from proximity. Temporary commercial images remain under `tmp/simulation_map_west/` and are excluded from packaging.

| Detail | Original-map crop box | Purpose |
| --- | --- | --- |
| Missouri | 580,350,2500,2000 | All Missouri links and Illinois/Kentucky/Tennessee border entries |
| Arkansas | 600,1580,2100,2860 | Ordinary roads, Memphis rail and Arkansas River ports |
| Mississippi | 1550,2000,2800,3670 | Ordinary rail/road network and Mississippi/Yazoo ports |
| Louisiana/Texas | 580,2780,2450,4360 | Red/Mississippi routes, TX roads, coastal relation |
| Florida | 2600,3500,5000,4470 | Rail/road branches, actual ports and associated forts |
| Lower AR/upper LA | 650,2220,1650,3220 | Camden–Monroe/Shreveport and Washington branches |
| MS/AL | 2280,2550,3230,3850 | Meridian–Demopolis road/dated rail and Winchester–Mobile |
| St.Louis/Alton | 1800,530,2130,980, enlarged2× | Per-endpoint blue-bar orientation |
| Little Rock/Arkansas Post | 1290,2080,1770,2530, enlarged2× | Little Rock top/right bars, Arkansas Post road without bar |
| Corinth | 2180,1800,2800,2380, enlarged2× | Separate Lexington and Pittsburg Landing roads, GrandJct/Tuscumbia rails |
| Tuscumbia | 2620,2130,2830,2375, enlarged3× | No blue bar on the Corinth-facing rail endpoint |

The 2024 source text was checked at5.93 for the dated Meridian–Demopolis connection,6.62.4 for coastal fort associations,10.52 for actual blockade-runner port lists and St.Marks card117 condition, and12.8 for the actual Mississippi bonus list. The source is GMT's2024 Rules of Play at `https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf`, SHA-256 `4cd9f7314a5c629b2c67ea9b5db425c2a97e29acf13d331afe286145cd0f33b4`. Full physical2024 artwork parity remains unverified.

## Produced data

`data/simulation/map_west.json` contains **107 edge records**, with mode memberships47road,38rail,20river and3coastal. The membership sum is108 because Meridian–Demopolis is one record carrying both road and dated rail modes. Twenty-three edge records have one western and one other-region endpoint. Exact endpoints are validated against the244 module-space names, with no self-loop or duplicate endpoint/mode record.

All60 nodes have resolved values for the four required properties: resource value, port status, coastal-fort status and Union-state-capital status. Resource sites in these states are Little Rock1, JacksonMS4 and Marshall1. Port properties also preserve river letter codes, coastal fort associations, printed blockade zones and the separate12.8 bonus-list membership. Every western node has at least one recorded incident connection; this is an internal structure check, not proof that every incident edge has been found.

The JSON retains source facts and notes. It is not an executable movement permission. In particular:

- Thick printed roads and black tied rails are distinct modes. Meridian–Demopolis begins as a road and gains rail at the beginning of Spring1864, turn10, under5.93 regardless of control. Its `mode_available_from_turn` is `{road:1,rail:10}`; consumers must not use the global availability field to allow rail early or erase the road.
- `blue_bar_at_endpoints` records entry-side map bars for land connections. St.Louis→Alton has a bar at Alton, not St.Louis; St.Louis→Salem has a bar at St.Louis. Ironton→Cairo has the Cairo bar. NewMadrid→Humboldt, Madison→Memphis and Monroe→Vicksburg each have the river-port bar at the river-crossing endpoint. Little Rock's Clarksville entry is across its top bar, while its Elizabeth road exits across the right bar; the Camden road exits across no bar. These are direction-sensitive facts. Sections6.24–6.26 and the actual force/naval-control conditions must still be applied.
- Pure water/coastal records carry null endpoint blue-bar values because they are not ordinary land-entry crossings; null is never a false assertion. There are23 such records. The data deliberately refuses to treat a single undirected crossing Boolean as a complete rule.
- River records describe visually navigable port-to-port routes. Same-river arrows are retained where simple. Tributary/mainstem routes retain separate river-segment labels. They do **not** encode the separate full directed naval-pressure propagation and denial graph. Navigable movement and Union naval pressure are not interchangeable.
- FortPickens–Pensacola, FortGadson–ColumbusGA and FortsSt.Philip/Jackson–NewOrleans are coastal associations, not ordinary land links. The last also has its actual Mississippi water route represented separately. Global ocean connectivity is left to a required naval layer; no imaginary land edge or unconditional ocean clique is created.
- St.Marks is a port whose blockade-runner participation requires card117; being a port alone does not make it an initially eligible blockade-runner port. Pensacola is listed in10.52 but its initially Union-controlled FortPickens prevents ordinary Confederate runner eligibility. Other coastal ports without the printed runner symbol are not silently promoted to runner ports.
- FortsSt.Philip/Jackson is on the explicit12.8 bonus list even though its special printed anchor presentation differs. A consumer should use the actual12.8 list, not infer the rule from image color alone.

## Known limits and next independent check

The file sets `complete_legal_map:false` and explicitly records five blockers/limits: directed naval-pressure/tributary behavior, the absent global sea layer, directional crossing rules, 2014-to-physical2024 artwork parity, and the need for an independent edge-by-edge second transcription review. None is hidden by a successful structural assertion.

The structural receipt `evidence/simulation/map_west_receipt.json` records hashes and counts, and `map_west_check.py` can repeat the structure checks without commercial originals. It cannot repeat visual source inspection. No complete game, campaign, scenario, strategy experiment or win rate has been run by this subtask.
