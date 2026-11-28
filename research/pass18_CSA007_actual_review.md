# Accepted CSA007: actual southern-route Corps combat

The accepted action at journal **record 29** passes **77 bounded contracts,
zero failures** in the final audit. Exactly one isolated replay of the same
frozen choice matches the entire actual receipt and after-state
`16ef39db02c4c7a529cc428c939b7e6eb85ae64d8d57f0f049d14b2fbb5f52a0`.
The historical pilot now has fourteen normal plays, one completed Spring turn
and **zero completed scenarios/Campaign Games**. Replay verifies this same
action and adds no sample, historical play or game.

Only immutable after-028/029, the frozen record-29 row and sealed Confederate
own-public input/choice were used. No mutable current view or future USA008
decision was inspected. The pending normal Dispatch reveal was reconstructed
on a clone to bind the after-028 snapshot to the actual row-29 before-state
and frozen own input; it is not an additional historical reveal.

## Force and route

Actual **115 Galveston pays two OC** for Smith with six existing infantry and
Beauregard as his single additional general. The supplied card face was read
and its hash matched the module registry. Its event is not implemented or
removed from the deck: the ordinary OC goes to the discard.

Smith's actual Strategy two pays the activation. As the active Corps general
he commands despite Bragg and J. Johnston having higher political ratings.
Smith's political six permits accompanying Beauregard's five; neither political
eight general is carried. There is no Army or local cavalry. Six is the actual
Corps SP limit, and the departure leaves exactly one infantry with Bragg and
J. Johnston, satisfying the literal two-generals/one-SP stationary requirement.
Both generals remain at Manassas. No additional reserve, Army appointment,
relief or political penalty is invented.

The actual seven entries are Manassas → Culpepper → Gordonsville →
Charlottesville → Lynchburg → Wytheville → Lewisburg → Charleston, WV.
Every exact reviewed source edge is available and ordinary. Five rail steps
followed by two road steps cost seven of eight Corps MP; there is no rail
bonus, pickup, drop, conversion or extra loop. No selected connection crosses
a river blue bar. No actual Union general-led force is adjacent to a selected
entry and able to intercept it. The Grafton Corps can reach Franklin, which
this selected southern route does not enter.

## Actual Medium result

| Item | Independently checked result |
|---|---|
| Force/size | CSA six versus USA one, seven total SP: Medium and below the ten-to-one overrun threshold. The target has no general, cavalry, Army, fort or protected resource/capital status. |
| Final modifiers | Smith offense one plus actual ratio four gives CSA five. Beauregard supplies no extra Corps DRM. Supplied leaderless USA has zero. |
| Dice/CRT | Natural **3/1** becomes modified **8/1**. The printed Medium Def/Att columns give **2\*/1**. Literal columns from rendered 2024/supplied-2014 page 34 match the separate legacy transcription. |
| Victory/loss | Raw two versus one makes CSA the formal winner. Actual casualties are one each, with defender loss capped by its existing one SP. Capped 1/1 losses do not change the raw-result winner. Five CSA infantry occupy. |
| Generals | The actual maximum modified result is eight, so `possible_general_casualty_window` is **false**. No general-casualty roll occurs; both Smith and Beauregard survive. This trace does **not** execute a live 7.72 skip after a true casualty window. |
| Stop | The rule permits further Corps movement after this prebattle 6:1 victory, but the recorded seven-step plan ends at its named objective. No unrelated eighth entry occurs. |

This differs from USA007: that earlier modified-ten battle opened a possible
window and then the actual high-odds exemption applied. Here no window opens
in the first place. Although the unchanged six-to-one conditions would meet
7.72, this actual roll does not add executed coverage of that branch.

Independent positive land LOCs establish both supplied inputs. The CSA approach
is Lewisburg → Wytheville → Lynchburg → Charlottesville → Gordonsville →
Hanover → actual undestroyed Richmond, paired onward through Drewys Bluff,
Suffolk, Weldon and Goldsboro to actual undestroyed Fayetteville, NC. The USA
defender independently reaches Pittsburgh's northern rail source through
Charleston → Parkersburg → Grafton → Wheeling → Pittsburgh, excluding the
attacking origin Lewisburg. Thus this audit need not rely on every naval-control
network conclusion to establish defender supply. The occupied CSA endpoint
has the same positive land route with only its own enemy-PC space excepted.

All **sixteen response windows** execute in the proper order: activation,
expenditure/entry for each of seven steps, and battle start. Each records an
implemented source-backed service; no response card, interception or battle
modifier is used. The target-entry record contains a rejected leaderless
Division retreat evaluation toward Alton with `die:null`. No discretionary
retreat die, naval retreat or relocation happens. It is not a rolled failure.

## Complete accounting and evidence

| Account | Actual result |
|---|---|
| Infantry | USA 34 → 33, solely Charleston's one casualty; CSA 26 → 25, with six departing Manassas and five survivors at Charleston. Existing cavalry is unchanged. |
| Generals/Armies | Only Smith and Beauregard move to Charleston. All other generals, Army rosters, command, cavalry, elite and return/death tracks remain unchanged. |
| Cards | One actual 115 leaves CSA's hand and is discarded. Other own cards, the opposing hand, draw pile, removal/resolution zones and draw count are unchanged. No event, response or replacement draw occurs. |
| RNG/Dispatch | The saved dice stream advances exactly two d6 calls, giving 3 and 1. Strategy/general RNG and the face-up Dispatch remain unchanged throughout this activation. |
| Clocks/objectives | Summer becomes USA three/CSA three normal plays; next side USA. The new Charleston objective retains one normal play; USA's Winchester objective is unchanged. |
| PC/state/SW | Charleston retains its USA PC. All four USA West Virginia markers remain; state control remains CSA. Every PC, resource, fort and capital is unchanged. SW stays 103 plus for both sides. No early political denial, state conversion or Medium-battle large-battle award is booked. |

The complete nonlog after-state matches an independently constructed exact
manual delta. The preceding log prefix is unchanged; only seventeen response
state snapshots, one commitment, one Medium battle and one normal completion
are appended. The battle belongs to CSA's third normal play while its resolving
counter still shows USA three/CSA two; completion advances the real counter once.

The initial checker stopped at its fortieth contract, before any replay, after
incorrectly treating Lynchburg as an ultimate resource. Lynchburg is an
intermediate route point. The corrected independent path continues to Richmond
and its valid second resource. The old checker, failed 39/40 receipt and output
are retained as `CSA007_actual_initial_check.py`,
`CSA007_actual_initial_failure.json` and `CSA007_actual_initial_output.txt`.
This was an audit-fixture error, not an engine failure. The final run passed
77/77 and used the sole permitted isolated replay. The two runs are not 117
unique contracts or additional played battles.

**Author overlap:** I authored `military.py`; movement/source checks are an
overlapping-author source/accounting audit. I did not author the new
`battle.py` or older `combat.py`. Expected battle results use primary printed
rules/table values, independent positive paths, exact RNG advancement and
whole-state conservation. The current-engine replay is not an independent
rules engine. No source, live pilot or prior evidence was modified.

This action exercises actual land movement, companion support, a Medium CRT
and casualties. It does not certify paid interrupts, successful interception,
leader death, forced retreat, Army merger, autonomous selection, complete-game
strength, win rates or physical playtesting. PC conversion and the political
objective still require their actual later permission and timing.

Reproducer: `python3 evidence/pass18/CSA007_actual_check.py`.
Frozen final receipt and output:

- `evidence/pass18/CSA007_actual_review.json`
- `evidence/pass18/CSA007_actual_check_output.txt`
- `evidence/pass18/CSA007_actual_row29.json`
- `evidence/pass18/CSA007_actual_card115.png`

Primary CRT/7.72 page evidence is reused unchanged from the frozen USA007
audit and hash-bound in this receipt. Primary rules baseline:
https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/FTP_RULES_2024-FINAL-web.pdf
