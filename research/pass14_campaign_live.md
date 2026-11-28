# Pass14 selected adaptive Campaign facade

The new `src/simulation/campaign_live.py` executes an actually selected Campaign through the existing component ledger and real military, Division and ordinary naval adapters. The accepted authored run passes **38 methods: 29 new live-facade methods plus nine unchanged original Campaign methods**, with zero failures/errors and all bound sources stable. These are controlled component positions, not 38 games, a complete Campaign policy or a claimed completion of the live operator's actual card 84.

## Callable contract

```python
play_campaign_land(driver, graph, side, card_number, select_activation,
                   loc=None, *, crossing=None, response=None,
                   battle=None, context=None) -> EffectReceipt
```

The historical callable name remains for root integration; it now supports the selected ordinary land/naval mixture. The selector receives `(fresh_own_policy_view, ledger_dict)` after each actual activation. `controller.policy_view` supplies only the current public board, own hand and actual face-up Dispatch/counts. No new Dispatch is revealed, and no future order, dice or opposing Strategy identities become policy inputs. The real outer EC is reserved once; submoves neither pay another card nor advance the normal round/objective clock. Every activation has a separate actual response-move identity.

Land payloads use the normal `kind/commander/infantry/steps` fields plus actual optional companions/cavalry/Army/elite choices. A Division uses `kind='DIVISION', origin, infantry, steps`. Ordinary naval payloads use `kind='NAVAL', origin, destination, infantry` and optional actual general/cavalry/path. The facade prepares each source-bound plan only after the previous outcome, then reserves its real components. A future second/third plan is not precommitted from unrolled outcomes.

Naval execution receives the actual `CampaignLedger` and pending `CampaignActivation` objects, rather than a bare authorization flag. The ledger enforces its one ordinary naval slot. The Division and naval peer adapters remain responsible for their real source/route/response/battle legality. Root services/CLI own interactive public-hash-bound decision recording and actual operator execution.

## Optional stopping is an actual card permission

Parent source review identified card84's explicit maximum; this author then visually read supplied actual faces 83/84/85/86/87/88/99/121. Every face states “Conduct up to” its two or three ordinary moves. Member hashes and source scope are recorded in `evidence/pass14/campaign_face_read.json`; original artwork stays in excluded temporary storage. This does not claim a new audit of all 2024 physical card printings.

`campaign.py` now defines `CampaignStop(reason)`. Both base orchestration and the live facade accept this explicit choice; the facade also maps exactly `{'stop': True, 'reason': '...'}`. It consumes no further slot/components and completes the one normally paid EC. Stop before the first activation is also an explicit maximum-of-moves choice. A missing selector, a selector returning`None`, a malformed stop or an unhandled selected action continues to block atomically. The facade does not certify whether a discretionary stop is the full printed bot's best policy choice.

## Infantry and component accounting

Audit tokens label existing physical infantry only. Initial components are marked used before a cancellation can occur. Newly reached infantry, regular generals, cavalry and their linked generals are claimed only at their actual pickup. A cancelled early activation never consumes a planned later pickup.

After the actual effect, the tracker subtracts every fixed nonactive token position from current board infantry counts. This protects both unused pieces and components used by earlier slots. Surviving active counts must be explained by the actual carried endpoint force and indexed executed drops. Active infantry labels are fungible and assigned deterministically among those actual survivors; remaining labels become actual losses. No audit identity creates an SP. Dropped components stay used, picked-up brigades consume their linked generals, and merging cannot make used infantry fresh.

Missing/unexplained consequences, reused pieces, second naval movement, unsupported special Army naval/general-only branches or unhandled fields block. The outer TurnDriver clone rolls back card payments, response cards, SP movement/losses, RNG, logs and counters if a later required branch fails. This is per-activation adaptive selection; full autonomous candidate generation and within-move strategic replanning remain separate work.

## Actual checks

The 29 new methods cover two distinct real Corps moves, three distinct Major moves, a live Corps→Cairo/Parkersburg naval→Harpers Ferry/Frederick/Washington Division mixture, the one-naval limit, indexed Division drops, linked cavalry/general pickup, fresh/used infantry distinction and actual military support. A real Union Empty Haversacks response cancels Lee's first activation; the next selector sees the changed hand/public state and chooses Ewell's separate actual reinforcement, with the unreached pickup still unused.

Actual battle/CRT loss and complete land/naval annihilation update tokens without inventing a destination. Explicit LOC inputs isolate the land casualty arithmetic where stated; they are not complete supply/history proofs. Other cases use live RulesServices/NavalResolver and actual ResponsePolicy. After-battle hooks run once with the paid outer EC still resolving; dependency failure after a real interrupt or real battle losses restores the entire outer state. Hidden opposing-card permutation leaves selector inputs unchanged. All eight inspected faces have explicit-stop controls, and the original nine Campaign contracts pass unchanged.

Run:

```
python3 evidence/pass14/campaign_live_verify.py --label current
```

The label writes a scoped receipt and output. Preserve earlier labels rather than count reruns as additional samples. `campaign_live_current.json` binds the accepted source/test/dependency hashes; root's later all-project count remains separate.

## Preserved failures and corrections

The initial 16-method run had two fixture assumptions wrong: direct tuple/list Dispatch-RNG comparison after serialization, and an assumed evasion die for a force without a general. Corrected canonical comparison and the actual 6/6 battle dice yielded 20 passing methods. A further 1:1/6-6 fixture initially overlooked the real mutual-elimination rescue; that failed assertion is retained, then the correct 1 vs 2 / 1-6 fixture reproduced a genuine facade error.

That actual elimination error rejected the shared battle's legitimate `formation=None, endpoint=None` receipt. It is fixed without fabricating a location. The first mixed 38-method run separately exposed that the Division adapter reports an executed transfer as `action='drop'`; the tracker now validates that actual row's original index and exact selected quantity. Before-source copies, first outputs and all seven run receipts remain saved. These are separated from the card-face maximum correction and from peer adapter work. The prior 38-method accepted receipt is also retained before a peer's metadata-only citation correction; the final 38-method rerun passes against Division SHA e20e8eb1b5c96985fddd11eec66703c498135cad8761be9e38630ab455bd8d87, preserving ordinary replay metadata and actual Campaign 4.31 authority.

No full scenario, campaign, strength sample, physical test or native-browser trial is established. All game resources and source-profile/optional-rule limits remain binding.
