"""Actual GMT2024 reinforcement phases, with witnessed route requirements.

This supplies the ordinary infantry arrivals, strategic transfers and blind
general schedule. It is not a legal military-action generator. Missing naval
facts or a failed positive-only LOC search remain unsupported, never free SPs.
Choice callbacks receive redacted public state only. Functions are atomic.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass
import random

from .graph import MapGraph, GraphNotReady
from .state import (WorldState, RulesBlocked, SIDES, configure_general_pool,
                    place_general_blind, reveal_generals)
from .turns import EffectReceipt, TurnDriver
from .supply import SupplyResolver, COASTAL_GUARDS, BR_PORTS
from ..phase_math import StrategicWill, apply_loss


REGIONS = ("EAST", "CENTRAL", "WEST")
CONFEDERATE_STATES = frozenset({"Alabama", "Arkansas", "Florida", "Georgia", "Louisiana",
    "Mississippi", "North Carolina", "South Carolina", "Tennessee", "Texas", "Virginia"})
# Printed blue-bottom Pro-Union spaces: whole-map point scan plus independent
# visual source review. East map partition lacks this optional property, so its
# absence is not permission to reinforce these four eastern squares.
PRO_UNION_SPACES = frozenset({"Clinton", "Cleveland, TN", "Knoxville", "Rodgersville",
    "Morgantown", "Greenville, SC", "Spartanburg", "Alston"})
BLOCKADE_ZONES = {
    "North Atlantic": ("Norfolk", "Morehead City", "Wilmington, NC"),
    "South Atlantic": ("Charleston, SC", "Savannah", "Fernandina", "Jacksonville, FL"),
    "East Gulf": ("Columbus, GA", "Pensacola", "St. Marks", "Mobile"),
    "West Gulf": ("New Orleans", "Sabine City"),
}
# Source: supplied2014 map's printed Game Turn Record Track, independently
# visually read at tmp/arrivals_sources/turn_track.png. Exact module identities;
# 2024 counter correction is spelling only: Scofield -> Schofield. Optional
# cavalry replacement counters and Sheridan(infantry) are NOT scheduled here.
GENERAL_SCHEDULE = {
    2: {"USA": ("McClellan", "Rosecrans", "Pope", "Halleck", "Buell", "Banks", "Burnside"),
        "CSA": ("Bragg", "Smith", "Stuart")},
    3: {"USA": (), "CSA": ("Pemberton", "Van Dorn")},
    4: {"USA": ("Curtis", "Stoneman"), "CSA": ("Lee", "Wheeler", "Forrest", "Morgan")},
    5: {"USA": ("Pleasonton",), "CSA": ("Jackson", "Longstreet")},
    6: {"USA": ("Hooker",), "CSA": ()},
    7: {"USA": ("Grant",), "CSA": ()},
    8: {"USA": ("Meade", "Hancock", "Reynolds"), "CSA": ("A. P. Hill", "Ewell")},
    9: {"USA": (), "CSA": ()},
    10: {"USA": ("Sherman", "McPherson", "Scofield"), "CSA": ("Hood",)},
    11: {"USA": ("Sheridan",), "CSA": ("Hardee",)},
    12: {"USA": ("Thomas",), "CSA": ("Early",)},
    13: {"USA": (), "CSA": ()},
}


@dataclass(frozen=True)
class RouteProof:
    status: str  # allowed, blocked, unknown
    path: tuple[str, ...] = ()
    edge_ids: tuple[str, ...] = ()
    reason: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class StrategicTransfer:
    origin: str
    destination: str
    infantry: int
    # ordinary uses friendly rail or a single Union port-to-port route;
    # army_loc invokes10.21's supplied-Army direct-LOC special exception.
    mode: str = "ordinary"


def _enemy(side):
    return "CSA" if side == "USA" else "USA"


def _integer(n, label, minimum=0):
    if type(n) is not int or n < minimum:
        raise ValueError(label + " must be an integer >=" + str(minimum))
    return n


def _ordered(value, label):
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(label + " must be an ordered sequence")
    return tuple(value)


def _sp(state, side, name):
    s = state.spaces[name]
    return s.infantry[side] + sum(state.cavalry[c]["sp"] for c in s.cavalry
                                if state.cavalry[c]["side"] == side)


def _enemy_here(state, side, name):
    return _sp(state, _enemy(side), name) > 0


def _props(graph, name):
    node = graph.nodes.get(name)
    if node is None or node.get("reviewed") is not True:
        raise RulesBlocked("Reinforcement destination lacks reviewed map facts", subsystem="reinforcement_map",
                           details={"space": name})
    return node.get("properties", {})


def _loc(provider, state, side, name):
    value = provider(state, side, name)
    if type(value) is bool or value is None:
        return value
    status = value.get("status") if isinstance(value, Mapping) else getattr(value, "status", None)
    if status in {"in_supply", "supplied", "allowed", "yes"}:
        return True
    if status in {"out_of_supply", "oos", "blocked", "no"}:
        return False
    if status in {"unknown", None}:
        return None
    raise ValueError("LOC provider returned an unknown result format")


def _need_loc(provider, state, side, name):
    status = _loc(provider, state, side, name)
    if status is None:
        raise RulesBlocked("Arrival or strategic movement needs an actual LOC", subsystem="reinforcement_loc",
                           details={"side": side, "space": name})
    return status


def north_edge_connection(state: WorldState, graph: MapGraph, origin: str, *, rail_only=False) -> RouteProof:
    """10.31 actual northern exit proof, distinct from ordinary Union LOC.

    Only friendly-controlled road/rail nodes with no Confederate SP/fort may be
    traversed. Washington's East condition additionally uses rail only; B&O is
    specifically allowed under10.24. An absent positive path is UNKNOWN because
    source graph completion is not inferred from its244-node inventory.
    """
    if origin not in state.spaces:
        raise ValueError("Unknown arrival-space identity")
    if state.control_of(origin) != "USA" or _enemy_here(state, "USA", origin):
        return RouteProof("blocked", reason="Origin is not Union-controlled and free of Confederate SPs")
    exits = {n for n in graph.nodes if _props(graph, n).get("north_exit_rail") is True or
             _props(graph, n).get("north_edge_rail_exit") is True}
    if not exits:
        return RouteProof("unknown", reason="Northern map-edge exit inventory missing")
    resolver = SupplyResolver(state, graph)
    todo = deque([(origin, (origin,), ())]); seen = {origin}; unknown = []
    while todo:
        a, path, ids = todo.popleft()
        if a in exits:
            return RouteProof("allowed", path, ids, "10.31 northern map-edge road/rail connection" if not rail_only else
                              "10.31 East northern map-edge rail-only connection;10.24 B&O allowed")
        modes = ("rail",) if rail_only else ("rail", "road")
        for mode in modes:
            try:
                neighbors = graph.structural_neighbors(a, mode=mode, turn=state.turn, ordinary_strategy_round=False)
            except GraphNotReady as exc:
                unknown.append(str(exc)); continue
            for b, edge in neighbors:
                if b in seen or state.control_of(b) != "USA" or _enemy_here(state, "USA", b):
                    continue
                allowed, why = resolver._land_allowed("USA", a, b, edge)
                if allowed is None:
                    unknown.append(why); continue
                if not allowed or state.spaces[b].fort == "CSA":
                    continue
                seen.add(b); todo.append((b, path + (b,), ids + (edge["source_record_id"],)))
    if unknown:
        return RouteProof("unknown", reason="No positive northern connection proved; unresolved links: " + "; ".join(unknown[:3]))
    # The transcribed map is certified complete: a full search is a negative proof.
    return RouteProof("blocked", reason="No northern map-edge connection through Union-controlled spaces (10.31)")


def _arrival_legal(state, graph, side, name, loc, *, needs_north=False, rail_north=False,
                   border_exception=False):
    if name not in state.spaces:
        raise ValueError("Unknown physical arrival destination")
    s = state.spaces[name]
    if s.control != side or _enemy_here(state, side, name) or s.fort == _enemy(side):
        return False
    if side == "CSA":
        props = _props(graph, name)
        if name in PRO_UNION_SPACES or props.get("unionist_space") is True or props.get("pro_union") is True:
            return False
        # Pro-Union Tennessee identities are explicit source facts in the
        # center partition. The Shenandoah outline is NOT a pro-Union symbol.
    if border_exception:
        return True
    status = _loc(loc, state, side, name)
    if status is not True:
        return status
    if needs_north:
        proof = north_edge_connection(state, graph, name, rail_only=rail_north)
        return True if proof.status == "allowed" else False if proof.status == "blocked" else None
    return True


def _destination_key(public, side, name):
    """Small public-only fallback order; callers may supply a paper-policy order.

    This is a reproducible legal placement preference, not a strength claim.
    It cannot inspect unrevealed arrival identities or the future Strategy deal.
    """
    s = public["spaces"][name]
    objective = public.get("objectives", {}).get(side, {}).get("target")
    return (name != objective, name != public["capitals"][side], s.get("army") is None,
            -s["infantry"][side], name.casefold())


def _pick(state, side, candidates, order=()):
    preferred = {name: i for i, name in enumerate(order)}
    public = state.public_view(side)
    return min(candidates, key=lambda n: (preferred.get(n, len(preferred)), _destination_key(public, side, n)))


def _region_eligible(state, graph, region, loc, east_washington):
    if region == "EAST" and east_washington:
        return ["Washington, DC"], []
    states = {"EAST": {"Pennsylvania", "Delaware", "New Jersey"},
              "CENTRAL": {"Ohio", "Indiana"}, "WEST": {"Illinois"}}[region]
    candidates, unknown = [], []
    for name, s in state.spaces.items():
        if s.state not in states and not (region == "WEST" and name == "St. Louis"):
            continue
        status = _arrival_legal(state, graph, "USA", name, loc, needs_north=region != "EAST")
        if status is True:
            candidates.append(name)
        elif status is None:
            unknown.append(name)
    return candidates, unknown


def _allocations(value, label):
    result = []
    for row in _ordered(value, label):
        if not isinstance(row, Sequence) or isinstance(row, (str, bytes)) or len(row) != 2:
            raise ValueError(label + " rows require (space,infantry)")
        name, amount = row
        _integer(amount, label + " infantry", 1)
        if not isinstance(name, str):
            raise ValueError("Arrival destination must be a space name")
        result.append((name, amount))
    return tuple(result)


def _union_arrivals(work, graph, loc, choices):
    washington = _arrival_legal(work, graph, "USA", "Washington, DC", loc, needs_north=True, rail_north=True)
    if washington is None:
        raise RulesBlocked("East8 versus East4 depends on Washington's actual northern rail LOC",
                           subsystem="eastern_reinforcement_rail")
    base = {"EAST": 8 if washington else 4, "CENTRAL": 6, "WEST": 4}
    capitals = [n for n in work.spaces if _props(graph, n).get("union_state_capital") is True and
                work.control_of(n) == "CSA"]
    penalty = min(sum(base.values()), len(capitals) + (2 if work.foreign_intervention else 0))
    reductions = choices.get("reductions")
    if reductions is None:
        # Real Union choice; deterministic default preserves mandatory eastern
        # arrivals first. Different choice orders can be passed by the policy.
        reductions = {r: 0 for r in REGIONS}; remaining = penalty
        for r in ("WEST", "CENTRAL", "EAST"):
            reductions[r] = min(base[r], remaining); remaining -= reductions[r]
    if not isinstance(reductions, Mapping) or set(reductions) != set(REGIONS):
        raise ValueError("Union reduction choice requires all three actual regions")
    if any(type(reductions[r]) is not int or not 0 <= reductions[r] <= base[r] for r in REGIONS) or sum(reductions.values()) != penalty:
        raise ValueError("Union reductions must equal actual Confederate-capital/FI penalty")
    placements, lost = [], {}
    supplied = choices.get("allocations", {})
    if not isinstance(supplied, Mapping) or any(k not in REGIONS for k in supplied):
        raise ValueError("Union allocations require known region keys")
    for region in REGIONS:
        available = base[region] - reductions[region]
        legal, unknown = _region_eligible(work, graph, region, loc, washington)
        if region in supplied:
            allocated = _allocations(supplied[region], region)
        elif legal and available:
            allocated = ((_pick(work, "USA", legal, choices.get("destination_order", ())), available),)
        else:
            allocated = ()
        if any(name not in legal for name, _ in allocated):
            if any(name in unknown for name, _ in allocated):
                raise RulesBlocked("Chosen Union arrival destination has unknown LOC", subsystem="reinforcement_loc")
            raise ValueError("Union arrival violates its actual regional/control/LOC restrictions")
        if legal and sum(n for _, n in allocated) != available:
            raise ValueError("All available regional arrivals must be placed when legal destinations exist")
        if not legal and available and unknown:
            raise RulesBlocked("No positive arrival site found, but legal-site absence is unproved", subsystem="reinforcement_arrival_sites",
                               details={"side": "USA", "region": region, "unknown": unknown})
        lost[region] = available - sum(n for _, n in allocated)
        for name, n in allocated:
            work.spaces[name].infantry["USA"] += n
            placements.append({"region": region, "space": name, "infantry": n})
    return {"base": base, "controlled_union_capitals": capitals, "foreign_intervention_penalty": 2 if work.foreign_intervention else 0,
            "reductions": dict(reductions), "placements": placements, "lost_no_legal_site": lost}


def _mississippi(nav, state):
    method = getattr(nav, "mississippi_control", None)
    value = method() if method else None
    if value is not None and type(value) is not bool:
        raise ValueError("Mississippi control must be actual true/false/unknown")
    if value is None:
        # PC and infantry do NOT deny Union naval control. Only an actual
        # fort/ironclad supplies a12.8 negative witness without a naval oracle.
        from .state_control import MISSISSIPPI_PORTS
        for name in MISSISSIPPI_PORTS:
            space = state.spaces[name]
            if space.fort == "CSA" or (space.coastal_fort and space.control == "CSA"):
                return False
            for kind, owner in space.naval_weapons.items():
                key = str(kind).lower().replace("css ", "").replace("_", " ")
                if owner == "CSA" and ("ironclad" in key or key in {"virginia", "tennessee", "arkansas"}):
                    return False
        raise RulesBlocked("Confederate reinforcement reduction needs current full Mississippi control",
                           subsystem="reinforcement_mississippi")
    return value


def blockade_port_open(state, graph, name, naval=None):
    """10.52 positive proof to ANOTHER resource, with actual coastal guard."""
    if name not in BR_PORTS:
        raise ValueError("Named space is not a real Blockade Runner port")
    if state.control_of(name) != "CSA" or _enemy_here(state, "CSA", name):
        return False
    guard = COASTAL_GUARDS.get(name)
    if guard and state.control_of(guard) != "CSA":
        return False
    if name == "St. Marks":
        # Event registration is a public game consequence. Unknown is not an
        # invented activation of the optional blockade port.
        active = state.event_flags.get("st_marks_blockade_runner", False)
        if active is not True:
            return False if active is False else None
    resolver = SupplyResolver(state, graph, naval, event117_active=state.event_flags.get("st_marks_blockade_runner", False))
    resources = resolver._resource_candidates() - {name}
    if not resources:
        return False
    path, _links, unknown = resolver._path("CSA", name, resources)
    if path:
        return True
    # The transcribed map is certified complete (supply.TRANSCRIBED_MAP_COMPLETE):
    # a search with no unresolved link is a negative proof.
    return None if unknown else False


def _csa_arrivals(work, graph, loc, choices, naval):
    lost_states = sorted(n for n in CONFEDERATE_STATES if work.state_control.get(n) == "USA")
    if any(work.state_control.get(n) not in SIDES for n in CONFEDERATE_STATES):
        raise RulesBlocked("Confederate original-state control is unknown", subsystem="reinforcement_state_control")
    mississippi = _mississippi(naval, work)
    expected = max(0, 9 - len(lost_states) - int(mississippi))
    legal_by_state, unknown_by_state = {}, {}
    for state_name in sorted(CONFEDERATE_STATES):
        if work.state_control.get(state_name) != "CSA":
            continue
        legal_by_state[state_name], unknown_by_state[state_name] = [], []
        for name, s in work.spaces.items():
            if s.state != state_name:
                continue
            status = _arrival_legal(work, graph, "CSA", name, loc)
            if status is True:
                legal_by_state[state_name].append(name)
            elif status is None:
                unknown_by_state[state_name].append(name)
    supplied = choices.get("states")
    if supplied is None:
        candidates = [n for names in legal_by_state.values() for n in names]
        selected = []
        while candidates and len(selected) < expected:
            chosen = _pick(work, "CSA", candidates, choices.get("destination_order", ()))
            selected.append(chosen)
            candidates = [n for n in candidates if work.spaces[n].state != work.spaces[chosen].state]
    else:
        selected = list(_ordered(supplied, "Confederate state destinations"))
    if len(selected) > expected or len({work.spaces[n].state for n in selected if n in work.spaces}) != len(selected):
        raise ValueError("Confederate regular arrivals allow no more than one SP per original state")
    for name in selected:
        if name not in work.spaces or name not in legal_by_state.get(work.spaces[name].state, []):
            if name in work.spaces and name in unknown_by_state.get(work.spaces[name].state, []):
                raise RulesBlocked("Chosen Confederate arrival has unknown LOC", subsystem="reinforcement_loc")
            raise ValueError("Confederate regular arrival violates original-state/control/LOC/pro-Union restrictions")
    states_used = {work.spaces[n].state for n in selected}
    if len(selected) < expected:
        remaining_legal = [s for s, names in legal_by_state.items() if names and s not in states_used]
        remaining_unknown = [s for s, names in unknown_by_state.items() if names and s not in states_used]
        if remaining_legal:
            raise ValueError("Available Confederate arrivals cannot be voluntarily lost while another state permits placement")
        if remaining_unknown:
            raise RulesBlocked("Confederate unplaced state arrivals have unresolved possible sites", subsystem="reinforcement_arrival_sites")
    placements = []
    for name in selected:
        work.spaces[name].infantry["CSA"] += 1
        placements.append({"source": "original_state", "space": name, "infantry": 1})
    for state_name in ("Missouri", "Kentucky"):
        if work.state_control.get(state_name) != "CSA":
            continue
        legal = [n for n, s in work.spaces.items() if s.state == state_name and
                 _arrival_legal(work, graph, "CSA", n, loc, border_exception=True) is True]
        desired = choices.get("borders", {}).get(state_name)
        if desired is None and legal:
            desired = _pick(work, "CSA", legal, choices.get("destination_order", ()))
        if desired not in legal:
            raise RulesBlocked("Controlled Border State lacks a legal chosen arrival space", subsystem="reinforcement_border", details={"state": state_name})
        work.spaces[desired].infantry["CSA"] += 1
        placements.append({"source": state_name, "space": desired, "infantry": 1, "loc_exception": "10.44"})
    rng = random.Random(); rng.setstate(work.dice_rng_state)
    blockade, sw_transactions = [], []
    for zone, ports in BLOCKADE_ZONES.items():
        statuses = {p: blockade_port_open(work, graph, p, naval) for p in ports}
        legal = [p for p, status in statuses.items() if status is True]
        if not legal and any(v is None for v in statuses.values()):
            raise RulesBlocked("Blockade-zone opening remains unknown", subsystem="blockade_port_status",
                               details={"zone": zone, "ports": statuses})
        die = rng.randint(1, 6) if legal else None
        success = die is not None and die > work.blockade
        row = {"zone": zone, "ports": statuses, "die": die, "blockade_value": work.blockade, "success": success}
        if success:
            chosen = choices.get("blockade", {}).get(zone)
            if chosen is None:
                chosen = _pick(work, "CSA", legal, choices.get("destination_order", ()))
            if chosen not in legal:
                raise ValueError("Blockade reinforcement needs an open port in its actual zone")
            work.spaces[chosen].infantry["CSA"] += 1
            placements.append({"source": zone, "space": chosen, "infantry": 1})
            row["space"] = chosen
        else:
            old = StrategicWill(**work.sw["CSA"])
            new = apply_loss(old, 2); work.sw["CSA"] = asdict(new)
            sw_transactions.append({"zone": zone, "base_loss": 2, "before": asdict(old), "after": asdict(new)})
        blockade.append(row)
        if work.scenario == "campaign" and work.sw["CSA"]["value"] <= 0:
            work.game_over = True
            work.result = {"winner": "USA", "rule": "17.21", "checkpoint": "reinforcement_A_CSA",
                           "reason": "Confederate SW reached zero from actual blockade failure"}
            break
    work.dice_rng_state = rng.getstate()
    return {"ordinary_state_available": expected, "lost_original_states": lost_states, "mississippi_reduction": int(mississippi),
            "lost_no_legal_state": expected - len(selected), "placements": placements,
            "blockade": blockade, "sw_transactions": sw_transactions}


def resolve_infantry_arrivals(state: WorldState, graph: MapGraph, side: str, loc, *, choices=None, naval=None):
    if side not in SIDES or state.phase != f"reinforcement_A_{side}" or state.turn in {1, 3}:
        raise ValueError("Ordinary infantry arrivals occur only in the actual StepA")
    if state.game_over or state.deck.resolving or any(state.hands.values()):
        raise ValueError("Actual reinforcement phase needs empty prior hands and no unresolved play")
    due_cavalry_sp = [r for r in state.cavalry_sp_return_track if r["side"] == side and r["return_turn"] <= state.turn]
    if due_cavalry_sp:
        raise RulesBlocked("Returning killed-cavalry SP placement requires its separate5.54/10.43 allocation",
                           subsystem="cavalry_sp_reinforcement", details={"due": due_cavalry_sp})
    work = state.clone(); before = work.total_infantry(side)
    details = (_union_arrivals(work, graph, loc, choices or {}) if side == "USA" else
               _csa_arrivals(work, graph, loc, choices or {}, naval))
    details.update({"before_infantry": before, "after_infantry": work.total_infantry(side),
                    "scope": "Actual StepA regional/state/blockade arrivals; no bonus resources"})
    work.validate(); state.replace_with(work)
    return EffectReceipt(f"reinforcement-A-{side}", ("3.1.A", "10.1", "10.31", "10.41-10.54", "4.42"), details=details)


def _rail_route(state, graph, side, origin, destination, naval):
    resolver = SupplyResolver(state, graph, naval)
    todo = deque([(origin, (origin,), ())]); seen = {origin}
    while todo:
        a, path, ids = todo.popleft()
        if a == destination:
            return RouteProof("allowed", path, ids, "10.21 friendly-controlled railroad route")
        try:
            neighbors = graph.structural_neighbors(a, mode="rail", turn=state.turn, ordinary_strategy_round=False)
        except GraphNotReady:
            continue
        for b, edge in neighbors:
            if b in seen or state.control_of(b) != side or _enemy_here(state, side, b):
                continue
            allowed, _ = resolver._land_allowed(side, a, b, edge)
            if allowed is not True or state.spaces[b].fort == _enemy(side):
                continue
            seen.add(b); todo.append((b, path + (b,), ids + (edge["source_record_id"],)))
    # The transcribed map is the complete route model (supply.TRANSCRIBED_MAP_COMPLETE),
    # so a search that finds no friendly rail route proves there is none.
    return RouteProof("blocked", reason="No friendly-controlled railroad route on the complete map")


def _naval_route(naval, side, origin, destination):
    method = getattr(naval, "assess_route", None)
    if method is None:
        return RouteProof("unknown", reason="Strategic port transfer needs actual naval route permission")
    value = method(side, origin, destination, purpose="strategic", allow_run_guns=False)
    status = value.get("status") if isinstance(value, Mapping) else getattr(value, "status", None)
    path = value.get("path", ()) if isinstance(value, Mapping) else getattr(value, "path", ())
    running = value.get("running_guns", False) if isinstance(value, Mapping) else getattr(value, "running_guns", False)
    if running:
        return RouteProof("blocked", reason="10.23 Strategic Movement cannot run the guns")
    if status not in {"allowed", "blocked", "unknown"}:
        raise ValueError("Naval strategic route returned an unknown format")
    return RouteProof(status, tuple(path), (), "10.23 actual naval route; no running the guns")


def strategic_route(state, graph, side, transfer: StrategicTransfer, loc, naval=None):
    origin, destination = transfer.origin, transfer.destination
    if origin not in state.spaces or destination not in state.spaces or origin == destination:
        raise ValueError("Strategic transfer needs distinct real endpoints")
    if _enemy_here(state, side, origin) or _enemy_here(state, side, destination):
        return RouteProof("blocked", reason="Enemy SP at strategic endpoint")
    if not _need_loc(loc, state, side, origin):
        return RouteProof("blocked", reason="Origin infantry lacks actual LOC")
    if transfer.mode == "army_loc":
        army = state.spaces[destination].army
        if army is None or state.armies[army]["side"] != side:
            return RouteProof("blocked", reason="10.21 special receiving location is not a friendly Army")
        if not _need_loc(loc, state, side, destination):
            return RouteProof("blocked", reason="Receiving Army lacks actual LOC")
        # This actual origin-destination LOC is different from proving each end
        # supplied by unrelated sources. Road/rail/neutral is explicit10.21.
        resolver = SupplyResolver(state, graph, naval)
        if state.control_of(origin) not in {None, side} or state.control_of(destination) not in {None, side}:
            return RouteProof("blocked", reason="Special Army route endpoints must be friendly or neutral")
        path, links, _ = resolver._path(side, destination, {origin})
        if path:
            return RouteProof("allowed", tuple(reversed(path)), tuple(e["source_record_id"] for e in reversed(links)),
                              "10.21 direct supplied-Army LOC exception; neutral connections allowed")
        # Single sea transfer can feed the receiving Army. A general mixed
        # sea/land itinerary needs an explicit path executor and remains gated.
        if side == "USA" and _props(graph, origin).get("port") and _props(graph, destination).get("port"):
            return _naval_route(naval, side, origin, destination)
        return RouteProof("unknown", reason="No direct Army-to-origin LOC proved; mixed naval/land transfer not generated")
    if transfer.mode not in {"ordinary", "naval"}:
        raise ValueError("Unknown actual strategic movement mode")
    if state.control_of(origin) != side or state.control_of(destination) != side:
        return RouteProof("blocked", reason="Ordinary strategic movement needs friendly-controlled endpoints")
    rail = _rail_route(state, graph, side, origin, destination, naval) if transfer.mode != "naval" else None
    if rail is not None and rail.status == "allowed":
        return rail
    if side == "USA" and _props(graph, origin).get("port") and _props(graph, destination).get("port"):
        sea = _naval_route(naval, side, origin, destination)
        if sea.status == "allowed":
            return sea
        if transfer.mode == "naval":
            return sea
    return rail or RouteProof("blocked", reason="Only Union infantry can use actual strategic naval movement")


def _source_support(state, side, origin, amount):
    s = state.spaces[origin]
    remaining = _sp(state, side, origin) - amount
    generals = [g for g in s.generals if state.generals[g]["side"] == side]
    if s.army is not None:
        if remaining == 0:
            raise RulesBlocked("Last Army SP transfer requires Army elimination/SW administration", subsystem="strategic_army_elimination")
        invalid = len(generals) > remaining + 3
    else:
        invalid = len(generals) > remaining + 1 or (generals and remaining == 0 and not (s.fort == side or s.coastal_fort))
    if invalid:
        raise ValueError("Strategic transfer would strand stationary generals or violate density")


def resolve_strategic_movement(state: WorldState, graph: MapGraph, side: str, transfers, loc, *, naval=None):
    if side not in SIDES or state.phase != f"reinforcement_B_{side}" or state.turn == 1:
        raise ValueError("Strategic movement needs the faction's real StepB")
    transfers = _ordered(transfers, "Strategic transfers")
    if any(not isinstance(t, StrategicTransfer) for t in transfers):
        raise ValueError("Every strategic transfer must name an actual typed infantry move")
    work = state.clone(); limit = 15 if side == "USA" else 7
    if sum(_integer(t.infantry, "Strategically moving infantry", 1) for t in transfers) > limit:
        raise ValueError("Actual faction strategic infantry capacity exceeded")
    # Snapshot individual eligible infantry. Incoming pieces never enter this
    # unmoved budget, so a later transfer cannot reroute the same SP twice.
    movable = {n: s.infantry[side] for n, s in work.spaces.items()}
    if work.used_strategic_infantry[side]:
        raise ValueError("StepB has already consumed strategic infantry; no repeated phase execution")
    before = work.total_infantry(side); records = []
    for index, transfer in enumerate(transfers):
        if movable.get(transfer.origin, 0) < transfer.infantry:
            raise ValueError("Transfer reuses moved infantry or lacks actual unmoved source SP")
        proof = strategic_route(work, graph, side, transfer, loc, naval)
        if proof.status == "unknown":
            raise RulesBlocked(proof.reason, subsystem="strategic_route", details=asdict(transfer))
        if proof.status != "allowed":
            raise ValueError(proof.reason)
        _source_support(work, side, transfer.origin, transfer.infantry)
        work.spaces[transfer.origin].infantry[side] -= transfer.infantry
        work.spaces[transfer.destination].infantry[side] += transfer.infantry
        movable[transfer.origin] -= transfer.infantry
        tokens = [f"turn{work.turn}:{side}:{index}:{i}:{transfer.origin}" for i in range(transfer.infantry)]
        work.used_strategic_infantry[side].extend(tokens)
        records.append({**asdict(transfer), "route": proof.to_dict(), "infantry_tokens": tokens})
    if work.total_infantry(side) != before:
        raise ValueError("Strategic movement must conserve actual infantry")
    work.validate(); state.replace_with(work)
    return EffectReceipt(f"reinforcement-B-{side}", ("3.1.B", "10.21-10.24", "5.29", "5.34"),
                         details={"transfers": records, "used": sum(t.infantry for t in transfers), "limit": limit,
                                  "before_infantry": before, "after_infantry": work.total_infantry(side),
                                  "scope": "Chosen real infantry transfers; no general/cavalry strategic movement"})


def _eligible_generals(work, side):
    scheduled = [n for n in GENERAL_SCHEDULE.get(work.turn, {}).get(side, ())
                 if work.generals[n]["status"] == "future"]
    returning = [n for n, g in work.generals.items() if g["side"] == side and
                 g.get("status") in {"return", "returning"} and
                 g.get("return_turn", g.get("arrival_turn", work.turn + 1)) <= work.turn]
    return scheduled + [n for n in returning if n not in scheduled]


def _general_legal(work, side, name, kind, loc):
    s = work.spaces[name]
    if _enemy_here(work, side, name) or _sp(work, side, name) == 0 or len(s.generals) >= _sp(work, side, name):
        return False
    if kind == "cavalry":
        committed = sum(a["side"] == side and a["space"] == name and a["pool"] == "cavalry" for a in work.blind_arrivals)
        if s.infantry[side] <= committed:
            return False
    return _loc(loc, work, side, name)


def resolve_general_arrivals(state: WorldState, side: str, loc, *, placements=None, destination_order=()):
    if side not in SIDES or state.phase != f"reinforcement_C_{side}" or state.turn == 1:
        raise ValueError("General placement needs the actual faction StepC")
    work = state.clone(); names = _eligible_generals(work, side)
    for name in names:
        if work.generals[name]["status"] == "return":
            work.generals[name]["status"] = "returning"
    if any(work.general_pools[side].values()):
        raise ValueError("General StepC cannot restart an unfinished cohort")
    for kind in ("regular", "cavalry"):
        cohort = [n for n in names if bool(work.generals[n]["cavalry"]) == (kind == "cavalry")]
        configure_general_pool(work, side, kind, cohort, source_sections=("10.6", "Printed Game Turn Record Track", "5.54"))
    specified = None if placements is None else _ordered(placements, "Blind general destination sequence")
    if specified is not None and len(specified) != len(names):
        raise ValueError("Announce exactly one destination per available general")
    tokens = []; selected_count = 0
    # Separate regular/cavalry pools are prescribed physical pools. No identity
    # is observed until both factions have committed every destination.
    for kind in ("regular", "cavalry"):
        while work.general_pools[side][kind]:
            legal, unknown = [], []
            for name in work.spaces:
                status = _general_legal(work, side, name, kind, loc)
                if status is True:
                    legal.append(name)
                elif status is None:
                    unknown.append(name)
            required, required_unknown = [], []
            for army in work.armies.values():
                if army["side"] != side:
                    continue
                name = army["space"]
                if work.spaces[name].generals:
                    continue
                status = _loc(loc, work, side, name)
                if status is True:
                    required.append(name)
                elif status is None:
                    required_unknown.append(name)
            if required_unknown:
                raise RulesBlocked("Leaderless Army priority depends on unknown LOC", subsystem="general_arrival_priority")
            if required and kind != "regular":
                raise RulesBlocked("Leaderless Army cannot be repaired from only the cavalry pool", subsystem="general_arrival_priority")
            if required:
                legal = [n for n in legal if n in required]
            if specified is not None:
                entry = specified[selected_count]
                if not isinstance(entry, Sequence) or len(entry) != 2 or entry[0] != kind:
                    raise ValueError("Blind placement entries must follow regular/cavalry pool order")
                destination = entry[1]
            elif legal:
                destination = _pick(work, side, legal, destination_order)
            else:
                raise RulesBlocked("No verified legal general arrival site; no skipping an actual general", subsystem="general_arrival_sites",
                                   details={"side": side, "pool": kind, "unknown": unknown})
            if destination not in legal:
                if destination in unknown:
                    raise RulesBlocked("Chosen general arrival has unknown LOC", subsystem="general_arrival_loc")
                raise ValueError("Blind general destination violates actual LOC/SP/capacity/leaderless priority")
            token = place_general_blind(work, side, kind, destination, has_loc=True,
                                        required_leaderless_destinations=tuple(required))
            tokens.append(token); selected_count += 1
    work.validate(); state.replace_with(work)
    return EffectReceipt(f"reinforcement-C-{side}", ("3.1.C", "10.61-10.64", "5.54"),
                         details={"public_placements": tokens, "cohort_counts": {
                             kind: sum(bool(work.generals[n]["cavalry"]) == (kind == "cavalry") for n in names)
                             for kind in ("regular", "cavalry")},
                                  "scope": "Actual schedule and due returns, destination before identity, simultaneous reveal pending"})


def resolve_general_reveal(state):
    if state.phase != "general_reveal":
        raise ValueError("Actual simultaneous reveal phase required")
    due_cavalry_sp = [r for r in state.cavalry_sp_return_track if r["return_turn"] <= state.turn]
    if due_cavalry_sp:
        raise RulesBlocked("The actual5.54 returned SP must be resolved before completing Reinforcements; no silent loss",
                           subsystem="cavalry_sp_reinforcement", details={"due": due_cavalry_sp})
    work = state.clone()
    revealed = reveal_generals(work)
    # Actual marker counters are available again at this Reinforcement Phase.
    forts = [r for r in work.fort_return_track if r.get("return_turn", r.get("turn", work.turn + 1)) <= work.turn]
    for entry in forts:
        work.available_forts[entry["side"]] += 1
    work.fort_return_track = [r for r in work.fort_return_track if r not in forts]
    returned_armies = [r for r in work.army_return_track if r["return_turn"] <= work.turn]
    work.army_return_track = [r for r in work.army_return_track if r not in returned_armies]
    # Fresh identities for next turn's real strategic capacity. Never clear B's
    # budget until both B steps and the reveal have actually been completed.
    work.used_strategic_infantry = {s: [] for s in SIDES}
    work.validate(); state.replace_with(work)
    return EffectReceipt("reinforcement-general-reveal", ("10.61-10.64", "5.54", "7.32", "12.7"),
                         details={"revealed": revealed, "forts_returned": forts, "army_markers_returned": returned_armies})


def register_reinforcements(driver: TurnDriver, graph: MapGraph, loc, *, naval_factory=None,
                            choices_provider=None, strategic_provider=None, general_provider=None):
    """Register all real reinforcement steps without granting fabricated moves.

    Choice providers get a fresh public view plus the actual side. A missing
    strategic provider legally chooses zero discretionary transfers; this is
    recorded explicitly and must not be mistaken for the printed bot policy.
    """
    def naval(work):
        return naval_factory(work, graph) if naval_factory else None
    for side in SIDES:
        def a(work, side=side):
            choices = choices_provider(work.public_view(side), side) if choices_provider else None
            return resolve_infantry_arrivals(work, graph, side, loc, choices=choices, naval=naval(work))
        def b(work, side=side):
            moves = strategic_provider(work.public_view(side), side) if strategic_provider else ()
            return resolve_strategic_movement(work, graph, side, moves, loc, naval=naval(work))
        def c(work, side=side):
            kwargs = general_provider(work.public_view(side), side) if general_provider else {}
            return resolve_general_arrivals(work, side, loc, **kwargs)
        driver.register_phase(f"reinforcement_A_{side}", a)
        driver.register_phase(f"reinforcement_B_{side}", b)
        driver.register_phase(f"reinforcement_C_{side}", c)
    driver.register_phase("general_reveal", resolve_general_reveal)
