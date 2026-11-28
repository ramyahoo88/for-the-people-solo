# Pass07 independent Confederate Campaign-counterpart review

## Source and scope

This review checks one constructed Confederate Campaign play with a legal human Union interrupt, followed by a different legal force movement. It does not establish a complete turn, legal-action generator, optimal human response or campaign strength. No main source, data, output or rules files are owned by this reviewer.

Independently reread official2024 rules4.25,4.31–4.32,5.22–5.24,5.33–5.36. Freshly displayed the actual supplied EmptyHaversacks1 and MinorCampaign85 faces. The former can cancel an activated Confederate force; the latter permits up to two distinct force moves, with no repeated SP/general/Army marker. The official4.31 cancellation clarification consumes the canceled activation's components even when their movement never starts.

Freshly inspected the immutable module map's easternVirginia crop. Richmond→Hanover is a railroad. Hanover→Fredericksburg and Fredericksburg→Manassas are roads. A Corps can use the mixed three-space land route, but it does not receive the friendly-rail bonus for that route. No map connection is inferred from geometric proximity.

A Corps ending its movement in an existing friendly Army is incorporated under5.35. That receipt does not activate/move the stationary Army again and does not automatically promote a higher-political-rating arriving general to replace its existing commander. Preserve15SPcapacity, actual Army/general density, capital/source support and future detachment restrictions. Any relief/reorganization needs its real later permission and costs.

## Trace review status

The worker's final plan/record is reviewed below once available. Public hand counts may inform the bot; human held identities are reproduction/controller information only, becoming public only when played. The Union interrupt spends its actual card without replacement or canceling the next normal Strategy round. The Confederate Campaign EC consumes one real card; the second activation spends no additional card and supplies no bonus SP.

## Final executed counterpart

Reviewed `campaign_plan.json`, `campaign_trace.json` and `scripts/pass07_campaign_trace.py` after the worker froze the executed branch. Five independent methods pass in `research/pass07_campaign_review_assertions.py` against the final27-check record and exact source hashes.

The actual Confederate policy receives only its own85/12/15hand and the public Union count2, not the reproduced human1/68identities. CSA07selects the actual MinorCampaign85EC among four supplied useful candidates. The planned first force is the existing LeeArmy6withLongstreet, and the second is Ewell with3ofRichmond's4infantry. The declared component IDs are disjoint. The Campaign pays no per-activation OC in addition to85; Ewell's printed3strategy cost matters to the ordinary alternative, not as another charge for this legal event activation.

The proposed Lee attack is rule-grounded, not a gratuitous force move: Culpeper has one Union infantry, no general/fort and no LOC. Six-to-one is below the10:1overrun threshold. Lee3plusLongstreet2, mandatory5:1-or-better ratio4 and defenderOOS2give final11, versus defender0 in a medium battle. The source CRT yields conditionalcapture36/36. No Army-versus-Army cavalry penalty applies. This is a planning forecast; the actual interrupt prevents that battle, so no battle/casualty dice, losses or PC effects are applied.

The human legally spends held1after the first activated force is declared and before displacement. All six Armyinfantry, Lee, Longstreet and the Army marker remain used for this Campaign despite staying inManassas. The explicit canceled-force retry is rejected. The second original rendezvous inCulpeper is not treated as accomplished: that space still contains Union1.

The remaining different force replans to the existing Army's actual Manassas location. Ewell3travels Richmond→Hanover→Fredericksburg→Manassas in3mixed road/railspaces, within Corps8range without a rail bonus. The equal-cost Wilderness alternative sorts afterFredericksburg under the actual ascendingDispatch. Richmond retains one infantry and its existing fort; no inactive general is stranded. The actual endpoint already contains enemySP from a Union interceptor's perspective, so ordinary interception intoManassas is prohibited; absence of other legal intermediate interceptors is an explicit public-position stipulation.

Corps incorporation produces nine actual infantry in the existing Army, with Lee stillcommander and Longstreet stillthe highest-P noncommander (P2overEwell1). It neither moves the original six Armyinfantry nor activates the canceled Army again. The Richmond guard is the originalfourthSP, not a newly created reserve. TotalConfederateinfantry remains10; UnionCulpeper1remains. The Campaign has consumed exactlytwoactivation slots and one normal bot Strategyplay/reveal. The human1is an actual spent interrupt, not a secondnormalround; human68remains for its normal Strategyround after the Campaign fullyends. No replacement draws, extraDispatches, PCchanges or SWchanges occur.

Both the local Corps route and the relevant actual1/85/Lee/Longstreet/Ewellfaces were independently inspected. The no-LOC Culpeper condition avoids relying on an unnecessary proposed northern supply chain. Outer CSA supply, absence of additional interceptors and full-history reachability remain stipulated rather than generated from a graph. The second concentration is accepted as a useful supplied plan continuation within the declared candidate set, not proved globally best. No new confirmed violation was found in this bounded counterpart. It is one full two-slot Campaign play, not a complete turn or campaign game, and the human interrupt is legal rather than claimed optimal.
