# Independent nonbattle-loss fix and actual Summer phase review

**The minimal fix is accepted within the tested scope.** The independent
nonbattle/actual-37–38 checker passes **47 contracts**; a separate read-only
actual-33–36 checker passes **23**, both with zero failures. These are seventy
bounded audit assertions, not seventy games or additional project unit tests.
No broad suite was run by this reviewer.

The reviewed `battle.py` SHA256 is
`cc4efe714ee2aa4b3372a9120ca2af0436474b9cc2dc825200b6bea6afff665c`.
The actual pilot now ends Summer at accepted record 38, with seventeen
historical normal plays, two completed turns and **zero completed
scenarios/Campaign Games**. The same-choice phase replay described below adds
no historical phase, action or sample.

## Defect, atomic failure and minimal correction

The actual pre-attrition state is immutable 036, hash
`e13f4cfd0d9749b296851ccde42985cf1a61501bbc82eccdf4f68bc0590548c9`.
Grafton has five Union infantry and Burnside/Buell tied at political six.
Normal attrition needs the real SP count and loss allocation, not a selected
combat commander or its rating.

The preserved old source was compiled into an isolated in-memory module.
Running the old loss helper inside a cloned full attrition component reproduces
the recorded `battle_commander` blocker. **The entire supplied phase input
remains unchanged**, despite earlier losses being tentatively calculated inside
the component's own work clone. The unchanged original halt and the resumed
record 37 have the same exact choice and before-state. No partial attrition was
carried forward or historical choice rewritten.

The correction reads actual side-specific infantry and cavalry identities
directly instead of constructing a defending combat formation. Only that
initial loss-validation path changes. It does not appoint a commander, waive
real loss allocation, alter attrition arithmetic, award an action or touch the
actual battle commander-selection procedure.

Independent boundaries checked on clones/constructed fixtures:

- The fixed Grafton one-SP loss changes exactly its infantry five to four,
  without choosing or moving either tied general.
- A genuine defending combat formation at that same tied stack still blocks
  until an owning commander choice is supplied; an explicit Buell choice works.
- Actual Richmond's one infantry plus Stuart's one cavalry SP cannot pay a
  two-SP loss through fictitious infantry. Missing cavalry allocation blocks
  before mutation. Explicitly losing Stuart and the infantry removes the real
  brigade and returns its Confederate general in three turns, with no invented
  killed-general replacement SP or SW effect. Excessive total losses remain
  rejected before mutation.
- A constructed attrition fixture that really creates excess generals still
  needs the opponent's legal removal choice. An absent choice blocks the whole
  phase atomically; the explicit eligible choice returns exactly one general.
- A constructed Army loss protects its actual commander and highest-political
  noncommander from excess removal. A separate last-Army-SP fixture still
  removes/returns the actual marker and general and charges the real Union ten
  SW loss.

Those safeguards are local component fixtures, not claimed historical campaign
positions. The mutating loss helper explicitly leaves atomicity to its caller;
the phase wrapper's work-clone boundary is what prevents a failed phase from
committing partial losses. Baseline one-SP cavalry and optional-capability-off
assumptions remain unchanged.

## Actual mandatory Summer phases 33–36

Each full nonlog snapshot delta matches its exact prescribed effect, with one
phase-completion log and no Strategy/normal counter advance:

| Record | Actual verified effect |
|---|---|
| 33, capital replacement | Both capitals remain on the board. No placement or SW transaction occurs; only the phase advances. |
| 34, occupation conversion | Only Charleston, WV's USA PC changes to CSA. Its five actual CSA infantry have an independently traced friendly land LOC to Richmond and the real Fayetteville, NC resource pair. No resource, coastal fort, cavalry-PC or SW effect occurs. |
| 35, state/Mississippi | West Virginia now has three USA/four CSA PCs. The existing CSA state and first-control flags stay in place; **no repeated first-control five SW** is awarded. Neither faction newly meets the seven-PC threshold in Kentucky or Missouri. The actual CSA fort at Columbus, KY is a Mississippi-denial witness, so no Mississippi bonus is booked. |
| 36, weariness/guilt | This is Summer turn two. The Fall penalty phase is called but owes no transaction. Both SW remain 103 plus. |

Both hands are empty throughout these mandatory steps. All physical fields
other than the one actual occupation marker are conserved; PC conversion is
not attributed to the earlier Corps entry or discard card. The state-control
step follows occupation conversion at its proper timing.

## Actual attrition 37 and turn end 38

Independent rule-9.1 arithmetic identifies exactly six stacks above two SPs;
all have three to six and lose one. Literal after-loss strength determines
whether rule 9.2 can matter.

| Side/space | Before → after | Forage |
|---|---:|---:|
| CSA Charleston, WV | 5 → 4 | 0 |
| USA Grafton | 5 → 4 | 0 |
| USA Urbana | 4 → 3 | 0 |
| USA Washington, DC | 5 → 4 | 0 |
| USA Winchester, VA | 5 → 4 | 0 |
| USA Zanesville | 3 → 2 | 0 |

The five material forage screens have independently traced positive **land**
LOCs to northern rail sources or Richmond's paired resource network. This does
not rely solely on the effect receipt's naval-port supply claims. Zanesville's
new two-SP strength makes further attrition zero regardless of supply. No
Shenandoah or coastal exemption is used. Winchester's USA PC also prevents
assuming all three Valley spaces remain Confederate-controlled.

The entire actual-37 nonlog state equals the manually expected six infantry
decrements and phase change to turn end. Generals, Army/cavalry identities,
cards, PC, resources, SW and all RNG/Dispatch state are unchanged. Totals become
**USA 28 infantry; CSA 24 infantry plus Stuart's existing cavalry SP**.

Actual 38 changes only turn two to turn three and the phase to
`reinforcement_B_USA`, plus its one completion log. Fall 1861 skips arrival
Step A under the actual scenario schedule. No reinforcement, general draw,
Strategy card or normal action is granted by this turn-clock advance. The
short scenario has not reached its Fall end check and records no game result.

One isolated clone chain re-executed the exact accepted choices for 37 then 38
and matched both entire receipts and after-states:

- 37: `df0bd5fd65211542eae182a674d13a8db72f4142285b1dad38e1e81aaf7cec9f`
- 38: `b020fe5396283b934d25dd475b340b4762b410b6111b4b2859b2da01ae103f43`

The 33–36 audit executed no phase or replay. All immutable snapshots, halted
choice, fixed rows and source hashes remain unchanged. No live pilot command
or future strategic-movement choice was issued by this reviewer.

## Evidence and limitations

I authored `military.py`; that overlap is declared and it was not used to supply
these nonbattle-loss expectations. The reviewed fix, `battle.py` and phase
handlers were written by other workers. Primary 2024 rules 9.1–9.2,
5.29/5.34/5.54, political timing and the 1861 turn schedule were checked.
The old failure is deliberately reproduced as an expected contract, not hidden
or reclassified as a completed phase.

The review covers this correction and these actual Summer transitions. It does
not establish every possible loss/event combination, all optional capabilities,
an autonomous policy, full scenario completion, win rates, balanced strength or
physical playtesting. The source owner's targeted 53-method run and root's
full/clean verification remain separate evidence; they were not repeated here.

Reproducers and frozen receipts:

- `python3 evidence/pass21/independent_nonbattle_check.py`
- `evidence/pass21/independent_nonbattle_review.json`
- `python3 evidence/pass21/independent_summer_prefix_check.py`
- `evidence/pass21/independent_summer_prefix_review.json`

Only the new report and `evidence/pass21/independent_*` artifacts were written.
