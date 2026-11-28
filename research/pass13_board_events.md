# Pass 13 board-event execution

The new `src/simulation/board_events.py` prepares and commits explicit normal EC
choices through the actual TurnDriver. The registry contains **55 identities**,
with branch restrictions. Existing scalar events remain in `events.py` and
`event_adapter.py`; this is not a claim of 55 additional fully executable cards
or full all-event/game coverage.

## Accepted interfaces

`prepare_board_event(state, side, number, choices, BoardEventContext(...))`
returns a state/card/choice-bound BoardEventPlan. `play_prepared_board_event`
revalidates and uses the actual payment, removal and normal alternation.
`play_board_event` combines them. Choices use ordered actual space names,
repeated once per infantry SP where allocations are allowed.

BoardEventContext contains a sourced MapGraph, live witnessed LOC and runner-port
queries, an optional actual casualty consequence adapter, and a loss selector.
The loss selector receives only the actual printed chooser's public view; it
receives no other hand, dice state or future orders. Normal casualty selections
are bound once. Random removal samples a uniform index of the real opponent
hand only after payment reservation, then correctly handles qualifying forced
Specials without consuming a second normal play. Failure preserves card zones,
board, logs and RNG.

The new branches cover:

- Infantry placement: 9/10/17/21/22/23/26 Confederate/28 Union/30/33/37/38/40/
  41/43/47/79/80/106/114/117/118, with actual quantities, LOC, existing-force,
  distinct-space/state, no-enemy and geography conditions. Explicit port excess
  and Mexican Supply Line unavailability clauses are implemented; other missing
  full fixed quantities remain blocked or invalid rather than manufactured.
- Infantry losses: 5/20/31/39/65, actual printed chooser and infantry-only rule
  4.24. The default refuses unsupported Army/general repair; the real new battle
  consequence helper can resolve those effects when supplied.
- PC: 2's Ohio alternative, 11, 13, 29, 42, 44, 46 and Confederate 123. Generic
  EC 11.3D exclusions remain binding. The actual #44 face forbids forts as well
  as SPs, a clause absent from the old abbreviated manifest.
- Forts: 24/109 up to two with LOC; 113's selected up-to-two/up-to-three-fort
  branch with printed range/space conditions and real counter supply.
- Elite: 34/35/36 assign an actual one of the two faction markers to an Army.
- Naval defenses: 51, 53/54/55, 56 and Monitor 60, with actual marker pools and
  per-space restrictions. Core 6.7 permits placement in controlled coastal forts.
- Ship Island 61: real blockade increment and source 6.85's infantry/ironclad
  conditions before St Philip/Jackson capture. Capture SW is paid once.
- Specials: 81's actual qualification, SW and Confederate-chosen infantry;
  82's blockade/reinforcement-rate flag and Union SW. Immediate Campaign zero-SW
  endings stop at the applicable effect; the 1861 scenario keeps 13.2 timing.
- Random removal: 25/27/119/125, actual blind draw plus forced-Special effects
  and unqualified Special reshuffle. No voluntary Special/Red River discard.
- Persistent geography: 117 records St Marks runner activation; 126 places the
  three Valley destruction markers and permanent supply flag without generic
  resource SW. Root services must thread those flags into supply/arrivals.

## Newly established Pro-Union inventory

Fresh inspection of the original map legend, overview and regional crops found
**eight** blue-bottom Pro-Union spaces: Clinton, Cleveland TN, Knoxville,
Rodgersville, Morgantown (canonical inventory name; printed Morganton NC),
Greenville SC, Spartanburg and Alston. The earlier central properties recorded
only the four Tennessee identities; eastern/western nodes omitted this field.
Treating a missing field as false would permit illegal Confederate arrivals in
Alston and the other eastern Pro-Union spaces.

The explicit eight-name inventory is bound to original-map SHA256
`be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`.
The complete scan was corroborated by sampling the bottom fill at each original
Confederate ordinary node's catalog (x,y+35): exactly these eight blue fills.
The visual legend and eight positive symbols were read directly; the pixel test
reproduces the declared source inventory, not an independent rules engine.
Global 10.43's ban now applies to Confederate event reinforcements, except the
explicit Southern Religious Revival #80 exception. Arrivals worker was notified.

Temporary source crops (excluded from deliverable):

| Crop | SHA256 |
| --- | --- |
| Pro-Union east | c7eb710b8c73cd39b3e4b53672abe31463746a141881db5f8d1ac33a82148250 |
| West/south scan | d54f11f15f7c3a2d21e4ecfce469abd7724a17d5fa3e1275133c26622442a00e |
| Northeast scan | 24cfda885c38422ab4665be660c726578f9848b20e66df6e5a4cd70870d3cae6 |
| Map legend | d34de6409d27cfa3c4be41d61a2a1722889f79e109e6af2bbe456dd2e7c45682 |

## Actual validation

The first authored suite ran 47 methods: 46 passed and one stopped because
Richmond/Little Rock lacked the unionist property. That safe stop prompted the
fresh eight-symbol source review. A subsequent 48-method run passed, followed
by **49 methods passed, zero failures, zero skips** after integrating the actual
zero-SP Army consequence helper. No games were run by these tests.

The new tests include fixed source quantities and negative controls, live LOC
proofs, card/fort/marker conservation, exact SW, forbidden enemy placement,
real chooser ownership and privacy, preparation without RNG advance, forced
Special effects, stale-plan rejection and rollback after a missing forced-EP
choice. A real Union Army reduced to zero by #65 is eliminated with its fort
still present, actual -10 SW and McDowell's next-turn return.

Independent naval review then found a real #113 quantity defect: the retained
official Q&A's August 2004 clarification explicitly permits fewer forts for
Washington Defenses, Fortified Lines and Pre-War Treachery. The numbers are
maxima, including when physical counter availability prevents all placements.
The one-fort any-two branch was reproduced as rejected before fixing it. The
before source is frozen in `evidence/pass13/events_board_before_fort113.py`,
SHA256 `4875f176491f79203c4528507e7d10e792fb8b57747abf19c461287a88a54ccc`.
The strict selected-branch cardinality check was removed. The updated test
accepts one fort and still rejects three under the two-fort branch. All **49
methods passed again** after this correction. The clarification does not
establish a general fewer-SP ruling for other event cards.

Source faces were visually checked in four 12-card contact sheets (46 faces),
plus #39 separately. The publisher's 2008 manifest and actual metadata cover
other supported identities; the strict receipt verifies all 55 image hashes.
This does not certify every 2024 physical printing. #114 deliberately selects
the declared actual text profile: module Washington DC by default, with an
explicit current-capital profile only when the physical face says so.

Remaining military, command-change, forced Richmond/concentration, cavalry
raids and attrition event branches remain outside this adapter. Unknown live
route/LOC/port facts block. Material coastal-forage and other recorded rulings
are not silently settled here. The paper files were not changed. Full scenario
and campaign counts remain zero until the root runner completes and audits them.
