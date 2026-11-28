# Independent naval review — Pass 13

Verdict: **accepted for the specifically documented component scope after the
confirmed corrections below**. `research/pass13_naval_review.py`
executes 25 independent methods. The methods include 24 separate actual
running-guns face executions; none is a completed game or a strength sample.
The accepted current receipt is `evidence/pass13/naval_review.json`. The earlier
17-method acceptance remains separately preserved in
`evidence/pass13/naval_review_initial_accepted.json`; it is not restamped as
verification of later source changes.

## Sources and actual observations

I read the official 2024 text for 6.11–6.16, 6.2–6.26, 6.3, 6.5–6.63 and
6.81–6.87. Printed pages 27 and 28 were separately rendered at 1800 pixels and
visually read, including both columns, the Paducah/Dover figures and their
captions, all four numbered naval-pressure conditions, the Mississippi opening
diagram, the two bracket examples and all eight coastal-fort associations.
These observations ground the independent expectations rather than copying the
author tests. The underlying official PDF remains at the recorded 2024 source
hash. Full physical 2024 component parity and an independent visual review of
every one of the 2014 bitmap's water junctions are outside this check.

For the refreshed check I also visually read the actual 2024 printed page 29,
especially the full 6.82 destination wording and its SP-versus-PC distinction.
I independently reopened the official Q&A at
https://forthepeopleqa.wordpress.com/qa/ and read its March 2017 non-navigable
pressure answer. It expressly names Pittsburgh. That older clarification is
compatible with the 2024 6.6 description of the northern non-navigable pressure
sources; the page's stale statement that 2014 is the latest rulebook was not
adopted. I separately viewed the retained immutable-2014-source crops showing
Pittsburgh's thin Ohio continuation and La Fayette's thin Wabash continuation
above Terre Haute. La Fayette is an application of the general ruling to that
observed map connection, not a separately named Q&A example.

The tested source bindings are:

| File | SHA-256 |
| --- | --- |
| `src/simulation/naval.py` | `1d1bb7f910a2e9cb3cec239837cf7b573fefc7fcea8ac5ecaa810b2f293d25bc` |
| `src/simulation/naval_actions.py` | `cdfd21fe81b91116f66193f023fae1f59a9f7682703e2a5eb5af1c459e90453d` |
| `data/simulation/naval_network.json` | `21814816e295132cfda9d6c9d78ce82e14e66385b42b03fecb3c97512c7e8323` |

## Confirmed and corrected finding

The pre-fix source `69370b9009236f6fb54e0eb3abddfba21c615a0e531a2c0acec9477c302e6090`
included Cavalry Generals in the source Army's political-ranking maximum.
Their actual counter metadata has political rating `None`. A legal ordinary
naval detachment could crash with `TypeError: '>' not supported between
instances of 'NoneType' and 'int'` before action preparation.

The independent constructed position has the Army of the Potomac in Washington
under its existing McDowell commander, with Burnside (P6), Sherman (P5) and
Pleasonton (no political rating). One existing infantry is converted to the
actual cavalry SP, preserving total SPs. With the real #12 3 OC, Sherman and one
infantry can move to Annapolis: McDowell and required second-in-command Burnside
remain, as do sufficient source SPs. The old code crashed while evaluating
that legal selection. The code now ranks only regular generals.

The original source is retained as `naval_review_actions_before.py`; the
reproducible failing observation and exact fixture state hash are in
`naval_review_before.json`. The current independent method and the author's
separate regression both pass. This was an engine defect, not a rule change or
permission to detach the actual Army command positions.

The independent checker's first suite run also had an unrelated naming error:
it searched the module point list for `Monroe, LA`, while the exact supplied
space is `Monroe`. The resulting StopIteration and initial receipt are retained
in `naval_review_initial_output.txt` and
`naval_review_checker_space_name_error.json`. Correcting the checker to the
actual point name made that source example pass; no map or engine rule was
changed for it.

## Refreshed headwater and destination controls

The naval author later identified a missing pressure-head condition and root
identified a missing 6.82 destination condition. Their actual before receipts
are `naval_pressure_head_before.json` and `naval_guard682_before.json`, with
the latter's full source retained as `naval_before_guard682.py`. These were not
found by the original 17 methods. I reviewed the primary wording and the
retained witnesses, then added and executed **eight new unique methods** on the
changed code rather than merely updating its hash:

| New method group | Unique methods | Independent expectations |
| --- | ---: | --- |
| Non-navigable pressure heads | 3 | Pittsburgh plus Louisville blocks the Ohio stretch; La Fayette plus Vincennes brackets Terre Haute; removing the head fort restores pressure; neither head becomes a navigable port or a route shortcut |
| Guarded destinations under 6.82 | 5 | The initial upriver New Orleans landing is barred while transit through it to assault Forts St. Philip/Jackson remains available; occupation of the coastal fort does not replace its PC change; strategic/retreat destination checks remain distinct from a separately legal river LOC; all eight guard associations apply; an actual paid-action plan rejects the prohibited landing before payment |

The full current run executes all 25 methods, including the earlier contracts
and 24 gun-face executions. New pressure points leave the actual port inventory
at 64. A guarded New Orleans destination is denied even with a running-guns
permission; the same actual held 3 OC and source can still prepare the legal
assault on its coastal fort through the New Orleans river port. No navigation
die is drawn by either route assessment or plan preparation.

Source implications are bounded: 6.82's destination prohibition is unqualified
by approach direction, and 6.22 permits passing through ordinary river ports.
The two different endpoint answers therefore follow the actual text. The LOC
control does not declare a guarded port reachable from the ocean; it supplies
the separate legal river path from above, after the intervening counterfort is
removed. Farragut's named exception still requires its own implemented actual
event executor.

## Accepted contracts

- All 64 declared port identities match the factual map inventory, with no
  missing or invented port. This identity check alone is not topology proof.
- The actual opening denies the named Southern Mississippi and tributary
  regions while the northern ports remain under Union naval pressure.
- The lone-blocker, Southern-source tributary, bracketed river and coastal
  conditions in 6.62 reproduce their printed named examples. In particular,
  Paducah blocks Tennessee pressure but not Cumberland pressure; a Dover fort
  blocks both. The Columbus–Vicksburg bracket blocks the stated Arkansas and
  Yazoo spaces; moving the lower blocker to Port Hudson also blocks the Red
  ports. The St. Louis/Vincennes/Louisville case denies Cairo with the Southern
  coastal fort still Confederate-controlled.
- Non-navigable northern head blockers also stop pressure without becoming
  additional naval origins/destinations, as verified by the eight-method
  refreshed scope above together with the new guarded-destination controls.
- A Union SP sitting on a still-Confederate coastal-fort PC does not open its
  guarded port. Actual PC change opens the sea pressure. All eight printed
  associations were checked separately.
- Aquia/Acquia's exact physical identifier applies the Potomac fort rule both
  from and into Washington. Naval strategic movement does not run those guns.
- Dover's river stations do not create an inland water shortcut. A voyage from
  Cumberland to Tennessee goes through the Ohio and meets Dover's game port
  twice. A second physical Dover fort pass remains explicitly unknown rather
  than being covered by an invented one-roll exception.
- Ordinary, torpedo, Foote, and torpedo-plus-Foote gun success counts are 3, 2,
  5 and 4 d6 faces respectively. These are actual paid component executions
  with declared human declines of optional reactions, not autonomous opponents.
- Actual #112 is paid and removed before the navigation roll; the outer normal
  clock advances once. A missing material entry reaction after a successful gun
  roll restores actual cards, board, logs and RNG on rollback.
- An occupied coastal fort whose PC is still Confederate cannot be used as a
  Union naval origin. Route results do not change with opposing held identities
  or future Strategy-deck order.

## Remaining scope

The normal naval adapter and explicit pressure network still depend on the
actual public reaction policy and military consequences. This review does not
add Army-size Campaign naval moves, Farragut's different exceptions, complete
Confederate intercepted amphibious resolution or every general/Army merger
branch. Newly added separate naval-retreat code was not included in this
source-bound review. Off-map sea-to-northern-river transit is not inferred from
the non-navigable pressure sources. No complete scenario, campaign, win rate,
real-browser session or physical tabletop trial was performed by this audit.
