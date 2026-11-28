# Reproduce the development snapshot

Use the pinned Python packages in `requirements.txt`; `evidence/runtime.json` records the Python and font fingerprints used for the printables. The current workspace's primary runtime Python already has those packages. Node is needed for the actual-JavaScript bookkeeping harness.

From this directory:

```sh
python3 scripts/make_decks.py
python3 scripts/build_helper.py
python3 scripts/build_printables.py
python3 -m unittest discover -s tests -v
python3 research/design_policy_assertions.py
python3 research/rules_combat_probe.py
python3 research/retention_assertions.py
python3 research/pass02_phase_assertions.py
python3 scripts/pass02_trace_check.py
python3 scripts/pass03_generated_turns.py
python3 research/pass03_pilot_assertions.py
python3 scripts/pass03_shortlist_adoption.py
python3 research/discard_contract_study.py
python3 evidence/battle_aid_verify.py
node evidence/helper_dom_harness.cjs
python3 scripts/verify.py
python3 scripts/package.py
```

`verify.py` creates two fresh PDF builds, compares them against the shipped outputs byte for byte, checks their text bounds and card inventories, and verifies current source and helper receipts. It records a scoped verification JSON. It does not run a game. Do not silently replace a failed log or describe a narrowed model as a full campaign.

The workspace runtime can be selected with `CODEX_PRIMARY_RUNTIME_PYTHON` and `CODEX_PRIMARY_RUNTIME_NODE` when the system defaults lack the required libraries.

For module extraction, use `research/module_extract.py` with the original user-supplied VASSAL file. Its documented CLI accepts an output root for an independent rebuild. Original commercial artwork, whole official rulebooks and source transcripts are excluded from the packaged project. Public source URLs and factual metadata remain available.

The `output/` directory contains the offline helper and its six local PDF downloads. Keep the directory together. No public site has been deployed. No real-browser, physical-playtest or campaign-strength pass is claimed.
