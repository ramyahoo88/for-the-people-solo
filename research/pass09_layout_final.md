# Pass 09 final targeted review after root fixes

The final second rebuild passes this targeted rendered review. No additional clipping, overlap, orphan heading, numbering loss or new clear player-impact contradiction was found. I did not change production sources or output files.

The earlier full review in `research/pass09_layout.md` and its frozen `evidence/pass09/layout_audit.json` remain historical records of the exact original artifact hashes. Root subsequently confirmed and fixed the Costly Mistake/routine-17 ranking disagreement and the incomplete explicit event fallback. The first postfix receipt (`layout_postfix_*`) is retained as intermediate history and is superseded by this final receipt; it used wording later refined by root. These historical snapshot scripts should not be rerun as if their assertions describe the final wording.

## Final pages actually inspected

I compared all 19 final rules pages and all 14 final guide pages against the original rendered images at the same PyMuPDF matrix 1.5 / 108 dpi. Rules pages 2, 3 and 4 and guide page 1 changed; the other 29 pages are pixel-identical to the original visually inspected pages. I opened and visually inspected the five final rendered pages below:

- Rules pages 2–4: the eligible-event fallback and its resulting paragraph reflow/continuations.
- Event Guide page 1, both columns: the full-fallback introduction, row #4's canonical ranking, and all shifted entries through #9.
- Quick Reference page 1, both columns: eligible-event fallback and remaining instructions/footer.

The final row #4 visibly requires at least two subordinate generals, counting cavalry, and ranks highest vulnerable subordinate offense+defense, cavalry presence, vulnerable-subordinate count, then proximity. This agrees with the unchanged printed routine 17. Actual victim selection remains random. The main rules and quick reference now visibly include a useful eligible event before permitted ordinary-card discard. The event-guide introduction explicitly returns to the main legal fallback and checks other eligible held events. Special-card and Union Red River restrictions remain stated; this wording does not create an extra legal window or permission.

No heading became stranded, the reflowed rules paragraphs continue in order, and guide page 1 retains all entries without footer intrusion. All images remain only under `tmp/pass09_layout/`.

## Final bounded checks

`research/pass09_layout_final.py` passed 27 checks. These verify the final corrected phrases and ranking order; all 130 canonical and embedded-helper fallback strings; helper row #4 parity; page geometry on the five newly inspected pages; unchanged 19/14/1/44 page counts and seven packet bookmarks; and exact current component/packet text and pixel parity for changed packet pages 3–5, 27 and 31. Only those five changed copied pages were rechecked, rather than repeating the earlier 43-page comparison.

The helper's updated visible reference and all 130 embedded fallback strings were inspected through source/JSON parsing. This is not a rendered browser test. `evidence/pass09/layout_final_audit.json` retains all checks and source/output hashes; `evidence/pass09/layout_final_comparison.json` retains the exact changed-page comparison against the frozen render set.

| Final artifact | SHA-256 |
|---|---|
| Bot Rules | `61679699a98ef3b2fb9336fd2b6324db46ea69937caf196cc2c3312714703b13` |
| Event Guide | `1d03e4fcc4e9a5b44a4b14a4b75bbf741600fe372c62e97d0069d13fd5f1a80f` |
| Quick Reference | `921001d342a8da809251dae23d003c44f8f2d61139d396de28bb13067bddd1bc` |
| Print and Play packet | `7dd74b8b92e92cc3112ee55d069488c8dd48e7c37faf85b30c0f5d012500752a` |

This review adds no commercial-source audit, physical print trial, measured decision-time result, game/campaign result, browser claim or strength/balance claim.
