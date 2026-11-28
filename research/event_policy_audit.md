# Original event policy matrix: research audit

## Deliverable and scope

`data/event_policy.json` contains original bot decisions for every Strategy card identity from 1 through 130, including both permitted faction branches, reaction windows, mandatory-card exceptions, 42 reusable target selectors, source image hashes and explicit source cautions. It does not reproduce the commercial event text or artwork. It is a decision specification; `effect_engine_ready` is deliberately false. It must not be advertised as a complete executable rules engine or as evidence that all 130 effects have run in simulated games.

The intended operator uses the real printed card and current rules to establish eligibility, then applies the bot's original decision guidance. A concealed-hand helper must implement those eligibility gates and verify real hand ownership before using this file to automate selection. The matrix alone cannot infer a legal board state from a card number.

## Sources checked

1. [GMT 2024 rules](https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf), especially sections 3.2-3.3, 4.1-4.6, 5.7-5.8, 6.7 and 11.3. This is the current provisional rules baseline, not the module's embedded older rulebook.
2. [GMT 130-card list](https://s3-us-west-2.amazonaws.com/gmtwebsiteassets/nnfp/2006FtPcards.pdf), labelled V3.0, January 2008. All 130 listed card entries were read for the policy draft. It is a cross-check, not proof that all current physical printings use identical wording.
3. User-supplied VASSAL 3.5 module: `data/module_cards.json` supplies identity, printed OPS, side and image hashes. The module's XML event text was read as a cross-check. It contains at least one consequential typo and must not be executed uncritically.
4. Module faces 14, 39, 40, 81, 82, 102, 114 and 130 were independently displayed and read visually in this event-policy pass. The module-inventory pass also reports visual checks of faces 1 and 111. This is selective inspection, not a claim that every source card face was read visually.
5. [Historical official rules Q&A](https://forthepeopleqa.wordpress.com/qa/) was read for relevant clarifications. Its page still calls the 2014 rules current, so its edition label is stale. Current 2024 rules take precedence. Fort-specific partial placement permission, garrisoned-fort treatment with Siege Guns, and source discrepancies are handled explicitly below.

Complete commercial source transcripts and images remain research inputs. Do not package `research/module_card_text_internal.json`, `research/event_cards_manifest.txt`, source PDFs, or temporary card-face images as original bot components.

## Confirmed source discrepancies and conservative choices

| Card | Reproduction | Observed source issue | Bot handling |
| --- | --- | --- | --- |
| 40 | Read the cardtext property for module CardSlot 40; compare `images/040.png` with the GMT list entry. | XML omits "no" from the placement cap. The face/list cap new SP placement at two per space. | Enforce the actual printed cap. Never import the raw XML sentence as an executable constraint. |
| 102 | Compare list entry with `images/102.png`. | The compressed list says a two-space automatic intercept; the face says one or two spaces. | Follow the actual physical card/current clarification. A summary list cannot establish a one-space ban. |
| 114 | Compare list entry with `images/114.png`. | The module face specifies Washington DC; the GMT list specifies the Union capital at any location. | Record an edition-specific printed-geography gate. Do not silently substitute a moved capital for DC. This is unresolved across printings. |
| 39 | Compare historical Q&A casualty example, GMT list and `images/039.png`. | The Q&A example lists Delaware, while the face/list list Maryland. | Use the actual card geography unless a current correction expressly changes it. The Q&A example is insufficient to establish a card erratum. |
| 9 and other fixed-quantity placement events | Seek a general partial-placement rule in current section 4.27. | No general permission was found to play an incomplete fixed-quantity SP event. Historical Q&A expressly permits fewer forts on the named fort events; that answer is fort-specific. | Conservatively require the stated placements unless the card says "up to", explicitly loses excess, or an authoritative clarification permits fewer. This is a safe bot policy pending clarification, not a claim that all partial SP events are officially prohibited. |

The conservative quantity choice may make the bot spend an event as OC more often. It changes the decision policy, not the human rules, and should be revisited if a current clarification is located.

## Rules-critical implementation requirements

- An event is available only from a card actually held by the acting faction. An ordinary enemy-side event is not triggered merely because its card is spent as OC. The bot gets no free reaction draw or separate effect deck.
- Union card 14 must be OC and cannot be voluntarily discarded. Its explicit Union-play removal condition is an exception to ordinary event-only removal. Its Grand Ecore consequence is resolved from the actual end position; no extra move is granted.
- EP, card 81, requires tracking whether the qualifying Union victory occurred while that exact card was held. A victory before the hand/draw cannot retroactively qualify. Mandatory first-opportunity play overrides the bot's preferences. Absent its trigger it is last-card OC; forced discard and reshuffle conditions remain.
- Foreign Intervention, card 82, can be delayed while held, but the legal final-slot event obligation cannot be ignored. If both Special cards are held, preserve EP's last-card precedence. Randomly discarding a Special card requires its condition check rather than silently suppressing the event.
- A real interrupt consumes its held card and leaves the interrupting side's normal next Strategy round intact. All remaining Campaign moves complete before that normal round. Do not equate a reaction with an extra activation or force the opponent to skip an otherwise normal next play.
- Campaigns track every moved SP, general and Army marker, including a force stopped by an interrupt. A second activation cannot move the same pieces under a different leader. Reevaluate after each resolved move. Ordinary naval movement is limited to one move in the Campaign; the legal special Army naval move consumes the whole event.
- Concentration events require legal friendly rail transfers, their printed source/range restrictions and the actual attempted attack requirement of section 4.5. The receiving location restriction applies even to Union Seven Days transfers. The no-transfer exception is explicit; it does not create an unrestricted defensive activation. Event activation must follow its event instructions rather than be incorrectly priced as ordinary OC activation.
- An automatic intercept still needs a legal force/path and the correct response window. No free pickup/drop on its two-space path. Track the one interception attempt per enemy move; an ordinary failed attempt cannot be forgotten just because another held card is available.
- Card 112 applies to a naval move initiated by 3 OC, not a Campaign/admiral/Strategy Board event. Card 7's limit must be applied before the forbidden second expenditure, not after the enemy has reached its destination.
- Card 130 requires an actual battle with a Confederate fort. It suppresses the printed DRM, not the physical fort or the battle. A garrisoned fort still prevents a 10:1 overrun after its DRM is suppressed. Resolve its replacement Strategy-card draw exactly once from the real deck; no independent extra activation follows.
- Infantry-loss events use the legally specified chooser and do not remove cavalry SPs in their place. Reinforcement events cannot place into enemy-SP/fort occupied spaces even when the card text omits that prohibition. Card-specific exceptions must not spread to other events.
- The optional helper must preserve hand/deck/discard/removed conservation, genuine random targets, printed reshuffles and changed hand sizes. It must not expose the bot's withheld cards or inspect the player's hand to rank a choice.

## Targeted fixtures to add to the actual implementation

These are test specifications, not reported executed game-engine results.

| Fixture | Exact setup or trigger | Expected result |
| --- | --- | --- |
| EP before/after draw | A Union medium victory occurs, then card 81 is drawn later in the same turn. | That earlier victory does not qualify the newly held card. A later qualifying victory does. |
| Two Specials | Hand contains only 81 and 82; no qualifying EP victory; CSA SW 110. | Card 82 is the required penultimate event, then 81 follows its legal last-card rule. |
| Special forced discard | Random enemy hand-loss effect selects 82 while CSA SW is 110. | Apply Foreign Intervention rather than discard it uneventfully. No hand peeking or voluntary target selection. |
| Red River no-discard | Union hand contains only 14; no safe Grand Ecore route exists. | A legal required OC is played and its consequence resolved. No voluntary discard or free move. |
| Fort cap versus XML | Card 40 is available; one legal destination could receive all five SPs absent its per-space cap. | At most two new SPs are placed in that destination. |
| Campaign identity | First move carries SPs A/B/C with one general; second nominated general would pick up A/B. | Reject moving those SPs twice. The newly named general does not reset their identity. |
| Cancelled Campaign force | First Campaign move is cancelled by an eligible real interrupt. | Its force remains spent; distinct later moves may continue, then opponent's normal Strategy round occurs. |
| Naval interrupt distinction | Compare a 3 OC naval move, Strategy Board naval event and Campaign naval event with 112 held. | Only the 3 OC move is an eligible target for 112. |
| One-space Manassas | One legal defender is adjacent; 102 is held. | The actual provided card permits its one-space automatic intercept; the shortened list must not ban it. |
| Siege Guns versus fort | Union 10 SP attacks one Confederate SP in a fort; 130 is played. | Normal battle remains; fort DRM suppressed; replacement draw exactly once. |
| Forced geography | Union's mandatory card 39 losses are available in Maryland but not the other printed preferred locations. | Use actual face PA/MD/NJ/DC preference; do not substitute Delaware from the historical example. |
| Raid exceptions | Same cavalry and board, compare 16, 105 and 111. | Apply Northeast Alabama/protected-space exceptions only to the exact card that permits them. |
| Own loss chooser | Confederate plays 39 or 65; Union bot has several eligible infantry SPs. | Union policy chooses its casualties, paying the full legal amount, rather than Confederate selecting them. |
| Partial fort event | A named fort event has one useful legal placement and one fort counter available. | Place the permitted available fort; do not invent an obligation to place the maximum. |

## Executed structural checks

The following assertions were executed against the saved JSON:

- Exactly 130 unique IDs, contiguous 1-130.
- OPS values restricted to 1, 2 or 3; event sides restricted to USA, CSA or BOTH.
- Every row has original guidance, source image reference and a defined target selector.
- Side counts match the extracted module manifest: 47 USA, 52 CSA and 31 BOTH.
- Mandatory-card metadata exists for 14, 81 and 82.
- All referenced selectors are defined after correcting three initial missing selector definitions.

No games, campaign win rates, UI tests, hidden-hand privacy tests or exhaustive event-execution results are claimed by these checks. Strategy thresholds and the shared battle-safety procedure must be integrated with the main bot specification and tested independently.

## Highest-value next work

1. Integrate this matrix with the main deck's deterministic objectives and hand-order procedure, especially explicit tie-breaking between a useful event and an urgent OC.
2. Implement actual event/board legality predicates in a companion only where complete enough to preserve normal play; otherwise prompt for the real-card check explicitly.
3. Resolve card 114's edition-specific destination wording and fixed-quantity partial-placement interpretation without changing the published human rules by assumption.
4. Run the listed adversarial fixtures through the actual implementation, retain failures and add independently hand-checked traces.
5. Test whether reaction reserves cause excessive passivity or last-card waste. Compare declared alternatives with matched public positions and hands; do not infer full-game strength from those fixtures.
