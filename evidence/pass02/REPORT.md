# Pass 02 - complete-turn accounting and response conformance

A reconstructed official-example replay covers Spring and Summer1861, including real hand expenditure, a Campaign initiative, distinct activations, a naval assault, a held interception event, command relief, political control, SW and attrition. It is a source-grounded accounting replay, not bot-generated strategy or a full game-engine test. The ledger/checker and their source/omission details are in the turn-trace report.

The paper response procedure now explicitly distinguishes ordinary voluntary movement packages from interception's whole-force requirement and legal exceptions. Its one-SP fort preference cannot leave no actual interceptor. Retreat before battle uses7.24's legal destinations; forced retreat after battle uses7.61's priorities and chooser. A successful interception closes prebattle retreat; a failed retreat-before-battle closes a later interception before that battle; opportunity and temporary automatic-retreat state reset at the actual enemy move boundary. These clarifications preserve human permissions and costs.

A narrow arithmetic module implements normal attrition followed by recomputed forage, ordinary Strategic Will direction changes, resource transactions and Army-loss-before-large-win ordering. Supply, exemptions, unit identity, legal order, scenario adjustments and victory remain external. Six independent numerical checks corroborate the16 new unit cases.

The suspected #11 disposition conflict was disproved by direct page inspection and retracted before saving this checkpoint. #42's remove-on-event instruction is explicit on its face. #71's face includes blockade+1 or amphibious+2, while abbreviated module XML omits the second option; the original correct policy already includes both. No invented removal variant remains adopted.

No complete campaigns, bot win-rate estimate, real-browser pass or human tabletop trial is claimed. Remaining priorities include actual bot-generated full-turn choices, counterplay/exploit searches and all-card event decision review.

Final verification:81unitcases,8originalindependentpolicychecks,4independentretentionchecks,6independentphasechecks,95officialexampleaccountingchecks and10targetedmanualledgercomparisons. SixPDFsindependentlyrebuildbyteidentically;151actualJSbookkeepingchecks remainvalid. The source example endsUSA31SP/CSA20SP,SW108+/95-,124cardseligibleafterpermanentremovals. None of these counts are games or a strength estimate.
