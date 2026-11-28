"""Reproduce a controlled #93 operator witness; no saved-game input."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.simulation.test_strategy_board_naval import fixture, proposal, set_dice


def digest(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


state, services = fixture(enemy_hand=(112,), own_extra=(15,))
state.objectives["USA"] = {"target": "Fort Fisher", "plays_remaining": 2}
state.objectives["CSA"] = {"target": "Washington, DC", "plays_remaining": 2}
expected_rng = set_dice(state, (1, 1))
before = {"hash": state.canonical_hash(), "infantry": state.total_infantry("USA"),
          "pc": {n: s.pc for n, s in state.spaces.items()}, "sw": deepcopy(state.sw)}
receipt = services.execute(proposal())
battle = receipt.details["entries"][0]["details"]
print(json.dumps({
    "scope": "Controlled new-state fixture, not a pilot state or future-RNG sample",
    "source_face": {"path": "tmp/pass22_USA009_naval_audit/093.png",
        "sha256": digest("tmp/pass22_USA009_naval_audit/093.png"),
        "printed_permission": "Union naval move up to three SP plus one general; 2 OC; no star or admiral bonus"},
    "production_before_sha256": digest("evidence/pass23/naval93_actions_before.py"),
    "production_after_sha256": digest("src/simulation/naval_actions.py"),
    "new_tests_sha256": digest("tests/simulation/test_strategy_board_naval.py"),
    "before_hash": before["hash"], "after_hash": state.canonical_hash(),
    "operator_path": "RulesServices.execute(ActionProposal(kind='naval', card=93, use='EC'))",
    "formation": receipt.details["plan"],
    "battle_inputs": battle["inputs"], "drm": battle["drm"],
    "battle_rolls": battle["rolls"], "casualties": battle["casualties"],
    "endpoint": receipt.details["endpoint"],
    "washington_infantry": state.spaces["Washington, DC"].infantry["USA"],
    "fisher_infantry": state.spaces["Fort Fisher"].infantry["USA"],
    "usa_infantry_before": before["infantry"],
    "usa_infantry_after": state.total_infantry("USA"),
    "pc_unchanged": before["pc"] == {n: s.pc for n, s in state.spaces.items()},
    "sw_unchanged": before["sw"] == state.sw,
    "exact_two_battle_dice_consumed": state.dice_rng_state == expected_rng,
    "responses": receipt.details["responses"],
    "discard": state.deck.discard, "removed": state.deck.removed,
    "hands": state.hands, "normal_round": state.normal_round,
    "strategy_round": state.strategy_round, "objectives": state.objectives,
}, indent=2, sort_keys=True))
