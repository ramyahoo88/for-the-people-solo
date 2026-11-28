# Independent retention and discard ranking audit

Scope: the pure candidate-ranking harness and the printed decision specification. This is not a legal-action generator, game trace, strength test or full simulation. Main source was being corrected by root during the review; the before/after sources are distinguished below.

## Confirmed: discard can impersonate objective progress

**Player impact:** the prototype can spend a real Strategy card on a useless voluntary discard when a useful legal operation is available. A target label on the discard makes it appear to follow the active objective, despite producing no progress. This violates the supplement's turn priority6-7, not a rule forbidding all voluntary discards in the human game.

**Expected:** follow-through requires a useful legal action advancing the objective. Voluntary discard is the final fallback after useful legal plays.

**Exact declared-legal ranking fixture:** Union holds actual #1 Empty Haversacks and #15 Mosby's Raiders, both1OC. Current objective is Nashville, with one committed play remaining. Supply two candidates: a discard of#1 labelled target Nashville, `meaningful=False`, and an ordinary1OC political operation using#15 at Grafton, `meaningful=True`. Both are supplied as externally legal. Nothing in this fixture asserts a complete board or independently validates PC eligibility; it isolates the promised ranking contract.

**Observed before:** `choose` selects `discard`. `rank_key` gave the matching objective priority before its later discard-purpose penalty, and the `meaningful` guard intentionally permits discards. The target name therefore outranked the real operation.

**Source:** `src/policy.py`, `rank_key` tuple; objective comparison precedes purpose comparison. Frozen pre-fix source `evidence/pass01/policy_before.py`, SHA256 `4d3b12a91bac8061216ea7eb324b9e6855dfdf92318ef26c2cea6ff7236ffad7`.

**Smallest fix applied by root:** add `int(c.use=='DISCARD')` as the first rank component. This keeps all accepted compulsory/useful non-discard plays ahead of discard, irrespective of a supplied target label. Hard legality, Special-card restrictions and candidate rejection still run first. It does not invent a free pass or make voluntary discard illegal in the base game.

**Independent reproduction:**

```sh
python3 research/retention_assertions.py --baseline
python3 research/retention_assertions.py
```

The frozen baseline gives3 passing checks and the expected1 failure, selecting `discard` instead of `useful-pc`. The current corrected source gives4/4 passes. Corrected source SHA256 at review: `5861994f0f474b559a2888aa713488536c0d22b7e5054f16994346b3f0101386`.

Root separately retains a48-Dispatch baseline sweep in `evidence/pass01/discard_baseline.json`. That is additional root evidence, not48 independently reconstructed games.

## Retention suspicion: not confirmed as a printed command-rule breach

The initial suspicion was that a protected1OC card loses to an unprotected3OC card because OC value precedes `preserve_for_objective` in the comparator. That comparator behavior exists, but the proposed example does not establish violation of the printed exception to preserve the **last affordable card for an urgent known command**: a3OC card also pays an ordinary1-cost command under5.14. The1OC is therefore not the last affordable command card in that stated hand.

The ordinary lowest-adequate-OC rule remains intentional. The independent checks verify it, and verify that equal-cost protected cards are retained. No retention change is recommended as a confirmed correction on this evidence.

There is a separate useful design hypothesis: a uniquely valuable low-OC interrupt/event might deserve protection against an ordinary high-OC spare. The current flag does not enforce that protection across different OC values. That needs an explicit printed policy definition and matched legal-position tests of opportunity cost; it should not be presented as a discovered base-game rules bug or an already proven strength improvement.

## Result and limits

One concrete ranking defect confirmed and independently rechecked after correction. Four focused assertions pass on the corrected source; three of those also passed before, so do not count all four as new defect fixes. Force composition, actual PC eligibility, full event effects and campaign outcomes remain outside this audit.
