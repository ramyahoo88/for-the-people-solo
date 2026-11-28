# Pass05 same-objective naval risk fixture

## Purpose and limits

This is a constructed legal public position, not a campaign trace. It isolates a narrow voluntary tie preference among screened naval plans. It does not claim the previous rules commanded an illegal move or that this is the best operation among every land/event alternative.

The generic rules already warn that battle odds are conditional. The confirmed decision gap is that they do not explicitly prefer a safer complete voyage when ordinary plan fields tie. A strict shortest-river-hop interpretation could already prefer Nashville, but naval moves do not spend one movement point per river port:6.11/6.21–6.22 permit an unlimited navigable route and end on arrival. Therefore do not present Cairo as a universal deterministic baseline failure. Under the documented equal movement-point/name fallback, an ascending name tie may select Cairo; a descending tie already selects Nashville. The improvement removes that avoidable dependence only within an otherwise-equivalent comparison.

## Constructed public position

It is a normal Union Strategy round in Summer1863. Union holds actual card12, Cabinet Intrigue (3OC, CSA event), as its final card. The Confederate public remaining-hand count is0. No compulsory instruction is pending. Union has3 infantry and no generals/Army markers at each of Union-controlled Cairo,IL and Nashville,TN. Neither origin is a current capital or essential threatened departure gate. Confederate-controlled Clarksville,TN is unoccupied; the objective is to occupy it with one supplied infantry. A Confederate non-coastal fort and1 infantry, no general/cavalry/ironclad/torpedo, are in Dover,TN. Paducah has no Confederate fort or ironclad. No other enemy force can reach/intercept the routes or endpoint in one ordinary activation. There are no coastal forts on either river route.

All necessary Union-controlled rail/road spaces from Nashville through BowlingGreen and the friendly Kentucky chain to a Union supply source are open. The Nashville–Clarksville connection is friendly at Nashville and will provide the endpoint's actual LOC once occupied; no unheld future card is needed. These LOC/public-threat stipulations are external board facts, not conclusions from a complete map engine.

The objective is completely unopposed. Dover's general-free Division cannot enter the enemy-occupied endpoint under5.42, and cannot attempt ordinary interception. No other public force can reach/intercept the route or endpoint. Therefore the light package carries1 infantry from either3SP origin, leaving2 at its origin. This follows the existing package rule rather than imposing an arbitrary3SP force.

Independent review corrected an initial fixture mistake: the first draft claimed Dover's general-free infantry could attack the occupied landing and thereby forced a3SP field package. That premise was invalid under5.42. The final fixture uses the lawful1SP light package; the gun-risk comparison is unchanged.

### Two same-card candidates

1. **Cairo plan:** pay card12 as3OC; move1SP by river from Cairo along the Ohio/Cumberland to Dover, pass Dover's non-coastal fort once, continue on the Cumberland to Clarksville. The move requires one unmodified Running the Guns procedure: succeed4–6, fail1–3. On failure the moving1SP returns to Cairo, with no gun-failure attrition. On success the moving1SP arrives in unoccupied Clarksville. No battle is rolled.
2. **Nashville plan:** pay the same actual card12 as3OC; move1SP directly down the Cumberland from Nashville to Clarksville. This route reaches Clarksville before Dover and passes no enemy fort. The moving1SP arrives; no gun roll or battle is required.

Both consume one normal Strategy card, move1 actual infantry, relocate no general, expose the same endpoint force, and accomplish exactly the same occupation effect if they arrive. Clarksville does not instantly change PC merely because naval infantry arrives; resolve later political occupation under the official rules. No special naval Army move, Campaign, free SP, bonus movement or extra card is involved.

Conditional on the declared public route and absence of any response opportunity (opponent0cards), Cairo succeeds in3/6 branches and Nashville in6/6. The ordinary battle gate is irrelevant to this unopposed landing and is not changed. A new narrow tiebreak prefers Nashville; gun success need not become a universal naval-operation threshold.

## Sources inspected

- Actual supplied2014 module map: Cairo isM/O, DoverT/C, ClarksvilleC, NashvilleC. Visually traced the Ohio/Cumberland river route and Nashville–Clarksville link in a crop of the immutable module map. Source image SHA is retained in the JSON fixture; crop remains temporary, not shipped.
- Actual card12 metadata/face authority:3OC; using the CSA event as Union OC does not trigger the enemy event.
- Official2024 rules6.11–6.12:3OC ordinary Union naval move, up to3SP plus optionalone general, origin friendly port, arrival ends movement.
- 6.21–6.23/6.26B: actual navigable river route, noncoastal fort gun-running, Dover's two-river significance. No inference from geometric proximity.
- 6.31: unmodified4–6 success; failed gunrunning returns to origin without a battle.
- 11.1: occupation PC is resolved at its actual time, not automatically at naval arrival.

`src/naval_choice.py` implements only the narrow comparison among externally certified plans tied on every preceding ordinary material field, including generals relocated and actual movement/conversion costs. Matching a target name alone is insufficient. `tests/test_naval_choice.py` tests that differing target, payment card, plays, carried/exposedSP, battle outcome or certificate are excluded, and forced/emergency decisions stay outside it. It does not validate these route/LOC stipulations or make the helper a board AI.
