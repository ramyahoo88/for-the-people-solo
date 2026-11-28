# Eastern map transcription for the complete-game simulator

The eastern structural data now contains all **84 named module spaces** in DC, VA, WV, MD, PA, DE, NJ, NC and SC, plus **146 inspected connection records** with at least one eastern endpoint. This is a useful map-data foundation, **not a certified complete legal-action graph**. It supports no complete-game or win-rate claim yet.

## Sources and actual inspection

I inspected the supplied module's original `images/FTP map-2014C BR.png`, SHA256 `be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`, at its original6800×5296 dimensions. The original ZIP was read only. Commercial artwork and crops remain only under `tmp/simulation_map_east/` and are excluded from the development package.

Actual inspected crop bounds were north `(4750,0,6800,1100)`, western Virginia/WV `(4050,0,5370,1570)`, Virginia `(4750,690,6500,1830)`, Carolinas `(4090,1600,6270,3170)`, Chesapeake `(5750,250,6800,1030)`, Richmond `(5280,1070,6400,1750)`, SC/Georgia border `(4100,2500,5370,3350)` Washington crossings `(5650,550,6060,900)` and Wilderness short connections `(5400,800,6010,1200)`. The last two tight crops resolved the Branchville/Savannah/Charleston links and the distinct Frederick/Manassas/Washington roads and rail.

Black ties were transcribed as rail; brown lines as road. Navigable blue port-to-port paths and the printed Potomac P codes were kept separate from land links. I did not create a connection merely because spaces are adjacent geometrically. Resource values were read on the map and corroborated against the module properties. Official2024 rules5.93,6.2–6.26,6.63,6.82–6.84,8.1–8.2,10.24 and10.52 supply the explicit date/special/port-zone flags. The2014 artwork is a declared reference; physical2024 map parity remains unverified.

## Counts and properties

| State group | Nodes |
| --- | ---: |
| Virginia | 29 |
| West Virginia | 7 |
| North Carolina | 17 |
| South Carolina | 12 |
| Pennsylvania | 9 |
| Maryland | 3 |
| Delaware | 3 |
| New Jersey | 3 |
| DC | 1 |
| **Total** | **84** |

| Connection mode | Records |
| --- | ---: |
| Rail, including dated/special records | 82 |
| Road | 58 |
| Coastal-fort association | 3 |
| Riverine movement structure | 3 |
| **Total** | **146** |

The data identifies20 ports/coastal forts, three Confederate resource sites (Richmond12, Fayetteville3, Charleston3), five Union-state-capital targets and four printed rail exits off the north map edge. A resource value0 means no Confederate resource-value symbol; it does not cancel the separate Union capital, port or political consequences. The four eastern blockade-runner ports use the exact10.52 zone list: Norfolk/Morehead City/Wilmington are North Atlantic; **Charleston is South Atlantic**. A geographical impression from the map must not move Charleston into North Atlantic.

## Special cases preserved as data

- **Danville–Greensboro:** always-available road and separate rail record available from Spring1864/turn10. The road is not delayed with the rail.
- **B&O Grafton–Harpers Ferry:** `ordinary_strategy_movement:false`, Union-only restrictions, LOC/strategic permission, and the named Chattanooga concentration exception. It is not an ordinary Strategy-round rail edge.
- **Directional blue bars:** only the relevant endpoint is marked for Manassas–Washington(DC bar), Zanesville–Wheeling(Wheeling bar) and JacksonOH–Parkersburg(Parkersburg bar). `naval_control_crossing:true` alone cannot decide the actual6.24–6.26 legality.
- **Thin rivers:** a printed ordinary road/rail crossing a thin blue geographical line does not acquire a port's blue-bar rule. The Frederick–Manassas road is real; it is separate from the barred direct Manassas–Washington rail.
- **Fort Monroe:** Williamsburg has its real land-road edge to Monroe. Norfolk is the fort's associated mainland port, recorded as `coastal`, not an invented land connection.
- **Fisher/Wilmington and Sumter/Charleston:** coastal associations likewise do not create ordinary land movement.
- **Potomac:** Washington–Acquia is a riverine connection under6.63, distinct from land links. Ohio movement links are not asserted to be a complete Union naval-pressure graph.
- **Exact names:** module spellings such as `Acquia Creek`, `Drewys Bluff` and `Morgantown` are retained with alias notes. Later game-state code must canonicalize printed rule/example names explicitly rather than silently creating duplicate spaces.

A final tight crop found and corrected a short Wilderness–Fredericksburg brown-road connection obscured in the broad image. This correction happened before the parent freeze and is recorded in the receipt. It reinforces the need for independent adjacency review.

Independent review of all84nodes and all144 pre-review records identified two further missing roads, Pittsburgh–Uniontown and Goldsboro–Fayetteville. Both were independently re-read and added; baseline data/receipt are archived separately. No false existing edge/mode/blue bar was found by that review. The final146-record postfix hash is bound separately in `evidence/simulation/map_east_review_receipt.json` and its pinned check.

## Validation and unresolved work

Six structural checks pass: all node/edge names exist in the original space inventory; every edge has an eastern endpoint; mode/date route records are unique; all84 eastern module nodes are present; and all three coastal-fort associations are present. Parallel Danville–Greensboro road/rail records are intentional. The receipt retains exact counts, special records, source/data hashes and explicit blocking questions.

These are structural transcription checks, not six legal-move tests. The separate independent review covers all84 eastern nodes and the144 pre-fix records, with two confirmed roads added. Its final-hash postfix check binds the146 current records; it certifies the2014 transcription scope, not a full legal-action graph or2024 physical map parity. River-pressure origins/directions, conditional river-control permissions and all movement/LOC handlers are separate engine work. Their absence must block a full-fidelity run rather than be treated as an empty or permissive graph. No full game was played, no strength percentage estimated and no new bot decision rule adopted.

## Per-node adjacency for independent review

The following table is generated from the transcribed data to make omissions and mistaken modes easier to spot. It is not an independent source audit. `coastal` is association only; the B&O and dated-rail exceptions above still govern.

| Exact module space | Recorded neighbours and modes |
| --- | --- |
| Acquia Creek | Fredericksburg (rail); Manassas (road); Washington, DC (river) |
| Alston | Columbia, SC (rail); Greenville, SC (rail); Spartanburg (rail) |
| Amelia C.H. | Burkeville (rail); Richmond (rail) |
| Annapolis | Baltimore (road); Washington, DC (road) |
| Appomattox Court House | Burkeville (rail); Lynchburg (rail) |
| Atlantic City | Camden, NJ (rail) |
| Baltimore | Annapolis (road); Frederick (rail); Gettysburg (road); Washington, DC (rail); Wilmington, DE (rail); York (rail) |
| Branchville | Augusta (rail); Charleston, SC (rail); Columbia, SC (rail); Savannah (road) |
| Burkeville | Amelia C.H. (rail); Appomattox Court House (rail); Danville (rail); Petersburg (rail) |
| Camden, NJ | Atlantic City (rail); Philadelphia (rail); Trenton (rail) |
| Camden, SC | Chester (road); Columbia, SC (road); Florence (road); Old Hundred (road) |
| Chambersburg | Gettysburg (road); Harpers Ferry (road); Harrisburg (rail) |
| Charleston, SC | Branchville (rail); Fort Sumter (coastal); Kingston, SC (rail); Savannah (rail) |
| Charleston, WV | Lewisburg (road); Parkersburg (river); Parkersburg (road); Weston (road) |
| Charlotte | Chester (rail); Morgantown (rail); Salisbury (rail) |
| Charlottesville | Gordonsville (rail); Lynchburg (rail); Staunton (rail) |
| Chester | Camden, SC (road); Charlotte (rail); Columbia, SC (rail) |
| Clarksville, VA | Danville (road); Raleigh (rail); Weldon (rail) |
| Columbia, SC | Alston (rail); Branchville (rail); Camden, SC (road); Chester (rail) |
| Culpepper | Gordonsville (rail); Manassas (rail); Strasburg (road); Wilderness (road) |
| Danville | Burkeville (rail); Clarksville, VA (road); Greensboro (rail from1864); Greensboro (road) |
| Dover, DE | Milford, DE (road); Wilmington, DE (rail) |
| Drewys Bluff | Petersburg (road); Richmond (road); Suffolk (road); Williamsburg (road) |
| Fayetteville, NC | Goldsboro (road); Lumberton (road); Melvers (rail); Old Hundred (road); Raleigh (road); Strickland Depot (road) |
| Florence | Camden, SC (road); Kingston, SC (rail); Marion, SC (rail) |
| Fort Fisher | Wilmington, NC (coastal) |
| Fort Monroe | Norfolk (coastal); Williamsburg (road) |
| Fort Sumter | Charleston, SC (coastal) |
| Franklin, WV | Grafton (road); Lewisburg (road); Staunton (road); Strasburg (road) |
| Frederick | Baltimore (rail); Gettysburg (road); Harpers Ferry (rail); Manassas (road); Washington, DC (road) |
| Fredericksburg | Acquia Creek (rail); Hanover (rail); Manassas (road); Wilderness (road) |
| Gettysburg | Baltimore (road); Chambersburg (road); Frederick (road); Harrisburg (road); York (road) |
| Goldsboro | Fayetteville, NC (road); New Bern (rail); Raleigh (rail); Strickland Depot (rail); Weldon (rail) |
| Gordonsville | Charlottesville (rail); Culpepper (rail); Hanover (rail); Wilderness (road) |
| Grafton | Franklin, WV (road); Harpers Ferry (rail B&O-special); Parkersburg (rail); Uniontown (road); Weston (road); Wheeling (rail) |
| Greensboro | Danville (rail from1864); Danville (road); Hillsborough (rail); Salisbury (rail) |
| Greenville, SC | Alston (rail); Spartanburg (road) |
| Hanover | Fredericksburg (rail); Gordonsville (rail); Richmond (rail); Urbanna (road); Wilderness (road); Williamsburg (road) |
| Harpers Ferry | Chambersburg (road); Frederick (rail); Grafton (rail B&O-special); Winchester, VA (road) |
| Harrisburg | Chambersburg (rail); Gettysburg (road); Lewistown (rail); Philadelphia (rail); York (rail) |
| Hickford Jct | Petersburg (rail); Weldon (rail) |
| Hillsborough | Greensboro (rail); Raleigh (rail) |
| Johnstown | Lewistown (rail); Pittsburgh (rail) |
| Kingston, SC | Charleston, SC (rail); Florence (rail) |
| Lewisburg | Charleston, WV (road); Franklin, WV (road); Weston (road); Wytheville (road) |
| Lewistown | Harrisburg (rail); Johnstown (rail) |
| Lumberton | Fayetteville, NC (road); Old Hundred (rail); Wilmington, NC (rail) |
| Lynchburg | Appomattox Court House (rail); Charlottesville (rail); Wytheville (rail) |
| Manassas | Acquia Creek (road); Culpepper (rail); Frederick (road); Fredericksburg (road); Strasburg (rail); Washington, DC (rail); Wilderness (road) |
| Marion, SC | Florence (rail); Wilmington, NC (rail) |
| Melvers | Fayetteville, NC (rail); Salisbury (road) |
| Milford, DE | Dover, DE (road) |
| Morehead City | New Bern (rail) |
| Morgantown | Charlotte (rail) |
| New Bern | Goldsboro (rail); Morehead City (rail) |
| Norfolk | Fort Monroe (coastal); Suffolk (rail) |
| Old Hundred | Camden, SC (road); Fayetteville, NC (road); Lumberton (rail); Salisbury (road) |
| Parkersburg | Charleston, WV (river); Charleston, WV (road); Grafton (rail); Jackson, OH (rail); Wheeling (river) |
| Petersburg | Burkeville (rail); Drewys Bluff (road); Hickford Jct (rail); Richmond (rail); Suffolk (rail) |
| Philadelphia | Camden, NJ (rail); Harrisburg (rail); Trenton (rail); Wilmington, DE (rail); York (rail) |
| Pittsburgh | Coshocton (rail); Johnstown (rail); Uniontown (road); Wheeling (road) |
| Raleigh | Clarksville, VA (rail); Fayetteville, NC (road); Goldsboro (rail); Hillsborough (rail); Weldon (rail) |
| Richmond | Amelia C.H. (rail); Drewys Bluff (road); Hanover (rail); Petersburg (rail); Williamsburg (rail) |
| Salisbury | Charlotte (rail); Greensboro (rail); Melvers (road); Old Hundred (road) |
| Saltville | Rodgersville (rail); Wytheville (rail) |
| Spartanburg | Alston (rail); Greenville, SC (road) |
| Staunton | Charlottesville (rail); Franklin, WV (road); Strasburg (road) |
| Strasburg | Culpepper (road); Franklin, WV (road); Manassas (rail); Staunton (road); Winchester, VA (road) |
| Strickland Depot | Fayetteville, NC (road); Goldsboro (rail); Wilmington, NC (rail) |
| Suffolk | Drewys Bluff (road); Norfolk (rail); Petersburg (rail); Weldon (rail) |
| Trenton | Camden, NJ (rail); Philadelphia (rail) |
| Uniontown | Grafton (road); Pittsburgh (road) |
| Urbanna | Hanover (road); Williamsburg (road) |
| Washington, DC | Acquia Creek (river); Annapolis (road); Baltimore (rail); Frederick (road); Manassas (rail) |
| Weldon | Clarksville, VA (rail); Goldsboro (rail); Hickford Jct (rail); Raleigh (rail); Suffolk (rail) |
| Weston | Charleston, WV (road); Grafton (road); Lewisburg (road) |
| Wheeling | Grafton (rail); Parkersburg (river); Pittsburgh (road); Zanesville (rail) |
| Wilderness | Culpepper (road); Fredericksburg (road); Gordonsville (road); Hanover (road); Manassas (road) |
| Williamsburg | Drewys Bluff (road); Fort Monroe (road); Hanover (road); Richmond (rail); Urbanna (road) |
| Wilmington, DE | Baltimore (rail); Dover, DE (rail); Philadelphia (rail) |
| Wilmington, NC | Fort Fisher (coastal); Lumberton (rail); Marion, SC (rail); Strickland Depot (rail) |
| Winchester, VA | Harpers Ferry (road); Strasburg (road) |
| Wytheville | Lewisburg (road); Lynchburg (rail); Saltville (rail) |
| York | Baltimore (rail); Gettysburg (road); Harrisburg (rail); Philadelphia (rail) |
