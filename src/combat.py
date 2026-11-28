"""Conditional For the People battle prospects, not a complete game engine.

The caller supplies the *final* DRMs after all legal command, cavalry,
interception, force ratio, supply, elite and amphibious calculations.  This
module applies the 2024 CRT and its immediate survivor/occupation exceptions.
It does not establish whether an attack or a DRM is legal.  Retreat paths,
retreat losses, surrender, leader casualties, elite losses, SW and movement
points are outside the model.  ``may_continue`` means only that the battle
outcome permits further Army/Corps movement before those other checks.

Rules: GMT 2024 5.72-5.73, 6.42, 6.81, 7.31-7.34, 7.81, 7.10 and 18.
Source: https://gmtwebsiteassets.s3.us-west-2.amazonaws.com/nnfp/
        FTP_RULES_2024-FINAL-web.pdf
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import product
from pathlib import Path
import argparse
import hashlib
import json

MODEL_VERSION = "0.1.0"
SCOPE = (
    "Conditional one-battle CRT prospects with immediate SP/occupation "
    "exceptions; not a legal-action generator or full battle/game engine. "
    "All survivors are before retreat and leader-casualty effects."
)
OMISSIONS = [
    "legality of the attack, participating force, route or final DRMs",
    "interception, retreat before battle and event-card effects before rolls",
    "retreat destination, extra retreat losses and surrender",
    "general casualties, including a killed Army commander stopping movement",
    "elite-unit removal, cavalry/general identity and Army organizational effects",
    "Strategic Will, PC placement, Emancipation qualification and campaign timing",
    "remaining movement allowance and other permissions to continue movement",
    "events changing resolution beyond the supplied final DRMs",
]
INTERPRETATION = {
    "land_fort_mutual_elimination": (
        "Default fort_survives profile extends the surviving zero-SP fort "
        "principle from glossary/6.81 and the explicit amphibious cases in 18 "
        "to land battles. This is a documented inference, not a designer ruling. "
        "The alternate mutual_rescue profile permits sensitivity checks. "
        "Naval fort cases follow the explicit section18 result in both profiles."
    )
}

# Columns read independently from rendered GMT 2024 page 34.  A side's roll
# causes casualties to the OTHER side.  Stars occur in the defender-loss column.
# Index is the modified die result minus one, with results >= 10 using row 10.
CRT = {
    "small": {
        "attacker_losses": (0, 1, 1, 1, 1, 1, 1, 1, 1, 2),
        "defender_losses": (0, 0, 0, 1, 1, 1, 1, 1, 1, 1),
    },
    "medium": {
        "attacker_losses": (1, 1, 1, 1, 1, 1, 2, 3, 3, 3),
        "defender_losses": (0, 1, 1, 1, 1, 2, 2, 2, 2, 3),
    },
    "large": {
        "attacker_losses": (1, 2, 3, 3, 3, 4, 4, 4, 5, 6),
        "defender_losses": (1, 2, 2, 3, 3, 3, 4, 4, 5, 5),
    },
}


class UnsupportedEncounter(ValueError):
    """The encounter must be resolved without this CRT forecast."""


def _integer(value: int, name: str, minimum: int = 0) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


@dataclass(frozen=True)
class Battle:
    attacker_sp: int
    defender_sp: int
    attacker_drm: int
    defender_drm: int
    resource_or_capital: bool = False
    defender_fort: bool = False
    defender_general: bool = False
    naval: bool = False
    attacker_force: str = "army"
    land_fort_mutual_elimination_profile: str = "fort_survives"

    def __post_init__(self) -> None:
        _integer(self.attacker_sp, "attacker_sp", 1)
        _integer(self.defender_sp, "defender_sp")
        _integer(self.attacker_drm, "attacker_drm")
        _integer(self.defender_drm, "defender_drm")
        for field in ("resource_or_capital", "defender_fort", "defender_general", "naval"):
            if not isinstance(getattr(self, field), bool):
                raise ValueError(f"{field} must be boolean")
        if self.attacker_force not in {"army", "corps", "division", "cavalry"}:
            raise ValueError("attacker_force must be army, corps, division or cavalry")
        if self.land_fort_mutual_elimination_profile not in {"fort_survives", "mutual_rescue"}:
            raise ValueError("land_fort_mutual_elimination_profile must be fort_survives or mutual_rescue")
        if self.defender_sp == 0 and not self.defender_fort:
            raise UnsupportedEncounter("No defending SP or fort: this is not a CRT battle")
        if not self.naval:
            if self.defender_sp == 0:
                raise UnsupportedEncounter("Ungarrisoned fort entered by land: apply 5.72/6.81 without a CRT battle")
            if not self.defender_fort and (
                self.attacker_sp >= 10 * self.defender_sp
                or self.defender_sp >= 10 * self.attacker_sp
            ):
                raise UnsupportedEncounter("10:1 no-fort land encounter: apply overrun rule 5.72 without a CRT battle")

    @property
    def size(self) -> str:
        total = self.attacker_sp + self.defender_sp
        return "small" if total <= 5 else "medium" if total <= 19 else "large"


def resolve_roll(battle: Battle, attacker_die: int, defender_die: int) -> dict:
    """Resolve one pair of dice, keeping winner and occupation separate.

    The SP survivors are after the CRT and 7.34, BEFORE retreat losses or
    leader casualties.  A fort's surviving zero-SP force prevents the mutual
    elimination rescue (the garrisoned as well as ungarrisoned cases in 18).
    """
    for name, die in (("attacker_die", attacker_die), ("defender_die", defender_die)):
        _integer(die, name, 1)
        if die > 6:
            raise ValueError(f"{name} must be <= 6")
    a_modified = attacker_die + battle.attacker_drm
    d_modified = defender_die + battle.defender_drm
    a_row = min(10, a_modified) - 1
    d_row = min(10, d_modified) - 1
    rows = CRT[battle.size]
    raw_against_a = rows["attacker_losses"][d_row]
    raw_against_d = rows["defender_losses"][a_row]
    star_printed = a_modified >= 7
    star_effective = star_printed and not battle.resource_or_capital

    # 7.81: cap losses actually taken by each force, and damage inflicted at
    # twice the force inflicting it.  A zero-SP fort can still inflict one SP.
    a_losses = min(battle.attacker_sp, raw_against_a,
                   2 * battle.defender_sp if battle.defender_sp else 1)
    d_losses = min(battle.defender_sp, raw_against_d, 2 * battle.attacker_sp)
    a_survive = battle.attacker_sp - a_losses
    d_survive = battle.defender_sp - d_losses

    # 7.32 compares CRT results, not these actual capped casualties.
    if raw_against_d > raw_against_a:
        winner = "attacker"
    elif raw_against_d < raw_against_a:
        winner = "defender"
    elif star_effective:
        winner = "attacker"
    elif battle.defender_sp == 0 and a_survive > 0:
        winner = "attacker"  # 6.81: ungarrisoned fort loses ties to survivors.
    else:
        winner = "defender"

    mutual_rescue = False
    fort_blocks_rescue = battle.defender_fort and (
        battle.naval or battle.land_fort_mutual_elimination_profile == "fort_survives"
    )
    if a_survive == 0 and d_survive == 0 and not fort_blocks_rescue:
        # 7.34. A fort is a remaining zero-SP force, so it is deliberately
        # excluded, as demonstrated by both fort cases in section 18.
        mutual_rescue = True
        if raw_against_a == raw_against_d and not star_effective:
            a_survive = d_survive = 1
        elif winner == "attacker":
            a_survive = 1
        else:
            d_survive = 1

    may_continue = False
    if winner == "attacker":
        occupant = "attacker" if a_survive > 0 else "defender"
        if occupant == "attacker":
            may_continue = battle.attacker_sp >= 2 * battle.defender_sp
    elif d_survive > 0 or battle.defender_fort:
        occupant = "defender"
    elif battle.naval:
        # 6.42 supersedes the empty-defender exception of 7.33.
        occupant = "none"
    else:
        occupant = "attacker" if a_survive > 0 else "none"
        may_continue = (
            occupant == "attacker"
            and not battle.defender_general
            and battle.attacker_sp > 2 * battle.defender_sp
        )
    may_continue = (
        may_continue
        and not battle.naval
        and battle.attacker_force in {"army", "corps"}
    )
    return {
        "attacker_die": attacker_die,
        "defender_die": defender_die,
        "attacker_modified": a_modified,
        "defender_modified": d_modified,
        "raw_crt_against_attacker": raw_against_a,
        "raw_crt_against_defender": raw_against_d,
        "asterisk_printed": star_printed,
        "asterisk_effective": star_effective,
        "battle_winner": winner,
        "attacker_sp_before_retreat": a_survive,
        "defender_sp_before_retreat": d_survive,
        "occupation": occupant,
        "may_continue_before_other_checks": may_continue,
        "mutual_elimination_rescue": mutual_rescue,
        "possible_general_casualty_window": a_modified >= 10 or d_modified >= 10,
    }


def forecast(battle: Battle, *, include_rolls: bool = True) -> dict:
    """Enumerate all 36 equally likely independent d6 pairs exactly."""
    rolls = [resolve_roll(battle, a, d) for a, d in product(range(1, 7), repeat=2)]
    counts = Counter(
        {
            "battle_win_pairs": sum(r["battle_winner"] == "attacker" for r in rolls),
            "capture_pairs": sum(r["occupation"] == "attacker" for r in rolls),
            "attacker_alive_pairs": sum(r["attacker_sp_before_retreat"] > 0 for r in rolls),
            "defender_alive_pairs": sum(r["defender_sp_before_retreat"] > 0 for r in rolls),
            "attacker_continuation_pairs": sum(r["may_continue_before_other_checks"] for r in rolls),
            "mutual_rescue_pairs": sum(r["mutual_elimination_rescue"] for r in rolls),
            "general_casualty_window_pairs": sum(r["possible_general_casualty_window"] for r in rolls),
        }
    )
    result = {
        "model_version": MODEL_VERSION,
        "scope": SCOPE,
        "inputs": asdict(battle),
        "battle_size": battle.size,
        "die_pairs": 36,
        **counts,
        "battle_win_fraction": str(Fraction(counts["battle_win_pairs"], 36)),
        "capture_fraction": str(Fraction(counts["capture_pairs"], 36)),
        "mean_attacker_sp_loss_before_retreat": str(Fraction(sum(
            battle.attacker_sp - r["attacker_sp_before_retreat"] for r in rolls), 36)),
        "mean_defender_sp_loss_before_retreat": str(Fraction(sum(
            battle.defender_sp - r["defender_sp_before_retreat"] for r in rolls), 36)),
        "omissions": OMISSIONS,
        "interpretation": INTERPRETATION,
    }
    if include_rolls:
        result["rolls"] = rolls
    return result


def raw_winner_tables() -> dict:
    """Return six 10x10 printed-result tables, entries attacker wins / 36.

    Rows are final attacker DRM 0..9; columns final defender DRM 0..9.
    These are *battle winner*, not a substitute for survival/occupation checks.
    Finals >= 9 share row/column 9 because all modified dice are >= 10.
    """
    examples = {"small": (3, 2), "medium": (6, 6), "large": (10, 10)}
    tables = {}
    for size, (a_sp, d_sp) in examples.items():
        for protected in (False, True):
            name = f"{size}_{'resource_capital' if protected else 'other_space'}"
            tables[name] = [
                [forecast(Battle(a_sp, d_sp, a, d, resource_or_capital=protected),
                          include_rolls=False)["battle_win_pairs"]
                 for d in range(10)]
                for a in range(10)
            ]
    return {
        "model_version": MODEL_VERSION,
        "scope": "Raw battle-winner tables only; inspect survivors/occupation separately",
        "row_axis": "final attacker DRM 0..9 (use 9 for higher values)",
        "column_axis": "final defender DRM 0..9 (use 9 for higher values)",
        "entry": "attacker battle wins out of 36 die pairs",
        "tables": tables,
    }


def examples() -> list[dict]:
    cases = [
        ("2_to_1_ratio_no_drm_edge", Battle(6, 3, 0, 0)),
        ("same_forces_attacker_drm_edge", Battle(6, 3, 4, 0)),
        ("same_forces_defender_drm_edge", Battle(6, 3, 0, 4)),
        ("raw_star_in_ordinary_space", Battle(3, 6, 2, 3)),
        ("resource_cancels_star", Battle(3, 6, 2, 3, resource_or_capital=True)),
        ("resource_land_capture_despite_low_raw_wins", Battle(2, 1, 3, 0, resource_or_capital=True)),
        ("one_sp_ungarrisoned_fort_assault", Battle(1, 0, 4, 2, defender_fort=True, naval=True)),
        ("two_sp_ungarrisoned_fort_assault", Battle(2, 0, 4, 2, defender_fort=True, naval=True)),
        ("one_sp_garrison_fort_assault", Battle(1, 1, 4, 0, defender_fort=True, naval=True)),
        ("naval_defender_dies_but_attacker_loses", Battle(3, 1, 0, 0, naval=True)),
        ("land_defender_dies_but_attacker_loses", Battle(3, 1, 0, 0)),
        ("large_equal_forces", Battle(12, 12, 4, 8)),
    ]
    return [{"name": name, **forecast(battle)} for name, battle in cases]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write reproducible example evidence JSON")
    parser.add_argument("--table-output", type=Path, help="Write raw winner tables JSON")
    args = parser.parse_args()
    payload = {"model_version": MODEL_VERSION, "scope": SCOPE, "cases": examples()}
    payload["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        print(json.dumps({"output": str(args.output), "cases": len(payload["cases"]),
                          "die_pairs": 36 * len(payload["cases"]), "scope": SCOPE}))
    else:
        print(json.dumps(payload, indent=2, sort_keys=True))
    if args.table_output:
        args.table_output.parent.mkdir(parents=True, exist_ok=True)
        args.table_output.write_text(json.dumps(raw_winner_tables(), indent=2, sort_keys=True) + "\n")
        print(json.dumps({"table_output": str(args.table_output), "tables": 6, "entries": 600}))


if __name__ == "__main__":
    main()
