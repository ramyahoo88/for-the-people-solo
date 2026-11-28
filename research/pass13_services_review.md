# Independent services and reorganization review

Five source-derived postfix methods pass in `pass13_services_review.py`, recorded in `evidence/pass13/services_review.json`. No completed games were run by this review.

The review found two concrete source/implementation inconsistencies during the read:

1. Reorganization checked enemy control at every named route space, including the origin. Rule5.66 prohibits a general **entering** an enemy-controlled space; it does not prohibit leaving one. A lower-ranked Thomas may legally leave a Union Army in still-Confederate-controlled Manassas by the actual road to friendly Wilderness, with the commander Grant and highest non-commanding Sherman retained. The root changed the check to entered spaces only. The independent test confirms the actual1OC movement and unchanged infantry, while retaining rejection of an enemy-controlled destination. The separate friendly-origin requirement for unlimited friendly-rail movement remains.
2. The generic casualty selector did not apply the actual card-specific distinct-space, last-SP, and preferred-geography restrictions before ranking. That could propose the same Washington/Richmond twice for #20/#31 or choose out-of-region casualties for #39 while preferred locations remained. The board event validator correctly rejected those choices, so this was a legal-event selection failure rather than an illegal casualty being committed. The root added the constraints to the live selector. The independent methods now prepare actual legal #20, #31 and #39 events using that selector.

The root applied both reported corrections before this review's first runnable probe executed. Accordingly **there is no retained executed pre-fix failure** for these findings. `services_review_first_execution.json` records the actual first execution, all four probes accepted, and the source digests actually read. Its original recorder scope was mistakenly named pre-fix; the scope label was corrected with an explicit note while case data and hashes were preserved. The source-read observations and the reported reproduction were the basis of the corrections, not invented prior failing test output.

The actual #20 face was also inspected: its final-SP restriction concerns the last SP in the **space**, not only an Army. #39 follows the actual supplied geography recorded in the declared profile, including Maryland rather than substituting an older Delaware summary. No new ruling was invented.

The review also checked that normal entry to a default-command Army can incur the applicable5.22 penalty. The explicit no-penalty10.63 reinforcement-arrival exception does not erase the normal-entry text on printed page16. This proposed concern was rejected before becoming a finding.

The services' full strategic priority scan remains an explicit external/manual requirement. The positive-only supply resolver still does not prove OOS from an absent path. Those are retained simulation limitations, not newly executed full-game validation.
