# Independent review of the pass05 naval fixture

Reviewed current `research/pass05_naval_position.md`, `evidence/pass05/naval_position.json`, `src/naval_choice.py` and its tests. Independently inspected the retained module map crop `tmp/pass03_nashville.png` (Cairo, Ohio/Cumberland, Dover, Clarksville and Nashville) and actual card12 face `tmp/pass03_reaction/012.png`. Checked official2024 rules5.42–5.43,6.11–6.12,6.21–6.26,6.31 and8.1/8.12/11.1. Map geometry was not inferred from coordinates. Current source hashes are in the review receipt.

## Finding corrected during review

The first fixture claimed that Dover's general-free infantry could attack occupied Clarksville by an ordinary Division move, forcing a three-SP field package. That premise was invalid under5.42: the Division cannot enter enemy SP. Review sent the exact issue to the author before adoption. The author retained a clearly labelled reconstructed invalid first draft and corrected the final fixture to one-SP light packages, leaving two at either origin. It no longer claims the illegal threat. This was a fixture error, not an observed illegal play by the shipped policy.

## Final bounded verdict

No confirmed illegality found in the corrected one-SP fixture under its declared public facts. Both naval origins are friendly ports; card12 has3OC and is an opponent event usable as ordinary Union OC without triggering its event. A general-free naval entry into enemy-controlled Clarksville is permitted by5.43. Both actual river routes are visible on the map; the Cairo route passes Dover once, whereas Nashville reaches Clarksville before Dover. With no ironclad/torpedo, only the former requires the unmodified gun roll. There is no landing battle, no immediate PC conversion and no extra naval/land action. The supplied Nashville-controlled land chain gives the endpoint a LOC;8.1 excludes the force's own location from its friendly/neutral path requirement.

The gun-success comparison is3/6 versus6/6 for the same one-SP occupation. This is a conditional voyage comparison, not a campaign win rate. The author appropriately does not claim every reading of the old procedure selects Cairo. Existing route/exposure preferences could already choose Nashville, so the result supports an explicit safer tie preference rather than a universal baseline misplay.

The code is a narrow externally certified comparison. Review requested that the equivalence certificate cover ALL normal higher-priority material fields, including generals relocated, actual movement cost and endpoint supply/safety; the author strengthened that contract. The code does not independently calculate or verify those fields. The callers must not reuse the certificate merely because two effects share a target name.

## Independent checks and limits

`research/pass05_naval_review_assertions.py`: five passing methods check the corrected retained fixture, both baseline directions, gun branches, missing-certificate behavior, different card/activation exclusion and declared SP conservation. These checks execute actual `prefer_gun_safety`; they do not execute a map or game engine. The stationary/moving arithmetic is an independent comparison with declared outcomes, not a full move transaction.

The source-grounded route was inspected, but the broader friendly supply chain and absence of other public threats remain explicit constructed-position stipulations. No complete map graph, actual-game reachability proof, unknown opponent-hand model or exhaustive tactical alternative search was performed. General naval retreat, post-battle losses and full Campaign timing remain outside this particular fixture. No complete campaign or human tabletop playtest is claimed.

### Printed-procedure parity follow-up

The newly inserted FORCE §F wording initially said to apply gun safety “before the final movement/name ties,” while the module's strengthened certificate requires equality on actual movement cost and other normal material priorities. Review requested a precise paper clarification: all ordinary material priority fields tied, then gun safety before printed-name ties. This is an alignment request, not a changed numerical result for the declared two ordinary naval plans. The final paper wording should be checked after root integration.
