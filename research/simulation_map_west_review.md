# Independent Western map source review

**Pass within the stated geometric/data scope.** I independently inspected the original map against all84 incident land-edge records for the60 Western-owned spaces in `data/simulation/map_west.json`. No false/missing land connection, modal error or confirmed endpoint blue-bar error was found. This does not certify complete naval-pressure topology, faction movement permissions, current2024 physical-map equivalence or any complete game.

Reviewed graph SHA256: `8b5db80b4b10bdc07436bc6a899b5c1344d045d947c3ec8ae88c465a6bede392`.

Run `python3 evidence/simulation/map_west_review_check.py` for the21 version-pinned checks. The exact graph hash is checked before any receipt can be overwritten. The script checks retained source contracts; running it later is not a fresh visual source audit. Receipt: `evidence/simulation/map_west_review_receipt.json`.

## Actual source inspection

The original source is the supplied module member`images/FTP map-2014C BR.png`, SHA256`be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`. I rendered independent panels from that original for Missouri, Arkansas, Mississippi, Louisiana/Texas and Florida. Commercial panel files remain only under`tmp/simulation_west_review_*.png`. The coordinate catalog supplies names; it was not used to infer adjacency.

All84 records containing road or rail were followed on the source, including cross-region endpoints. Modal memberships number85 because the single Meridian–Demopolis record carries the initial road and dated rail. The remaining23 records are pure river/coastal records; their basic geography was inspected where visible, but they are outside a claim of complete blocker-preserving naval topology.

| Source panel / focus | Independently checked details |
|---|---|
| Missouri | Western road triangle, KansasCity–Springfield–Fayetteville chain, JeffersonCity/Rolla/Ironton network, eastern Illinois/Cairo entries and NewMadrid links |
| Arkansas | Clarksville–LittleRock road, Elizabeth/Madison/ArkansasPost network and Camden/Washington/Louisiana roads |
| Mississippi | Complete displayed road/rail network, separate GrandJct/Tuscumbia/Corinth links, rail/road distinctions around Oxford, Winona and CantonCity |
| Louisiana/Texas | Shreveport/Monroe/GrandEcore roads; absence of fictional Shreveport–GrandEcore or GrandEcore–Alexandria land links; lower Mississippi east-bank roads; Marshall–Nacodoches–Sabine road chain |
| Florida | Pollard–Pensacola rail, Tallahassee/Monticello/LiveOak/Baldwin rails, Fernandina/Jacksonville/CedarKey branches and the distinct two StAugustine roads |
| Dated rail | Official2024 section5.93 independently confirms Meridian–Demopolis road initially and rail from Spring1864/turn10 regardless of control |

Important crossing masks match the printed geometry: the Alton–StLouis rail crosses Alton's bar, not StLouis's; StLouis–Salem crosses StLouis's eastern bar; Cairo–Ironton crosses Cairo's western bar. LittleRock has a top bar for the Clarksville entry and right bar for Elizabeth; its Camden road has no bar. Memphis–Madison crosses Memphis's western bar. Monroe–Vicksburg crosses Vicksburg's western bar, whereas Jackson–Vicksburg's east-side land entry has no bar. No ordinary land connection was invented from a coastal-fort association.

## Attributes and scope

The displayed required node properties agree with the source: the resource values are LittleRock1, JacksonMS4 and Marshall1, with no invented Western Union-state capital. Navigable/coastal ports remain distinct from ordinary spaces. Official2024 section10.52 supports the listed blockade zones and StMarks's card117 requirement; CedarKey and StAugustine are ports without ordinary runner eligibility. Section12.8 independently confirms the Western members of its special Mississippi-bonus list, including FortsSt.Philip/Jackson. Port status and that special list are separate properties.

Meridian–Demopolis's record retains`mode_available_from_turn:{road:1,rail:10}`. This review confirms the date and physical upgrade; the engine must honor per-mode date metadata and actual rail permissions. Runtime rail/supply/movement behavior is a separate test.

The graph's explicit incomplete-legal-map status and unresolved naval-pressure/river-junction/global-sea/directional-rule limits are retained. Pure water/coastal endpoint masks remain null rather than pretending their crossings are ordinary roads. Consequently a successful source review here does not authorize a campaign run while those systems are missing. There are zero complete games or physical trials in this subtask, and no win-rate result.
