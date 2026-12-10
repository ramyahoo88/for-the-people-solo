"""Serializable physical-game state for the new simulation effort.

This module does not generate legal movement, resolve events or adjudicate a
campaign.  It preserves actual card/piece identity and hidden-information
boundaries so missing game systems cannot quietly become bonus resources.

Source baseline: GMT 2024 sections 2, 3.2, 4.2-4.4 and 10.6.  Map/component
metadata comes from the supplied 2014-art module; graph equivalence and all
current physical component faces remain separate validation gates.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import asdict, dataclass, field, fields
from hashlib import sha256
import json
from pathlib import Path
import pickle
import random
from typing import Any, ClassVar

ROOT = Path(__file__).resolve().parents[2]
SIDES = ("USA", "CSA")


class RulesBlocked(RuntimeError):
    """A required rule/choice is unsupported or not yet certified."""

    def __init__(self, message: str, *, subsystem: str = "unspecified", details=None):
        super().__init__(message)
        self.subsystem = subsystem
        self.details = details or {}

    def to_dict(self):
        return {"message": str(self), "subsystem": self.subsystem, "details": self.details}


def _plain(obj):
    """json.dumps default: a dataclass becomes its field dict (as asdict would)."""
    if hasattr(obj, '__dataclass_fields__'):
        return {f.name: getattr(obj, f.name) for f in fields(obj)}
    raise TypeError(f'Object of type {type(obj).__name__} is not JSON serializable')


def copy_context(context):
    """Copy an operation context: data deep, callables (live rule services) shared.

    Deep-copying a bound method would copy its whole service object and the
    game state behind it, which is slow and gives the copy a stale state.
    """
    return {k: (v if callable(v) else deepcopy(v)) for k, v in (context or {}).items()}


def _copy_fields(obj):
    """A deep copy of a dataclass's fields only (never patched instance attributes)."""
    return pickle.loads(pickle.dumps({f.name: getattr(obj, f.name) for f in fields(obj)},
                                     pickle.HIGHEST_PROTOCOL))


def _tuples(value):
    return tuple(_tuples(v) for v in value) if isinstance(value, (list, tuple)) else value


def _side(side):
    if side not in SIDES:
        raise ValueError("side must be USA or CSA")


def _natural(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


@dataclass
class StrategyDeck:
    """One actual 130-card deck, with disjoint hands and resolution zones.

    ``draw_pile[-1]`` is the next card.  Dealing order is declared by the driver;
    no consumer should inspect this field when choosing an action.  Empty-deck
    reshuffles use discards, never held/resolving/removed cards (3.2).
    """
    seed: int
    draw_pile: list[int] = field(default_factory=list)
    hands: dict[str, list[int]] = field(default_factory=lambda: {s: [] for s in SIDES})
    discard: list[int] = field(default_factory=list)
    removed: list[int] = field(default_factory=list)
    resolving: list[dict[str, Any]] = field(default_factory=list)
    rng_state: Any = None
    shuffle_count: int = 0
    reshuffle_before_next_turn: bool = False
    draws: int = 0

    @classmethod
    def shuffled(cls, seed: int):
        rng = random.Random(seed)
        pile = list(range(1, 131))
        rng.shuffle(pile)
        return cls(seed=seed, draw_pile=pile, rng_state=rng.getstate(), shuffle_count=1)

    def to_dict(self):
        return json.loads(json.dumps(self, default=_plain))

    @classmethod
    def from_dict(cls, raw):
        obj = cls(**deepcopy(raw))
        obj.rng_state = _tuples(obj.rng_state)
        obj.validate()
        return obj

    def validate(self):
        if set(self.hands) != set(SIDES):
            raise ValueError("Both real faction hands are required")
        zones = self.draw_pile + self.discard + self.removed
        for side in SIDES:
            zones += self.hands[side]
        zones += [entry["card"] for entry in self.resolving]
        if any(isinstance(n, bool) or not isinstance(n, int) for n in zones):
            raise ValueError("Strategy identities must be integer card numbers")
        counts = Counter(zones)
        if counts != Counter(range(1, 131)):
            raise ValueError("Each actual Strategy identity must occur exactly once across all zones")
        for entry in self.resolving:
            _side(entry["side"])
            if entry["use"] not in {"OC", "EC", "DISCARD"}:
                raise ValueError("Unknown card-use mode")
        _natural(self.draws, "draws")
        _natural(self.shuffle_count, "shuffle_count")

    def _shuffle_available(self):
        rng = random.Random()
        rng.setstate(_tuples(self.rng_state))
        self.draw_pile += self.discard
        self.discard = []
        if not self.draw_pile:
            raise RulesBlocked("No unheld Strategy cards remain to reshuffle", subsystem="strategy_deck")
        rng.shuffle(self.draw_pile)
        self.rng_state = rng.getstate()
        self.shuffle_count += 1
        self.validate()

    def prepare_next_turn(self):
        if any(self.hands.values()) or self.resolving:
            raise ValueError("End-turn reshuffle requires all actual hands and resolutions to be empty")
        if self.reshuffle_before_next_turn:
            self._shuffle_available()
            self.reshuffle_before_next_turn = False

    def draw_one(self, side: str) -> int:
        _side(side)
        if not self.draw_pile:
            self._shuffle_available()
        n = self.draw_pile.pop()
        self.hands[side].append(n)
        self.draws += 1
        self.validate()
        return n

    def reserve(self, side: str, number: int, use: str, *, kind="normal"):
        _side(side)
        if use not in {"OC", "EC", "DISCARD"}:
            raise ValueError("Unknown card use")
        if number not in self.hands[side]:
            raise ValueError("Payment must come from that faction's actual held cards")
        if use == "DISCARD" and (number in {81, 82} or (side == "USA" and number == 14)):
            raise ValueError("Official restrictions forbid this voluntary discard")
        self.hands[side].remove(number)
        self.resolving.append({"card": number, "side": side, "use": use, "kind": kind})
        self.validate()

    def finish(self, number: int, *, remove_from_game: bool = False):
        entries = [x for x in self.resolving if x["card"] == number]
        if len(entries) != 1:
            raise ValueError("Exactly one actual payment must be resolving")
        entry = entries[0]
        # Red River is a printed exception: Union required OC removes it.
        if number == 14 and entry["side"] == "USA":
            remove_from_game = True
        if number in {81, 82}:
            if entry["use"] == "EC":
                if not remove_from_game:
                    raise ValueError("Implemented Special Events are removed permanently")
            else:
                if remove_from_game:
                    raise ValueError("Unimplemented Special spent as OC/discard is not removed")
                self.reshuffle_before_next_turn = True
        elif entry["use"] != "EC" and not (number == 14 and entry["side"] == "USA"):
            if remove_from_game:
                raise ValueError("An ordinary OC/discard does not implement event removal")
        self.resolving.remove(entry)
        (self.removed if remove_from_game else self.discard).append(number)
        self.validate()

    def force_discard(self, side: str, number: int, *, special_qualified: bool | None = None):
        """Only disposition of an actually selected random/forced discard.

        A qualified Special must be resolved by its real event handler first;
        this low-level function deliberately refuses to skip those effects.
        """
        _side(side)
        if number not in self.hands[side]:
            raise ValueError("Forced discard must select an actual held card")
        if number in {81, 82}:
            if special_qualified is None:
                raise RulesBlocked("Forced Special discard needs its current condition checked", subsystem="special_event")
            if special_qualified:
                raise RulesBlocked("Qualified forced Special discard requires its event effects", subsystem="special_event")
            self.reshuffle_before_next_turn = True
        self.hands[side].remove(number)
        self.discard.append(number)
        self.validate()


@dataclass
class SpaceState:
    name: str
    state: str
    home_side: str | None
    infantry: dict[str, int] = field(default_factory=lambda: {s: 0 for s in SIDES})
    pc: str | None = None
    generals: list[str] = field(default_factory=list)
    army: str | None = None
    fort: str | None = None
    coastal_fort: bool = False
    cavalry: list[str] = field(default_factory=list)
    naval_weapons: dict[str, str] = field(default_factory=dict)
    resource_value: int | None = None
    resource_destroyed: bool = False
    metadata_source: str = "supplied module; full current-physical parity unverified"

    @property
    def control(self):
        return self.pc if self.pc is not None else self.home_side


@dataclass
class WorldState:
    seed: int
    scenario: str
    spaces: dict[str, SpaceState]
    deck: StrategyDeck
    sw: dict[str, dict[str, Any]]
    generals: dict[str, dict[str, Any]]
    armies: dict[str, dict[str, Any]] = field(default_factory=dict)
    cavalry: dict[str, dict[str, Any]] = field(default_factory=dict)
    capitals: dict[str, str | None] = field(default_factory=dict)
    turn: int = 1
    phase: str = "deal"
    current_side: str | None = None
    normal_round: dict[str, int] = field(default_factory=lambda: {s: 0 for s in SIDES})
    strategy_round: int = 0
    initiative_campaign: int | None = None
    blockade: int = 0
    amphibious: int = 0
    emancipation: bool = False
    ep_qualified_while_held: bool = False
    foreign_intervention: bool = False
    event_flags: dict[str, Any] = field(default_factory=dict)
    state_control: dict[str, str | None] = field(default_factory=dict)
    border_first_control: dict[str, str | None] = field(default_factory=lambda: {
        "Missouri": None, "Kentucky": None, "West Virginia": None})
    objectives: dict[str, dict[str, Any]] = field(default_factory=lambda: {s: {"target": None, "plays_remaining": 0} for s in SIDES})
    general_pools: dict[str, dict[str, list[str]]] = field(default_factory=lambda: {s: {"regular": [], "cavalry": []} for s in SIDES})
    blind_arrivals: list[dict[str, Any]] = field(default_factory=list)
    general_rng_state: Any = None
    dice_rng_state: Any = None
    dispatch_state: dict[str, Any] = field(default_factory=dict)
    used_strategic_infantry: dict[str, list[str]] = field(default_factory=lambda: {s: [] for s in SIDES})
    available_forts: dict[str, int] = field(default_factory=lambda: {"USA": 11, "CSA": 3})
    fort_return_track: list[dict[str, Any]] = field(default_factory=list)
    army_return_track: list[dict[str, Any]] = field(default_factory=list)
    cavalry_sp_return_track: list[dict[str, Any]] = field(default_factory=list)
    destroyed_resources: list[str] = field(default_factory=list)
    mississippi_bonus_awarded: bool = False
    red_river_pending: bool = False
    game_over: bool = False
    result: dict[str, Any] | None = None
    coverage: dict[str, Any] = field(default_factory=dict)
    logs: list[dict[str, Any]] = field(default_factory=list)
    schema: int = 1

    @property
    def board(self):
        return self.spaces

    @property
    def hands(self):
        return self.deck.hands

    @property
    def side_to_act(self):
        return self.current_side

    def to_dict(self):
        # Same JSON as asdict() then dumps, without asdict's deep recursion.
        return json.loads(json.dumps(self, default=_plain))

    @classmethod
    def from_dict(cls, raw):
        data = deepcopy(raw)
        data["spaces"] = {n: SpaceState(**s) for n, s in data["spaces"].items()}
        data["deck"] = StrategyDeck.from_dict(data["deck"])
        for name in ["general_rng_state", "dice_rng_state"]:
            data[name] = _tuples(data.get(name))
        obj = cls(**data)
        obj.validate()
        return obj

    def clone(self, *, density=True):
        # An exact deep copy of the fields (pickle is several times faster than
        # the JSON round trip and keeps every value's type); still validated.
        # density=False: a mid-battle copy, before 7.6 repairs the general limits.
        obj = object.__new__(type(self))
        obj.__dict__.update(_copy_fields(self))
        if self.__dict__.get("_in_transit"):
            obj.__dict__["_in_transit"] = deepcopy(self.__dict__["_in_transit"])
        obj.validate(density=density)
        return obj

    def replace_with(self, other):
        for name, value in _copy_fields(other).items():
            setattr(self, name, value)

    def canonical_hash(self):
        # One serialization (the same JSON text as hashing to_dict(), without
        # its dumps/loads round trip); falls back for non-string dict keys.
        try:
            text = json.dumps(self, default=_plain, sort_keys=True, separators=(",", ":"))
        except TypeError:
            text = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return sha256(text.encode()).hexdigest()

    def control_of(self, space):
        return self.spaces[space].control

    def total_infantry(self, side):
        _side(side)
        return sum(x.infantry[side] for x in self.spaces.values())

    def public_view(self, side: str):
        """Fresh policy input, excluding future randomness and hidden identities."""
        _side(side)
        enemy = "CSA" if side == "USA" else "USA"
        visible_generals = {n: deepcopy(g) for n, g in self.generals.items()
                            if g.get("status") not in {"future", "eligible", "face_down"}}
        visible_cavalry = {n: deepcopy(unit) for n, unit in self.cavalry.items()
                           if unit.get("general", n) in visible_generals}
        board = {}
        for n, s in self.spaces.items():
            row = asdict(s)
            row["generals"] = [g for g in s.generals if g in visible_generals]
            row["unrevealed_general_count"] = len(s.generals) - len(row["generals"])
            row["cavalry"] = [name for name in s.cavalry if name in visible_cavalry]
            board[n] = row
        public_arrivals = [{k: deepcopy(v) for k, v in a.items()
                            if k in {"side", "pool", "space", "slot", "ordinal", "first_for_leaderless_army"}}
                           for a in self.blind_arrivals]
        visible_armies = deepcopy(self.armies)
        for army in visible_armies.values():
            if army.get("commander") not in visible_generals:
                army["commander"] = None
            army["subordinates"] = [g for g in army.get("subordinates", []) if g in visible_generals]
            army["cavalry"] = [g for g in army.get("cavalry", []) if g in visible_cavalry]
        return {
            "schema": self.schema, "scenario": self.scenario, "turn": self.turn,
            "phase": self.phase, "current_side": self.current_side,
            "normal_round": deepcopy(self.normal_round), "strategy_round": self.strategy_round,
            "spaces": board, "sw": deepcopy(self.sw), "generals": visible_generals,
            "armies": visible_armies, "cavalry": visible_cavalry,
            "capitals": deepcopy(self.capitals), "blockade": self.blockade,
            "amphibious": self.amphibious, "emancipation": self.emancipation,
            "foreign_intervention": self.foreign_intervention,
            "event_flags": deepcopy(self.event_flags),
            "own_special_eligibility": {
                "81": 81 in self.hands[side] and self.ep_qualified_while_held,
                "82": 82 in self.hands[side] and self.sw["CSA"]["value"] >= 110 and not self.foreign_intervention,
            },
            "state_control": deepcopy(self.state_control), "border_first_control": deepcopy(self.border_first_control),
            "objectives": {side: deepcopy(self.objectives[side])},
            "own_hand": self.hands[side][:], "opponent_card_count": len(self.hands[enemy]),
            "strategy_draw_count": len(self.deck.draw_pile),
            "strategy_discard": self.deck.discard[:], "strategy_removed": self.deck.removed[:],
            "resolving_cards": deepcopy(self.deck.resolving),
            "general_pool_counts": {s: {kind: len(pool) for kind, pool in pools.items()}
                                    for s, pools in self.general_pools.items()},
            "blind_arrivals": public_arrivals, "available_forts": deepcopy(self.available_forts),
            "fort_return_track": deepcopy(self.fort_return_track),
            "army_return_track": deepcopy(self.army_return_track),
            "cavalry_sp_return_track": deepcopy(self.cavalry_sp_return_track),
            "destroyed_resources": self.destroyed_resources[:],
            "mississippi_bonus_awarded": self.mississippi_bonus_awarded,
            "game_over": self.game_over, "result": deepcopy(self.result),
        }

    def validate_terminal(self):
        """Validate a terminal claim from the implemented source predicates only.

        This does not establish a complete preceding game. Unsupported terminal
        rules and the1861 simultaneous-condition ambiguity block explicitly.
        """
        if not self.game_over:
            if self.result is not None or self.phase == "game_over":
                raise ValueError("Terminal result/phase requires the terminal flag")
            return
        if not isinstance(self.result, dict):
            raise ValueError("A terminal flag requires a structured actual result")
        result = self.result
        if result.get("winner") not in {"USA", "CSA", "DRAW"} or not all(result.get(k) for k in ["rule", "checkpoint", "reason"]):
            raise ValueError("Terminal result requires winner,rule,checkpoint and reason")
        rule, checkpoint, winner = result["rule"], result["checkpoint"], result["winner"]
        if rule == "13.2":
            if self.scenario != "1861" or self.turn != 3 or checkpoint != "turn_end" or self.phase not in {"turn_end", "game_over"}:
                raise ValueError("1861 final result is only at the end of Fall1861")
            usa = all(self.state_control.get(k) == "USA" for k in ["Missouri", "Kentucky", "West Virginia"]) or self.sw["CSA"]["value"] < 80
            csa = all(self.state_control.get(k) == "CSA" for k in ["Missouri", "Kentucky"]) or self.sw["USA"]["value"] < 85
            if usa and csa:
                raise RulesBlocked("1861 simultaneous victory conditions need an authoritative ruling", subsystem="victory")
            expected = "USA" if usa else "CSA" if csa else "DRAW"
            if winner != expected:
                raise ValueError("Terminal result disagrees with actual13.2 conditions")
        elif rule == "17.21":
            if self.scenario != "campaign":
                raise RulesBlocked("Campaign automatic-victory applicability to a short scenario is not silently inferred", subsystem="victory")
            allowed = {"after_effect", "capital_relocation", "political_pc", "political_state", "political_weariness", "turn_end", "reinforcement_A_CSA"}
            if checkpoint not in allowed:
                raise ValueError("Invalid17.21 victory checkpoint")
            if self.phase != "game_over":
                actual = "after_effect" if self.phase == "strategy" else self.phase
                if actual != checkpoint:
                    raise ValueError("Terminal checkpoint does not match the actual completed rule step")
            usa = self.sw["CSA"]["value"] <= 0
            csa = checkpoint == "turn_end" and ((self.turn == 12 and self.sw["USA"]["value"] < 50) or
                                               self.sw["CSA"]["value"] > 2 * self.sw["USA"]["value"])
            expected = "USA" if usa else "CSA" if csa else None
            if winner != expected:
                raise ValueError("Terminal result disagrees with actual17.21 thresholds/checkpoint")
        elif rule == "17.3":
            if self.scenario != "campaign" or self.turn != 13 or checkpoint != "turn_end":
                raise ValueError("17.3 final result is only at the end of Spring1865")
            from .administration import campaign_final_counts
            from .victory import campaign_final
            expected = campaign_final(**campaign_final_counts(self), union_sw=self.sw["USA"]["value"],
                                      confederate_sw=self.sw["CSA"]["value"]).winner
            if winner != expected:
                raise ValueError("Terminal result disagrees with actual17.3 state counts")
        elif rule == "17.22":
            if self.scenario != "campaign" or winner != "USA":
                raise ValueError("17.22 is a Union Campaign victory")
            if any(x.resource_value and not x.resource_destroyed for x in self.spaces.values()):
                raise ValueError("17.22 needs every Confederate resource space destroyed")
        else:
            raise RulesBlocked("Terminal rule has no implemented adjudicator", subsystem="victory", details={"rule": rule})

    def validate(self, *, in_transit=None, density=True):
        """``in_transit``: a moving force standing in a space mid-move
        ({'space', 'generals', 'sp', 'army'}). Its pieces do not count toward
        the stationary 5.29/5.34 general limits of the space it passes through;
        the movement handler checks the moving formation itself."""
        self.deck.validate()
        self.validate_terminal()
        # A movement handler marks its force mid-move on the live work state
        # (an instance attribute, never a saved field or part of the hash).
        in_transit = in_transit or self.__dict__.get("_in_transit")
        transit_space = transit_generals = None
        transit_sp, transit_army = 0, None
        if in_transit and in_transit.get("space") in self.spaces and \
                set(in_transit.get("generals", ())) <= set(self.spaces[in_transit["space"]].generals):
            # (A stale mark, whose force has since left the space, is ignored.)
            transit_space = in_transit["space"]
            transit_generals = set(in_transit.get("generals", ()))
            here = self.spaces[transit_space]
            side_sp = {s: here.infantry[s] + sum(self.cavalry[c]["sp"] for c in here.cavalry
                                                 if self.cavalry.get(c, {}).get("side") == s) for s in SIDES}
            mover = self.generals[next(iter(transit_generals))]["side"] if transit_generals else None
            transit_sp = min(int(in_transit.get("sp", 0)), side_sp[mover] if mover else max(side_sp.values()))
            transit_army = in_transit.get("army")
        if self.scenario not in {"1861", "campaign"}:
            raise ValueError("Only the declared1861/Campaign initial setup is represented")
        if set(self.sw) != set(SIDES) or set(self.capitals) != set(SIDES):
            raise ValueError("Both factions' actual SW/capitals are required")
        if not 1 <= self.turn <= 13:
            raise ValueError("Game turn must be1..13")
        if self.current_side is not None:
            _side(self.current_side)
        borders = {"Missouri", "Kentucky", "West Virginia"}
        if set(self.border_first_control) != borders or any(v not in {None, *SIDES} for v in self.border_first_control.values()):
            raise ValueError("All three Border States require explicit first-control history")
        for border, first in self.border_first_control.items():
            current = self.state_control.get(border)
            if current not in {None, *SIDES}:
                raise ValueError("Unknown Border State control")
            if current is not None and first is None:
                raise RulesBlocked("Controlled Border State has unknown first-control history; do not infer it from the current winner", subsystem="save_migration", details={"state": border})
            if first is not None and current is None:
                raise ValueError("A controlled Border State cannot return to uncontrolled")
            if first == "USA" and current != "USA":
                raise ValueError("A Union-first Border State remains permanentlyUnion controlled")
        for side in SIDES:
            value = self.sw[side]
            if isinstance(value["value"], bool) or not isinstance(value["value"], int) or value["direction"] not in {"+", "-"}:
                raise ValueError("SW needs integer value and actual direction; negative values are not clamped")
            if self.capitals[side] is not None and self.capitals[side] not in self.spaces:
                raise ValueError("Capital references a missing physical space")
        for name, s in self.spaces.items():
            if s.name != name or s.pc not in {None, *SIDES} or s.fort not in {None, *SIDES}:
                raise ValueError("Bad space identity/control/fort owner")
            if set(s.infantry) != set(SIDES):
                raise ValueError("Each space records both factions' infantry")
            for side in SIDES:
                _natural(s.infantry[side], "infantry")
            if s.infantry["USA"] and s.infantry["CSA"]:
                raise ValueError("A stable state cannot contain opposing infantry in one space")
            if len(set(s.generals)) != len(s.generals) or any(g not in self.generals for g in s.generals):
                raise ValueError("General placement references invalid/duplicate identity")
            if s.army is not None and s.army not in self.armies:
                raise ValueError("Space references an absent Army")
        placements = [g for s in self.spaces.values() for g in s.generals]
        if len(placements) != len(set(placements)):
            raise ValueError("One real general cannot be in two places")
        for name, general in self.generals.items():
            if general.get("status") in {"map", "face_down"}:
                location = general.get("space")
                if location not in self.spaces or name not in self.spaces[location].generals:
                    raise ValueError("Mapped/face-down general must have one matching physical location")
            elif general.get("space") is not None or name in placements:
                raise ValueError("An undeployed general cannot occupy a map space")
        cavalry_placements = [name for space in self.spaces.values() for name in space.cavalry]
        if len(cavalry_placements) != len(set(cavalry_placements)) or set(cavalry_placements) != set(self.cavalry):
            raise ValueError("Each actual cavalry brigade needs exactly one physical location")
        for name, unit in self.cavalry.items():
            if unit.get("side") not in SIDES or unit.get("space") not in self.spaces or unit.get("sp") != 1:
                raise ValueError("Selected core profile cavalry is one actualSP with a real faction/location")
            location = self.spaces[unit["space"]]
            if name not in location.cavalry or unit.get("general", name) not in location.generals:
                raise ValueError("Cavalry brigade/general links must agree with the physical space")
        army_placements = [space.army for space in self.spaces.values() if space.army is not None]
        # 5.24: an Army moving through another friendly Army's space carries its
        # marker with it ('transit_with') until it leaves or the two merge.
        transit = {n: a for n, a in self.armies.items() if a.get("transit_with")}
        if len(army_placements) != len(set(army_placements)) or set(army_placements) != set(self.armies) - set(transit):
            raise ValueError("Each actual Army marker needs exactly one physical location")
        for name, army in transit.items():
            host = self.armies.get(army["transit_with"])
            if host is None or host.get("side") != army.get("side") or host.get("space") != army.get("space") \
                    or self.spaces[army["space"]].army != army["transit_with"]:
                raise ValueError("An Army in transit must share its friendly host Army's space")
        returning_armies = [entry.get("name") for entry in self.army_return_track]
        if len(returning_armies) != len(set(returning_armies)) or set(returning_armies).intersection(self.armies):
            raise ValueError("An Army marker cannot be both mapped and awaiting return")
        for entry in self.army_return_track:
            if not isinstance(entry.get("name"), str) or entry.get("side") not in SIDES or type(entry.get("return_turn")) is not int or entry["return_turn"] < 1:
                raise ValueError("Army return track needs identity, faction and actual return turn")
        for entry in self.cavalry_sp_return_track:
            if entry.get("side") not in SIDES or type(entry.get("return_turn")) is not int or entry["return_turn"] < 1:
                raise ValueError("Killed cavalry SP return needs faction and actual return turn")
        for name, army in self.armies.items():
            side, location = army.get("side"), army.get("space")
            if side not in SIDES or location not in self.spaces or \
                    self.spaces[location].army not in (name, army.get("transit_with") or name):
                raise ValueError("Army ownership/location must agree in both directions")
            space = self.spaces[location]
            total_sp = space.infantry[side] + sum(self.cavalry[c]["sp"] for c in space.cavalry if self.cavalry[c]["side"] == side)
            #5.11 has no space stacking limit;5.24 permits an Army15 plus
            #excessSP in the same space. Actual moving/assigned Army cap belongs
            #to the formation/movement handler, not this aggregate location.
            if total_sp < 1:
                raise ValueError("A stable Army needs at least1 actualSP; zero-SP Army elimination cannot be skipped")
            count = len(space.generals)
            if location == transit_space:
                if name == transit_army or army.get("transit_with"):
                    count = 0   # the moving Army itself: its formation is checked by the mover
                else:
                    count -= len(transit_generals.intersection(space.generals))
                    total_sp -= transit_sp
            if density and count > total_sp + 3:
                raise ValueError("Army general density exceeds5.29")
            commander = army.get("commander")
            if commander is not None and (commander not in space.generals or self.generals[commander]["side"] != side or self.generals[commander]["cavalry"]):
                raise ValueError("An Army commander must be its present same-side regular general")
            for general in army.get("subordinates", []):
                if general not in space.generals or general == commander or self.generals[general]["side"] != side:
                    raise ValueError("Army subordinate must be present and distinct from its commander")
            if any(c not in space.cavalry or self.cavalry[c]["side"] != side for c in army.get("cavalry", [])):
                raise ValueError("Army cavalry must be physically present with that Army")
        for space in self.spaces.values():
            for side in SIDES:
                generals = [g for g in space.generals if self.generals[g]["side"] == side]
                enemy = "CSA" if side == "USA" else "USA"
                if generals and space.infantry[enemy]:
                    raise ValueError("A stable space cannot contain opposing generals/infantry")
                total_sp = space.infantry[side] + sum(self.cavalry[c]["sp"] for c in space.cavalry if self.cavalry[c]["side"] == side)
                if space.name == transit_space:
                    moving = [g for g in generals if g in transit_generals]
                    if moving:
                        generals = [g for g in generals if g not in transit_generals]
                        total_sp -= transit_sp
                if space.army is None and generals:
                    if density and len(generals) > total_sp + 1:
                        raise ValueError("Stationary Corps general density exceeds5.34")
                    if total_sp == 0 and not (space.fort == side or space.coastal_fort):
                        raise ValueError("An inactive general cannot be stranded withoutSP or a fort")
        for side in SIDES:
            forts = sum(s.fort == side for s in self.spaces.values())
            if forts + self.available_forts[side] + sum(x["side"] == side for x in self.fort_return_track) != {"USA": 12, "CSA": 6}[side]:
                raise ValueError("Actual fort counters must be conserved")


def new_1861_state(seed: int, scenario: str = "1861") -> WorldState:
    """Exact section2 initial pieces, with all244 supplied space identities."""
    if scenario not in {"1861", "campaign"}:
        raise ValueError("Supported initial setups are1861 andcampaign")
    metadata = json.loads((ROOT / "data/module_spaces.json").read_text())["spaces"]
    spaces = {x["name"]: SpaceState(x["name"], x["state"], x["initial_home_side"],
                                   coastal_fort=x["kind"] == "coastal_fort",
                                   resource_value=x.get("confederate_resource_value_module")) for x in metadata}
    if len(spaces) != 244:
        raise ValueError("The complete supplied space inventory is required")
    roster = json.loads((ROOT / "data/module_generals.json").read_text())
    generals = {g["name"]: {**deepcopy(g), "status": "future", "space": None,
                            "arrival_turn": None, "revealed": False} for g in roster}
    infantry = {
        "USA": {"Washington, DC": 5, "Springfield, IL": 1, "Cairo": 1, "Indianapolis": 1,
                "Frederick": 1, "St. Louis": 2, "Cincinnati": 1, "Columbus, OH": 1,
                "Pittsburgh": 2, "Philadelphia": 1, "Harpers Ferry": 2, "Fort Monroe": 1},
        "CSA": {"Fayetteville, AR": 1, "Little Rock": 1, "Mobile": 1, "Columbus, KY": 1,
                "Fort Sumter": 1, "Dover, TN": 1, "Memphis": 1, "Nashville": 1,
                "Winchester, VA": 1, "Manassas": 3, "Richmond": 1}}
    for side, positions in infantry.items():
        for name, n in positions.items():
            spaces[name].infantry[side] = n
    placements = {"Price": "Fayetteville, AR", "Polk": "Memphis", "A. Johnston": "Nashville",
                  "J. Johnston": "Winchester, VA", "Beauregard": "Manassas",
                  "McDowell": "Washington, DC", "Fremont": "St. Louis", "Butler": "Fort Monroe"}
    for name, space in placements.items():
        generals[name].update(status="map", space=space, revealed=True, arrival_turn=1)
        spaces[space].generals.append(name)
    for name in ["Columbus, KY", "Dover, TN", "Richmond"]:
        spaces[name].fort = "CSA"
    spaces["Washington, DC"].fort = "USA"
    for name in ["St. Louis", "Harpers Ferry", "Fort Monroe", "Fort Pickens"]:
        spaces[name].pc = "USA"
    for name in ["Columbus, KY", "New Madrid"]:
        spaces[name].pc = "CSA"
    army = {"Army of the Potomac": {"side": "USA", "space": "Washington, DC", "commander": "McDowell",
                                     "subordinates": [], "cavalry": [], "elite": 0}}
    spaces["Washington, DC"].army = "Army of the Potomac"
    obj = WorldState(seed=seed, scenario=scenario, spaces=spaces, deck=StrategyDeck.shuffled(seed),
        sw={"USA": {"value": 100, "direction": "-"}, "CSA": {"value": 100, "direction": "+"}},
        generals=generals, armies=army, capitals={"USA": "Washington, DC", "CSA": "Richmond"},
        state_control={x["name"]: (None if x["name"] in {"Kentucky", "Missouri", "West Virginia"} else "CSA")
                       for x in json.loads((ROOT / "data/module_spaces.json").read_text())["state_control_boxes"]},
        general_rng_state=random.Random(seed ^ 0x47454E).getstate(),
        dice_rng_state=random.Random(seed ^ 0x44494345).getstate(),
        coverage={"full_game_supported": False,
                  "setup": "GMT2024 section2 exact pieces and normal130-card identities",
                  "spaces": "All244 supplied identities; adjacency not supplied by this module",
                  "component_ratings": "Supplied module metadata; current physical parity remains external",
                  "pending_required_systems": ["legal action generation", "complete route/LOC/naval control",
                      "all event resolution", "battle responses/retreat/casualty administration",
                      "reinforcement arrival schedules", "political phase", "victory adjudication"]})
    obj.validate()
    assert obj.total_infantry("USA") == 19 and obj.total_infantry("CSA") == 13
    return obj


initial_1861_state = new_1861_state


def configure_general_pool(state: WorldState, side: str, kind: str, names: list[str], *, source_sections: tuple[str, ...]):
    """Load an externally audited eligible arrival cohort, never all future men.

    Arrival schedule/optional-counter eligibility is not inferred from the
    module's51 named faces.  The phase adapter must provide the actual cohort.
    """
    _side(side)
    if kind not in {"regular", "cavalry"} or not source_sections:
        raise RulesBlocked("A general pool requires its audited current cohort/type", subsystem="general_arrivals")
    if state.general_pools[side][kind]:
        raise ValueError("Do not overwrite an unplaced arrival pool")
    if len(names) != len(set(names)):
        raise ValueError("A real general appears once in its arrival cohort")
    if any(n not in state.generals or state.generals[n]["side"] != side or
           bool(state.generals[n]["cavalry"]) != (kind == "cavalry") or
           state.generals[n]["status"] not in {"future", "returning"} for n in names):
        raise ValueError("General pool contains an ineligible identity or wrong type/faction")
    for name in names:
        state.generals[name].update(status="eligible", arrival_turn=state.turn)
    state.general_pools[side][kind] = names[:]
    state.logs.append({"kind": "general_cohort_configured", "side": side, "pool": kind,
                       "count": len(names), "source_sections": list(source_sections)})
    state.validate()


def place_general_blind(state: WorldState, side: str, kind: str, destination: str, *,
                        has_loc: bool, required_leaderless_destinations: tuple[str, ...] = ()):
    """Commit a legal public destination before drawing the hidden identity.

    Only the full phase adapter can certify LOC and the set of supplied
    leaderless Armies. This function enforces capacity and actual blind pools.
    It returns a public placement token, never the drawn identity.
    """
    _side(side)
    if state.phase != f"reinforcement_C_{side}":
        raise ValueError("General placement occurs in its faction's actual stepC")
    if kind not in {"regular", "cavalry"}:
        raise ValueError("General pool type must be regular or cavalry")
    if not isinstance(has_loc, bool) or not has_loc:
        raise ValueError("An arriving general needs an actual LOC")
    if destination not in state.spaces:
        raise ValueError("Unknown physical destination")
    space = state.spaces[destination]
    pool = state.general_pools[side][kind]
    if not pool:
        raise RulesBlocked("No audited eligible general remains in this pool", subsystem="general_arrivals")
    total_sp = space.infantry[side] + len(space.cavalry)
    if total_sp <= 0 or space.infantry["CSA" if side == "USA" else "USA"]:
        raise ValueError("General arrival needs a friendly SP and no enemy force")
    if len(space.generals) >= total_sp:
        raise ValueError("10.61 arrival capacity counts every existing/face-down general")
    if required_leaderless_destinations and destination not in required_leaderless_destinations:
        raise ValueError("Supplied leaderless Army placement has priority under10.62")
    committed_cavalry = sum(a["side"] == side and a["space"] == destination and a["pool"] == "cavalry"
                            for a in state.blind_arrivals)
    if kind == "cavalry" and space.infantry[side] <= committed_cavalry:
        raise ValueError("Do not commit the same infantry to two cavalry arrivals")
    first = bool(space.army and state.armies[space.army].get("commander") is None and
                 not any(a["space"] == destination and a["first_for_leaderless_army"] for a in state.blind_arrivals))
    if first and kind == "cavalry":
        raise RulesBlocked("Leaderless-Army arrival needs its regular-general rule resolved", subsystem="general_arrivals")
    rng = random.Random()
    rng.setstate(_tuples(state.general_rng_state))
    # Destination has already passed every public choice/legality check.
    index = rng.randrange(len(pool))
    name = pool.pop(index)
    state.general_rng_state = rng.getstate()
    state.generals[name].update(status="face_down", space=destination, revealed=False)
    space.generals.append(name)
    token = {"side": side, "pool": kind, "space": destination,
             "slot": len(state.blind_arrivals) + 1, "first_for_leaderless_army": first}
    state.blind_arrivals.append({**token, "general": name})
    state.validate()
    return deepcopy(token)


def reveal_generals(state: WorldState):
    """Simultaneous reveal after both sides finish stepC (10.61-10.64)."""
    if state.phase != "general_reveal":
        raise ValueError("Both factions finish placements before simultaneous reveal")
    if any(pool for pools in state.general_pools.values() for pool in pools.values()):
        raise RulesBlocked("All available generals must receive legal placements first", subsystem="general_arrivals")
    work = state.clone()
    for arrival in work.blind_arrivals:
        name, side, destination = arrival["general"], arrival["side"], arrival["space"]
        g, space = work.generals[name], work.spaces[destination]
        g.update(status="map", revealed=True)
        if arrival["first_for_leaderless_army"]:
            work.armies[space.army]["commander"] = name
        if arrival["pool"] == "cavalry":
            if space.infantry[side] < 1:
                raise RulesBlocked("Cavalry creation lacks its actual infantrySP", subsystem="general_arrivals")
            space.infantry[side] -= 1
            space.cavalry.append(name)
            work.cavalry[name] = {"general": name, "side": side, "space": destination, "sp": 1}
            if space.army:
                work.armies[space.army].setdefault("cavalry", []).append(name)
        elif space.army and not arrival["first_for_leaderless_army"]:
            work.armies[space.army].setdefault("subordinates", []).append(name)
    revealed = deepcopy(work.blind_arrivals)
    work.blind_arrivals.clear()
    work.logs.append({"kind": "simultaneous_general_reveal", "turn": work.turn,
                       "generals": [a["general"] for a in revealed]})
    work.validate()
    state.replace_with(work)
    return revealed
