# Pass07 Confederate Campaign: cancellation, distinct force and revised rendezvous

## Scope and frozen inputs

This is one complete two-slot Minor Campaign event selected by the Confederate bot from four legal useful proposals. It includes a legal human Union interrupt and the remaining Confederate Corps move. It is not a full game turn, campaign game, legal-action generator or strength trial. The local position is constructed and exploratory, not a reconstructed history from a printed setup.

Inputs are frozen in `evidence/pass07/campaign_plan.json` before the recorded execution. No actual dice are rolled: the only planned battle is cancelled before movement. The record has27passing checks and repeats byte for byte. Repetition demonstrates deterministic bookkeeping, not a fresh independent performance sample.

## Actual cards, counters and public board

Confederate holds actual85(MinorCampaign),12(CabinetIntrigue),15(Mosby'sRaiders), with public opposing count2. The actual human hand1/68 is retained privately only for response/action-economy reproduction; neither identity is passed to `policy.choose`.

An existing supplied Confederate Army at friendly Manassas has Lee, Longstreet and6infantry. Lee remains commander; his actual political8 exceeds Longstreet2. Richmond contains Ewell and4infantry, the Confederate capital and its existing fort. Ewell can take3infantry as a Corps while leaving the one-infantry capital guard; no inactive general is stranded. Virginia remains Confederate controlled.

Union Culpeper contains1infantry, no general/fort, and a Union PC. It has no LOC: adjacent Strasburg, Gordonsville, Wilderness and Manassas are Confederate controlled, and Culpeper is not a port. Confederate Manassas–Fredericksburg–Hanover–Richmond is friendly controlled, open and supplied from unspent RichmondResource12. All actual endpoints and Confederate movers have LOC. No other public force can legally intercept the intermediate route; Manassas already contains6CSAinfantry so an enemy cannot ordinarily intercept into that occupied destination.

The immutable module map member `images/FTP map-2014C BR.png`, SHA256`be7186329e0abb06d2fee0258449f893bbc3aa69d812756fa82253c7151b5a99`, was displayed in fresh VA crops. It shows Manassas–Culpeper rail, Richmond–Hanover, Hanover–Wilderness–Culpeper, Hanover–Fredericksburg–Manassas and Wilderness–Manassas land links. The final Corps route contains road links; no friendly-rail movement bonus is assumed. Actual Lee/Longstreet/Ewell counter faces and cardfaces1/85 were also displayed. All artwork stays temporary, outside the development packet.

## Actual bot selection

The face-up CSA-07 Dispatch reads Campaign first. The four supplied proposals are:

- Actual85EC: first Lee's Army attacks Culpeper and can convert it; then Ewell's distinct Corps joins that Army at the resulting rendezvous.
- Actual15OC: Lee's ordinary Army attack.
- Actual12OC: Ewell's ordinary Corps support move to Manassas, paid at his printed3OCcost.
- Actual12EC: its direct legal UnionSWloss.

These are finite meaningful choices rather than exhaustive board search. The actual policy selects85EC; that single real card permits the two Campaign moves under the human rules. No additional ordinary activation card is charged, and no extra Campaign capacity is granted. Confederate retains12/15;85is discarded normally.

For planning the first attack, Lee3+Longstreet2, mandatory6:1ratio4 and defenderOOS2 give finalCSAmodifier11 against defender0. Six-to-one is below the10:1overrun threshold, so the prospective battle is mediumCRT, not an automatic overrun. The scoped forecast supplies36/36surviving occupations of this unfortified non-resource space. This meets the Dispatch's actual18gate but is only a conditional planning calculation. No actual battle or casualty roll occurs once the interrupt cancels it.

Earlier exploratory discussion considered a supplied Union Culpeper without a fully specified alternative LOC. The final frozen position instead explicitly makes it OOS and includes the mandatory+2. The record must not be read as allowing a player to omit an OOS modifier. No Washington assault was adopted or treated as legal merely to manufacture a Campaign.

## Human interrupt and cancellation ledger

When Lee's first Army activation is declared, before displacement, the human Union legally spends its actual#1 as an interrupt. Its printed cancel-activation mode applies to a Confederate force. The alternate attrition use is not also applied. Card1is discarded, Union retains68, and no replacement is drawn.

The entire cancelled Army activation remains spent for this Campaign under4.31: Army marker, Lee, Longstreet and all6actual infantry identities. They stay physically in Manassas, but cancellation does not make them available for a second activation. The scoped ledger rejects an explicit attempt to repeat that same force. It does not convert a failed/cancelled first move into an unused third Campaign slot.

The human Union retains its normal Strategy round because it still holds68, but that round follows completion of the remaining Campaign move. The interrupt does not jump ahead of that move, skip a normal round or award a new card.

## Recomputed second move

The original second route was Richmond–Hanover–Wilderness–Culpeper, intended to join Lee after a successful first attack/conversion. After cancellation, Lee remains at Manassas and Culpeper still contains the actual Union infantry. That rendezvous no longer fulfills the support objective. A Corps attack on Culpeper is not called universally illegal; it is not the selected support effect.

The bot recomputes the same eligible distinct Corps: Ewell and3Richmondinfantry. It chooses Richmond–Hanover–Fredericksburg–Manassas, three actual land spaces within the Corps' ordinary eight-space allowance, leaving Richmond's1infantry/fort/capital. The equally short route through Wilderness ties on the stipulated other route screens, so CSA-07ascending printed names prefer Fredericksburg. No new Dispatch is revealed for this Campaign submove.

Ewell's Corps joins the stationary Army under5.35. Its3new infantry are moved once; the Army's original6infantry, Lee, Longstreet and Army marker do not move again. Joining changes the Army's strength accounting without reactivating its already-used components. The final Army has9infantry and3generals, within15SP and density limits. Lee remains commander, Longstreet remains the higher-P noncommanding general, and Ewell joins as subordinate. There is no free command relief, Army merger, Army elimination or SW penalty.

## Final ledger and interpretation

All10localCSAinfantry are conserved:9in ManassasArmy and1atRichmond. The Union1atCulpeper is unchanged. No actual battle, attrition, casualty, retreat, resource destruction, PC conversion or SW change occurred. The Army remains in its original space; the Corps is the sole physically displaced force. Both activation slots are consumed, while this is only one normal Confederate Strategy play and one normal Dispatch reveal. The two-play objective clock therefore consumes one play, not two.

Confederate retains12/15; human Union retains68 after spending1. The Campaign does not create a replacement draw or a third activation. Its remaining useful Corps move is not lost merely because the first move was cancelled. These are preserved normal human resources and timings.

The response is a legal human choice, not a claimed optimal Union policy. The source-grounded local route/LOC and absence of other interceptors are supplied predicates; the script does not infer them from a full map. The controller records private human cards for reproduction only, and the choice interface uses only public opposing count. The limited count-preserving check is not a proof about every future candidate provider.

## Reproduction and independent review

Run `python3 scripts/pass07_campaign_trace.py`. Evidence: `campaign_trace.json`, `campaign_trace_output.txt`, `campaign_reproducibility.json`. The separate Campaign reviewer checks actual card windows, cancelled-component reuse, route and joining command, normal-round timing and final resource accounts.

Sources: actual supplied cardfaces1/85 and counterfacesLee/Longstreet/Ewell; official2024rules4.25/4.31,5.14/5.22/5.26/5.29/5.31/5.34/5.35/5.73/5.81,7.43/7.53,8.1–8.3. No complete campaign, physical playtest, automated map legality or calibrated difficulty estimate is claimed.
