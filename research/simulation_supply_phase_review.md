# Independent supply and endphase review

The corrected bounded components pass **17 independent source fixtures** and a fresh run of **49 author tests** (26 supply,23 phase), with their source hashes stable during each run. No played game, full political phase, complete turn or win-rate observation was added. The fixtures use the actual244-space `WorldState` and, where stated, the actual traced map; partial-graph and explicit-UNKNOWN fixtures test the conservative API contract rather than pretend those graphs are the full game.

Reviewed contracts: GMT2024 sections5.53,6.62–6.63,6.83–6.84,8.1/8.2/8.11/8.12,9.1/9.2,11.1,12.2/12.4/12.9/12.11 and the actual political-step17.21 checkpoint. The source remains the declared2024 rulebook and supplied2014 map; full current physical-map parity remains unverified. No commercial images were added to deliverables.

## Confirmed corrections

### SP01 — missing river classification invented a coastal supply source

With a real starting `WorldState`, a deliberately partial reviewed Cincinnati node declared only `port=True`, `coastal_fort=False`, known0resource and no north rail exit. Its river classification was absent, there were no recorded edges, and the naval oracle explicitly returnedFalse. The old resolver still certified a zero-length coastal-sea LOC at Cincinnati. It had interpreted missing river metadata as a positive non-river/coastal fact.

This was a false positive under the positive-only contract: missing classification cannot prove free sea access. Before evidence, including the exact source hash `e568dd70dc4a8fadddafafae3bcfb7806bedb9d7e97d644b5fe5e578db0450fd`, is in `supply_phase_review_unknown_port_before.json`.

The supply author now requires positive reviewed coastal identity/classification. The independent partial-Cincinnati control returnsUNKNOWN, never OOS.

### SP02 — a missing coastal association edge invented an unguarded port

A valid full `WorldState` moved the Confederate Mobile infantry to Memphis, moved one Union infantry from Cincinnati to Mobile and made Mobile Union-controlled. Fort Morgan remained Confederate-controlled. A partial graph contained only Mobile's known non-river port node and omitted the Morgan association edge. Despite an explicitlyFalse naval-control oracle, the old resolver certified free sea supply because missing association had been treated as no guard.

Section8.2's coastal category and6.62.4 require the actual associated fort. The before result is retained in `supply_phase_review_unknown_guard_before.json`, also at source hash `e568dd70...`.

The author now uses the verified eight fort–port associations for both Union coastal and Confederate runner-source checks, independently of whether an otherwise partial graph recorded the association edge. The independent Mobile control now returnsUNKNOWN. The author also retained a positive New Orleans case: its Mississippi code does not erase its coastal source when New Orleans and Forts St.Philip/Jackson are actually Union-controlled. Pending enemy naval weapons at a guard remain unresolved instead of being silently ignored.

### SP03 — cavalry removal occurred too late for dependent infantry conversion

The old phase processed infantry to a fixed point and only then removed enemy PC under cavalry. A real-map position put a Union cavalry brigade at Confederate-PC Falmouth and one Union infantry at Confederate-PC Lexington. Lexington's other exits, Frankfort and Somerset, also had hostile PC. Removing Falmouth's enemy marker makes that border space neutral and opens Lexington's LOC through Falmouth–Cincinnati; sections5.53/11.1 then require the infantry conversion in this phase.

The actual source crop was independently inspected: Lexington has the Falmouth/Frankfort rail links and Somerset road. Working images stay under `tmp/`; none is delivered. On the actual map/resolver, Lexington's result changes fromUNKNOWN to supplied through `Lexington, KY → Falmouth → Cincinnati → Columbus, OH → Sidney` after the cavalry removal. The old phase instead blocked before making the legal cavalry removal. With an explicit negative eligibility provider it could finish while omitting the now-required infantry conversion. The actual-map UNKNOWN branch and old phase hash `e174e3d11b37f8eec4a6149ba4fb1bd7b55ab6ee5b214e5c9289dee5f423d909` are retained in `supply_phase_review_cavalry_before.json`.

The author moved meaningful permitted cavalry removals before the first infantry query. The independent actual-map case now removes Falmouth's marker without placing a new one, then converts Lexington. Enemy cavalry already blocks an opposing ordinary land LOC before its marker removal, while the Union naval-controlled river exception is PC-independent; the fix does not invent a new cross-side preference. More complex future naval-control interleavings still require their real handler.

## Conservative handling and useful supported cases

The north-edge railroad source at a force's own enemy-PC origin is plausibly permitted by8.1's origin exemption plus8.2, but the inspected source does not expressly settle that reading. The author conservatively leaves itUNKNOWN pending a verified ruling. This is an identified conservative limitation, not a claimed designer ruling that the source is illegal. The original12 Union garrison proofs remain positive.

Unknown LOC at three SP is immaterial to attrition: normal loss makes two, and forage is zero either way. The author now computes that numerical boundary first and records that no supply query was needed. It does not certify supply. UNKNOWN remains a blocking dependency whenever forage can change the result. This reduces unnecessary aborted phase attempts without changing a human rule or adding resources.

The independent fixtures additionally verify:

- Positive live LOC paths and Confederate paired-resource evidence; changing private card order/logs does not change the physical supply result.
- Actual infantry fixed-point conversion through Falmouth/Lexington/Frankfort with other routes hostile.
- Nashville's real5-point resource effect plus Fisher's real1-point fort effect: from100−/100+, the combined step ends Union108+/CSA91−. Neither is awarded twice. A declared positive resource cannot be overridden to0 by a callback.
- An unknown remaining conversion rolls back a certain earlier fort capture and its SW; no partial phase commits.
- The explicit6.63B isolated-Washington case:7SP lose2 normally, then1 forage, ending4. This uses a source-grounded negative certificate rather than treating a failed partial-graph search as OOS.
- A legal isolated four-SP Confederate Fort Monroe distinguishes the unresolved coastal-forage profiles:3 final if exempt,2 if forage applies. Without a material ruling, the entire phase blocks atomically.
- Cavalry loss/return choices and unresolved general/Army consequences block instead of silently selecting or deleting components.
- Actual Campaign PC-step/weariness CSA-zero checkpoints stop the driver before later phases. These constructed endpoint fixtures are not preceding complete games.
- Registering these components does not automatically install the missing state-control/Mississippi step or permit it to be skipped. Separate new step2 work is outside this review.

## Evidence and limits

Run `python3 evidence/simulation/supply_phase_review_assertions.py`. Current output is `supply_phase_review_results.json`:17 tests,0 failures,0 errors, stable hashes. The author-suite run is `supply_phase_review_author_tests.json` plus its log:49 passing tests, separately labelled.

The first independent run had one checker naming error: official text spells Aquia Creek, while the supplied immutable module's canonical identifier is **Acquia Creek**. That KeyError is preserved in `supply_phase_review_first_run_name_error.json`; correcting the fixture identifier produced the current17-pass result. No production defect is claimed for that checker error.

Final reviewed source hashes are supply `6f8924b7880daf9708aba96db065f4f2c00d15541e59c9ad46b4a91d3c2d56af` and phases `2a7db1c6e4a266f6dc9d676380a5f940083b5db9c7b0308182d95047716d3e73`. The WorldState hash in this run includes the new border-history fields; the earlier17-test core audit remains historical at its own source basis and was not relabelled by this review.

The resolver proves known paths and retains unknowns. It does not derive all naval pressure, all map closure or every supply restriction from the board. External naval/topology oracles must correspond to the current working state; an opening certificate cannot silently remain valid after a fort/control change. An OOS result requires explicit completeness and no unresolved source facts. Shenandoah's one-force choice, disputed forage, casualty/general consequences, capital replacement and some terminal integrations remain explicit dependencies. State-control/Mississippi implementation is being reviewed separately.

The owned33-system inventory is refreshed once for these bounded capabilities, while all full-game readiness flags stay false. No unsupported attempt becomes a legal draw, and no component/endphase fixture becomes a completed game.
