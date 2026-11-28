#!/usr/bin/env python3
"""Re-run the exact frozen 61-contract card84 checker without restamping it.

Only its single receipt-output path is changed in the parsed AST. Historical
artifacts remain byte-pinned; each exact source-version exception requires its
old baseline and this fresh current-source replay. No new game is run.
"""
import ast
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
FROZEN = "evidence/pass15/operator_review_verification.json"
FROZEN_SHA = "8ad362e8845470b3d1881eeaf929604ce195ebe76028195d7ec0ec11135be30d"
CHECKER = "evidence/pass15/operator_review_USA005_actual.py"
CHECKER_SHA = "840c20ac4d7f9f01f83117166a8637f921863e38b16ffcede87c1340410444bf"
HISTORICAL = "evidence/pass15/operator_review_USA005_actual.json"
HISTORICAL_SHA = "8149c476ab2968c4451101a3f18740ced1563daccc78a5e29f91132917b3b1ac"
NAVAL = "src/simulation/naval_actions.py"
OLD_NAVAL_SHA = "10a151a71e00d5b3cc2724a0cbf92c278a70b9e8c038ed02f0a43a34ab698125"
CURRENT_NAVAL_SHA = "a18b476522d658f13b5033a2c1d2f4dd08b9d1aab836775c313de043f1eca179"
BASELINE_NAVAL = "evidence/pass23/baseline_v18/naval_actions.py"
RUN_OPERATOR = "scripts/run_operator_pilot.py"
OLD_RUN_OPERATOR_SHA = "c9d53f73c797c8ed68529fa17b33e4e99e656061a33e1e454e9465674a7613f5"
CURRENT_RUN_OPERATOR_SHA = "c78b8a1f7f7530eb65bd07fc17ed8e36a9aa850e965cb7164ddabc30f9374d00"
BASELINE_RUN_OPERATOR = "evidence/pass25/baseline_v19/run_operator_pilot.py"
OPTIONAL_IMAGE = "evidence/pass15/operator_review_084.png"
CURRENT_RECEIPT = "evidence/pass25/legacy84_current_receipt.json"
RECHECK_RECEIPT = "evidence/pass25/legacy84_recheck.json"
RUN_OUTPUT = "evidence/pass25/legacy84_recheck_output.txt"


def require(value, label):
    if not value:
        raise AssertionError(label)


def file_hash(name, root=ROOT):
    return sha256((root / name).read_bytes()).hexdigest()


def load_json(name, root=ROOT):
    return json.loads((root / name).read_text())


def verify_historical_review(root=ROOT):
    """Verify immutable artifacts and every source/fixture pin, fail closed."""
    require(file_hash(FROZEN, root) == FROZEN_SHA, "Frozen verification artifact changed")
    frozen = load_json(FROZEN, root)
    require(frozen["hashes"].get(CHECKER) == CHECKER_SHA, "Frozen checker pin changed")
    require(frozen["hashes"].get(HISTORICAL) == HISTORICAL_SHA, "Frozen receipt pin changed")
    verified, omitted = {}, []
    for name, expected in frozen["hashes"].items():
        if name == OPTIONAL_IMAGE and not (root / name).exists():
            omitted.append({"path": name, "frozen_sha256": expected,
                            "reason": "Original commercial card image deliberately omitted from distributed artifact"})
            continue
        require(file_hash(name, root) == expected, f"Frozen artifact changed: {name}")
        verified[name] = expected
    require(file_hash(CHECKER, root) == CHECKER_SHA, "Original actual84 checker changed")
    require(file_hash(HISTORICAL, root) == HISTORICAL_SHA, "Original actual84 receipt changed")
    old = load_json(HISTORICAL, root)
    require(old["checks_passed"] == 61 and len(old["checks"]) == 61, "Historical 61-contract receipt missing")
    require(old["completed_games"] == old["new_games_from_replay"] == 0, "Historical scope changed")
    require(old["source_hashes"].get(NAVAL) == OLD_NAVAL_SHA, "Historical naval pin changed")
    require(file_hash(BASELINE_NAVAL, root) == OLD_NAVAL_SHA, "Exact saved-v18 naval source is missing or changed")
    require(old["source_hashes"].get(RUN_OPERATOR) == OLD_RUN_OPERATOR_SHA, "Historical operator-runner pin changed")
    require(file_hash(BASELINE_RUN_OPERATOR, root) == OLD_RUN_OPERATOR_SHA, "Exact saved-v19 operator runner is missing or changed")
    approved={NAVAL:(OLD_NAVAL_SHA,CURRENT_NAVAL_SHA,BASELINE_NAVAL),
              RUN_OPERATOR:(OLD_RUN_OPERATOR_SHA,CURRENT_RUN_OPERATOR_SHA,BASELINE_RUN_OPERATOR)}
    current, exceptions = {}, []
    for name, expected in old["source_hashes"].items():
        actual = file_hash(name, root)
        current[name] = actual
        if actual == expected:
            continue
        require(name in approved and expected == approved[name][0] and actual == approved[name][1],
                f"Unapproved historical source/fixture mismatch: {name}")
        exceptions.append({"path": name, "historical_sha256": expected, "current_sha256": actual,
                           "historical_source_copy": approved[name][2],
                           "historical_copy_sha256": approved[name][0],
                           "qualification": "Historical source remains bound to exact baseline; current source requires fresh exact-checker 61-contract replay"})
    return {"frozen": frozen, "historical": old, "verified_frozen_artifact_hashes": verified,
            "omitted_commercial_image": omitted, "current_source_hashes": current,
            "source_exceptions": exceptions}


def redirected_checker_ast(source, filename):
    """Change exactly ROOT / <old output literal> in its write_text call."""
    tree = ast.parse(source, filename=filename)
    constants = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value == HISTORICAL]
    require(len(constants) == 1, "Expected exactly one frozen output-path literal")
    writes = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "write_text"):
            continue
        target = node.func.value
        if (isinstance(target, ast.BinOp) and isinstance(target.op, ast.Div)
                and isinstance(target.left, ast.Name) and target.left.id == "ROOT"
                and target.right is constants[0]):
            writes.append(node)
    require(len(writes) == 1, "Frozen receipt literal is not the expected sole ROOT/write_text target")
    original_dump = ast.dump(tree, include_attributes=False)
    constants[0].value = CURRENT_RECEIPT
    # Reversing that sole literal must recover the entire original AST.
    transformed_dump = ast.dump(tree, include_attributes=False)
    constants[0].value = HISTORICAL
    require(ast.dump(tree, include_attributes=False) == original_dump, "AST changed beyond output literal")
    constants[0].value = CURRENT_RECEIPT
    return tree, {"constant_replacements": 1, "old_output": HISTORICAL,
                  "new_output": CURRENT_RECEIPT, "original_ast_sha256": sha256(original_dump.encode()).hexdigest(),
                  "redirected_ast_sha256": sha256(transformed_dump.encode()).hexdigest()}


def validate_current_recheck(context, root=ROOT):
    summary = load_json(RECHECK_RECEIPT, root)
    current = load_json(CURRENT_RECEIPT, root)
    require(summary.get("passed") is True, "Fresh legacy84 recheck did not pass")
    require(summary["wrapper_sha256"] == file_hash("scripts/recheck_legacy84.py", root), "Recheck wrapper changed since execution")
    require(summary["frozen_verification_sha256"] == FROZEN_SHA and summary["original_checker_sha256"] == CHECKER_SHA,
            "Fresh recheck is not bound to frozen original checker")
    require(summary["current_receipt_sha256"] == file_hash(CURRENT_RECEIPT, root), "Fresh current receipt changed")
    require(summary["current_source_hashes"] == context["current_source_hashes"] == current["source_hashes"],
            "Fresh 61-contract source/fixture hashes do not match current files")
    require(summary["historical_source_exceptions"] == context["source_exceptions"], "Source-version qualification changed")
    require(current["checks_passed"] == len(current["checks"]) == 61, "Fresh checker did not execute all 61 contracts")
    require(current["checks"] == context["historical"]["checks"], "Fresh contract identity/order differs from frozen checker")
    require(current["isolated_replays_in_this_check"] == 1 and current["completed_games"] == current["new_games_from_replay"] == 0,
            "Fresh recheck scope changed")
    trim = lambda value: {k: v for k, v in value.items() if k not in {"checked_utc", "source_hashes"}}
    require(trim(current) == trim(context["historical"]), "Fresh 61-contract outcome differs from frozen actual84 result")
    require(summary["protected_files_unchanged"] is True, "Fresh recheck did not preserve historical/live files")
    return summary


def main():
    require(sys.flags.optimize == 0, "Run the exact 61 assertions without Python optimization")
    context = verify_historical_review()
    source = (ROOT / CHECKER).read_text()
    tree, transform = redirected_checker_ast(source, str(ROOT / CHECKER))
    protected = set(context["verified_frozen_artifact_hashes"]) | set(context["current_source_hashes"])
    protected.update({FROZEN, BASELINE_NAVAL, BASELINE_RUN_OPERATOR, "scripts/recheck_legacy84.py"})
    protected.update(name for name in ("evidence/pass13/operator_pilot/private_state.json",
                                      "evidence/pass13/operator_pilot/journal.json") if (ROOT / name).exists())
    hashes_before = {name: file_hash(name) for name in sorted(protected)}
    (ROOT / CURRENT_RECEIPT).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / CURRENT_RECEIPT).unlink(missing_ok=True)
    (ROOT / RECHECK_RECEIPT).unlink(missing_ok=True)
    captured = io.StringIO()
    try:
        # __file__ remains the original checker, preserving its exact ROOT.
        namespace = {"__file__": str(ROOT / CHECKER), "__name__": "_legacy84_frozen_recheck_"}
        with redirect_stdout(captured), redirect_stderr(captured):
            exec(compile(tree, str(ROOT / CHECKER), "exec", optimize=0), namespace)
            require(namespace["ROOT"] == ROOT, "Original checker ROOT changed")
            namespace["main"]()
    except BaseException:
        (ROOT / RUN_OUTPUT).write_text(captured.getvalue() + traceback.format_exc())
        raise
    finally:
        require({name: file_hash(name) for name in hashes_before} == hashes_before,
                "Original checker mutated a protected frozen/source/live input")
    (ROOT / RUN_OUTPUT).write_text(captured.getvalue())
    current = load_json(CURRENT_RECEIPT)
    summary = {"schema": 1, "checked_utc": datetime.now(timezone.utc).isoformat(), "passed": True,
               "status": "exact_frozen_actual84_checker_reexecuted_on_current_source",
               "original_checker": CHECKER, "original_checker_sha256": CHECKER_SHA,
               "frozen_verification_sha256": FROZEN_SHA, "historical_receipt_sha256": HISTORICAL_SHA,
               "wrapper_sha256": file_hash("scripts/recheck_legacy84.py"), "AST_redirect": transform,
               "current_receipt": CURRENT_RECEIPT, "current_receipt_sha256": file_hash(CURRENT_RECEIPT),
               "current_source_hashes": context["current_source_hashes"],
               "historical_source_exceptions": context["source_exceptions"],
               "verified_frozen_artifact_hashes": context["verified_frozen_artifact_hashes"],
               "omitted_commercial_image": context["omitted_commercial_image"],
               "protected_files_unchanged": True, "protected_file_sha256": hashes_before,
               "checks_passed": current["checks_passed"], "isolated_recorded_replays_this_run": 1,
               "completed_games": 0, "new_games_from_replay": 0,
               "scope": "Same historical card84/record24 assertions and clone replay; historical receipt remains bound to saved old sources, fresh receipt qualifies exact naval and reporting-only operator-runner versions. No new game or strength sample."}
    (ROOT / RECHECK_RECEIPT).write_text(json.dumps(summary, indent=2) + "\n")
    try:
        validate_current_recheck(context)
    except BaseException:
        summary["passed"] = False
        (ROOT / RECHECK_RECEIPT).write_text(json.dumps(summary, indent=2) + "\n")
        raise
    print(json.dumps({"passed": True, "checks_passed": 61, "exact_isolated_replay": True,
                      "historical_source_exceptions": len(context["source_exceptions"]),
                      "completed_games": 0, "new_games_from_replay": 0}))


if __name__ == "__main__":
    main()
