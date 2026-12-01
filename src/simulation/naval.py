"""Live naval pressure, exact river-bar control and witnessed water routes.

The source graph separates Dover's two rivers and the actual river mouths.
Forts and ironclads block pressure; SPs, PC, torpedoes and Hunley do not.
Queries inspect board facts only. Nothing here chooses a card, rolls dice,
executes a force, pays for movement, or substitutes supply immunity for LOC.
"""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable
import json

from .graph import MapGraph
from .state import WorldState
from .state_control import MISSISSIPPI_PORTS
from .supply import BR_PORTS

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class NavalRouteResult:
    status: str
    path: tuple[str, ...] = ()
    stations: tuple[str, ...] = ()
    running_guns: tuple[str, ...] = ()
    reason: str = ""
    rule_sections: tuple[str, ...] = ("6.11", "6.2", "6.3")
    # Farragut (#59): the one ungarrisoned fort passed without running the guns.
    free_pass: tuple[str, ...] = ()

    def to_dict(self):
        return asdict(self)


class NavalResolver:
    """State-bound resolver; make a new instance after each board transition.

    All64 port identities are checked against the current factual map. Unknown
    weapon identities propagate unknown; lack of a positive proof is not made
    false by guessing. The pressure network implements the printed6.62 cases.
    Navigation route support is bounded to the displayed water connections;
    an undisplayed off-map route is not inferred from a pressure source.
    """

    def __init__(self, state: WorldState, graph: MapGraph, network: dict | None = None):
        self.state = state
        self.graph = graph
        self.network = network if network is not None else json.loads(
            (ROOT / "data/simulation/naval_network.json").read_text())
        self.station_ports = dict(self.network["station_ports"])
        self.pressure_adj: dict[str, set[str]] = {}
        self.navigation_adj: dict[str, set[str]] = {}
        self.station_rivers: dict[str, set[str]] = {}
        self.port_stations: dict[str, set[str]] = {}
        self.guards = dict(self.network["coastal_guards"])
        self.coastal_forts = set(self.network["coastal_forts"])
        self.sources = set(self.network["sources"])
        self.non_navigable = set(self.network["non_navigable_pressure_sources"])
        self.pressure_only = set(self.network.get("pressure_only_points", ()))
        self.non_navigable.update(self.pressure_only)
        for chain in self.network["chains"]:
            nodes = chain["downstream"]
            for node in nodes:
                self.station_rivers.setdefault(node, set()).add(chain["code"])
            for a, b in zip(nodes, nodes[1:]):
                self._link(a, b)
        for port in self.network["unfortified_sea_ports"]:
            self._link("@sea", port)
        for port, fort in self.guards.items():
            self._link("@sea", fort)
            self._link(fort, port)
        self.navigation_adj = {n: set(v) for n, v in self.pressure_adj.items()}
        for a, b in self.network["navigation_only_station_transfers"]:
            self.navigation_adj[a].add(b)
            self.navigation_adj[b].add(a)
        for station in self.pressure_adj:
            port = self._port(station)
            if port is not None:
                self.port_stations.setdefault(port, set()).add(station)
        actual_ports = {n for n, v in graph.nodes.items()
                        if v.get("reviewed") and v.get("properties", {}).get("port") is True}
        self.missing_ports = sorted(actual_ports - self.port_stations.keys())
        self.invalid_ports = sorted(self.port_stations.keys() - actual_ports)
        self.complete_port_inventory = not self.missing_ports and not self.invalid_ports
        self._known_reachable = self._pressure_reachable(allow_unknown=False)
        self._possible_reachable = self._pressure_reachable(allow_unknown=True)

    def _link(self, a, b):
        self.pressure_adj.setdefault(a, set()).add(b)
        self.pressure_adj.setdefault(b, set()).add(a)

    def _port(self, station):
        return None if station.startswith("@") or station in self.pressure_only else self.station_ports.get(station, station)

    def _weapons(self, port):
        """Actual ironclads alone deny control; unfamiliar CSA types are unknown."""
        if port not in self.state.spaces:
            return None
        unknown = False
        for kind, owner in self.state.spaces[port].naval_weapons.items():
            if owner != "CSA":
                continue
            key = str(kind).lower().replace("css ", "").replace("_", " ")
            if "ironclad" in key or key in {"virginia", "tennessee", "arkansas"}:
                return True
            if key not in {"hunley", "torpedo", "torpedoes", "submarine"}:
                unknown = True
        return None if unknown else False

    def _blocked(self, station):
        port = station if station in self.pressure_only else self._port(station)
        if port is None:
            return False
        if port not in self.state.spaces:
            return None
        s = self.state.spaces[port]
        if s.fort == "CSA" or (port in self.coastal_forts and s.control == "CSA"):
            return True
        return self._weapons(port)

    def _pressure_reachable(self, *, allow_unknown):
        seen = set(self.sources)
        queue = deque(sorted(seen))
        while queue:
            a = queue.popleft()
            for b in sorted(self.pressure_adj.get(a, ())):
                if b in seen:
                    continue
                blocked = self._blocked(b)
                if blocked is True or (blocked is None and not allow_unknown):
                    continue
                seen.add(b)
                queue.append(b)
        return seen

    def naval_control(self, space: str) -> bool | None:
        if space not in self.port_stations or not self.complete_port_inventory:
            return None
        stations = self.port_stations[space]
        if stations & self._known_reachable:
            return True
        if not stations & self._possible_reachable:
            return False
        return None

    def river_control(self, space: str, river_code: str) -> bool | None:
        if space not in self.port_stations or not self.complete_port_inventory:
            return None
        stations = {s for s in self.port_stations[space]
                    if river_code in self.station_rivers.get(s, ())}
        if not stations:
            return None
        if stations & self._known_reachable:
            return True
        if not stations & self._possible_reachable:
            return False
        return None

    def crossed_bar_control(self, port: str, edge: dict | None = None) -> bool | None:
        """Exact crossed endpoint; Dover's blue bar always means Tennessee."""
        if port == "Dover, TN":
            return self.river_control(port, "T")
        # Every other depicted multi-river port is an actual junction. Its
        # pressure stations are common, unlike Dover's separated rivers.
        return self.naval_control(port)

    def crossing_allowed(self, side: str, from_name: str, to_name: str,
                         edge: dict, formation=None) -> bool | None:
        if side not in {"USA", "CSA"}:
            raise ValueError("Actual faction required")
        if {from_name, to_name} != {edge.get("a"), edge.get("b")}:
            raise ValueError("Exact edge must connect the ordered move")
        bars = edge.get("blue_bar_at_endpoints", {})
        if any(type(bars.get(p)) is not bool for p in (from_name, to_name)):
            return None
        enemy = "CSA" if side == "USA" else "USA"
        target = self.state.spaces[to_name]
        enemy_fort = target.fort == enemy or (to_name in self.coastal_forts and target.control == enemy)
        if bars[to_name] and enemy_fort:
            return False
        if side == "USA":
            return True
        unknown = False
        for p in (from_name, to_name):
            if not bars[p]:
                continue
            unc = self.crossed_bar_control(p, edge)
            if unc is True:
                return False
            if unc is None:
                unknown = True
        return None if unknown else True

    def mississippi_control(self) -> bool | None:
        """Current whole12.8 river control; independent of bonus-award history."""
        values = [self.naval_control(p) for p in MISSISSIPPI_PORTS]
        if False in values:
            return False
        return None if None in values else True

    def blockade_port_open(self, name: str, loc_to_other_resource: Callable) -> bool | None:
        """10.52 port condition; callback must prove LOC to another resource.

        The caller owns the complete resource/path check. A generic 'in supply'
        result is insufficient because two isolated ports cannot certify each
        other. Callback signature: (state, port, excluded_resource_name).
        """
        if name not in BR_PORTS:
            raise ValueError("Not a printed blockade-runner port")
        s = self.state.spaces[name]
        if s.control != "CSA" or self._enemy_sp("CSA", name):
            return False
        guard = self.guards.get(name)
        if guard and self.state.spaces[guard].control != "CSA":
            return False
        if name == "St. Marks":
            flag = self.state.event_flags.get("st_marks_blockade_runner", False)
            if flag is None:
                return None
            if flag is not True:
                return False
        result = loc_to_other_resource(self.state, name, name)
        if result is not None and type(result) is not bool:
            raise TypeError("LOC-to-other-resource callback must return bool or None")
        return result

    def _enemy_sp(self, side, port):
        enemy = "CSA" if side == "USA" else "USA"
        s = self.state.spaces[port]
        return s.infantry[enemy] + sum(self.state.cavalry[c]["sp"] for c in s.cavalry
                                       if self.state.cavalry[c]["side"] == enemy)

    def _route_port_ok(self, side, port, *, purpose, destination, origin):
        s = self.state.spaces[port]
        enemy = "CSA" if side == "USA" else "USA"
        if side == "CSA":
            if s.fort == "USA" or (port in self.coastal_forts and s.control == "USA") or self._enemy_sp(side, port):
                return False
            unc = self.naval_control(port)
            if unc is not False:
                return None if unc is None else False
        if purpose in {"loc", "retreat"} and port != origin:
            if s.fort == enemy or (port in self.coastal_forts and s.control == enemy):
                return False
            if side == "USA" and self._weapons(port) is not False:
                return None if self._weapons(port) is None else False
            if s.control not in {None, side} or self._enemy_sp(side, port):
                if side == "CSA":
                    return False
                unc = self.naval_control(port)
                return unc
        return True

    def assess_route(self, side: str, origin: str, destination: str, *,
                     purpose: str = "naval", path=None, allow_run_guns: bool = False,
                     max_running_guns: int = 1, farragut: bool = False,
                     riverine_only: bool = False) -> NavalRouteResult:
        """Witness a displayed water route and its actual blockade conditions.

        'naval' checks6.11/6.2/6.82 route only, not real3OC/force/reactions.
        'strategic' adds both friendly ports and forbids running guns(10.23).
        'loc' forbids the ocean and applies8.11/8.12 actual path conditions.
        No die is rolled; allowed with running_guns means the route still needs
        that actual one procedure to succeed before an executed force can pass.
        An explicit path is an ordered game-port list and binds every required
        displayed intermediate port; unexplained skipped ports are rejected.
        """
        if side not in {"USA", "CSA"} or purpose not in {"naval", "strategic", "loc", "retreat"}:
            raise ValueError("Actual side and supported route purpose required")
        if type(allow_run_guns) is not bool or type(max_running_guns) is not int or not 0 <= max_running_guns <= 1:
            raise ValueError("At most one real running-the-guns procedure per move")
        if not self.complete_port_inventory or origin not in self.port_stations or destination not in self.port_stations:
            return NavalRouteResult("unknown", reason="Port/source inventory incomplete or endpoint is not a depicted port")
        if origin == destination:
            return NavalRouteResult("blocked", reason="A move needs distinct origin and destination")
        if side == "CSA" and purpose in {"strategic", "retreat"}:
            return NavalRouteResult("blocked", reason="Naval Strategic Movement and ordinary naval retreat are Union-only")
        if purpose == "strategic" or (side == "USA" and purpose == "naval"):
            if self.state.spaces[origin].control != side:
                return NavalRouteResult("blocked", reason="Naval origin must be controlled by moving side")
        if purpose == "strategic" and self.state.spaces[destination].control != side:
            return NavalRouteResult("blocked", reason="10.23 destination must be Union-controlled")
        if purpose == "retreat" and self.state.spaces[destination].control != "USA":
            return NavalRouteResult("blocked", reason="7.62 destination must be Union-controlled")
        farragut_guard = None
        if side == "USA" and purpose in {"naval", "strategic", "retreat"}:
            guard = self.guards.get(destination)
            if guard and farragut and purpose == "naval" and self.state.spaces[guard].control == "CSA" \
                    and not self._garrisoned(guard) and self._weapons(guard) is False:
                # Farragut may pass one ungarrisoned fort without running the
                # guns, to make an amphibious assault (card #59; 6.82 exception).
                farragut_guard = guard
                guard = None
            if guard:
                #6.82 forbids naval movement INTO the associated port while
                #its coastal fort is CSA-controlled, irrespective of approach.
                #6.22 still permits river TRANSIT through an ordinary port;
                #that does not land the force there (6.11). Farragut's printed
                #exception requires its own executor, not a running-guns flag.
                control = self.state.spaces[guard].control
                if control == "CSA":
                    return NavalRouteResult("blocked", reason="6.82 destination coastal port is guarded by Confederate-controlled " + guard,
                                            rule_sections=("6.11", "6.22", "6.82"))
                if control != "USA":
                    return NavalRouteResult("unknown", reason="6.82 destination coastal fort control is unresolved",
                                            rule_sections=("6.82",))
        if side == "CSA":
            origin_ok = self._route_port_ok(side, origin, purpose=purpose,
                                            destination=destination, origin=origin)
            if origin_ok is not True:
                return NavalRouteResult("unknown" if origin_ok is None else "blocked",
                                        reason="Confederate riverine origin requires denied Union naval control and no Union force/fort")
        if path is not None:
            if isinstance(path, (str, bytes, set)):
                raise ValueError("An explicit route is an ordered sequence of game ports")
            path = tuple(path)
            repeated = [p for p in set(path) if path.count(p) > 1]
            if (not path or path[0] != origin or path[-1] != destination or
                any(p != "Dover, TN" or path.count(p) > 2 for p in repeated)):
                raise ValueError("Explicit route needs actual ordered endpoints; only Dover's two distinct river stations may repeat its game-space name")
        allow_sea = side == "USA" and purpose != "loc" and not riverine_only
        if riverine_only and not (any(st in self.station_rivers for st in self.port_stations[origin]) and
                                  any(st in self.station_rivers for st in self.port_stations[destination])):
            return NavalRouteResult("blocked", reason="Riverine movement begins and ends on a riverine port (6.15b)")
        limit = max_running_guns if side == "USA" and purpose == "naval" and allow_run_guns else 0
        queue = deque()
        start_pass = (farragut_guard,) if farragut_guard else ()
        for station in sorted(self.port_stations[origin]):
            queue.append((station, (station,), (origin,), (), 1, start_pass))
        seen = set()
        unknown_seen = False
        blocked_reasons = set()
        while queue:
            station, stations, ports, guns, path_index, passes = queue.popleft()
            signature = (station, guns, path_index, passes)
            if signature in seen:
                continue
            seen.add(signature)
            if station in self.port_stations[destination] and (path is None or path_index == len(path)):
                return NavalRouteResult("allowed", ports, stations, guns,
                                        "Actual displayed water route; any listed running-guns procedure remains to resolve",
                                        ("6.11", "6.22", "6.23", "6.3", "6.5") +
                                        (("6.82",) if side == "USA" and purpose in {"naval", "strategic", "retreat"} and destination in self.guards else ()) +
                                        ("8.11", "8.12", "10.23"), passes)
            for other in sorted(self.navigation_adj[station]):
                if other in self.non_navigable or (other == "@sea" and not allow_sea) or other in stations:
                    continue
                port = self._port(other)
                next_ports, next_guns, next_index, next_passes = ports, guns, path_index, passes
                if port is not None and port != ports[-1]:
                    if port in ports and port != "Dover, TN":
                        continue
                    if path is not None:
                        if next_index >= len(path) or path[next_index] != port:
                            continue
                        next_index += 1
                    ok = self._route_port_ok(side, port, purpose=purpose,
                                             destination=destination, origin=origin)
                    if ok is None:
                        unknown_seen = True
                        continue
                    if not ok:
                        blocked_reasons.add("Actual Confederate route/LOC restriction at " + port)
                        continue
                    if side == "USA" and port != destination and purpose != "loc":
                        ironclad = self._weapons(port)
                        if ironclad is None:
                            unknown_seen = True
                            continue
                        if ironclad:
                            blocked_reasons.add("Cannot pass Confederate ironclad at " + port)
                            continue
                        s = self.state.spaces[port]
                        hostile_fort = s.fort == "CSA" or (port in self.coastal_forts and s.control == "CSA")
                        free = farragut and hostile_fort and not self._garrisoned(port) and \
                            (not next_passes or next_passes == (port,))
                        if free:
                            next_passes = (port,)
                            next_ports += (port,)
                            queue.append((other, stations + (other,), next_ports, next_guns, next_index, next_passes))
                            continue
                        if port in self.coastal_forts and s.control == "CSA":
                            blocked_reasons.add("Cannot pass Confederate coastal fort at " + port)
                            continue
                        if s.fort == "CSA" and port in next_guns:
                            #Dover is two river stations rather than a water
                            #junction. Do not invent a single successful gun
                            #procedure covering a second physical pass.
                            unknown_seen = True
                            continue
                        if s.fort == "CSA" and port not in next_guns:
                            if len(next_guns) >= limit:
                                blocked_reasons.add("Running-guns allowance exceeded at " + port)
                                continue
                            next_guns += (port,)
                    next_ports += (port,)
                queue.append((other, stations + (other,), next_ports, next_guns, next_index, next_passes))
        if unknown_seen:
            return NavalRouteResult("unknown", reason="A material displayed-route condition remains unresolved: unknown weapon/control or a second physical Dover fort pass")
        return NavalRouteResult("blocked", reason="; ".join(sorted(blocked_reasons)) or "No displayed water route satisfies the requested purpose")

    def _garrisoned(self, name):
        s = self.state.spaces[name]
        return bool(s.infantry["CSA"] or any(self.state.cavalry[c]["side"] == "CSA" for c in s.cavalry
                                             if c in self.state.cavalry))

    def river_loc_allowed(self, side, a, b, edge):
        if "river" not in edge.get("modes", ()) or {a, b} != {edge.get("a"), edge.get("b")}:
            raise ValueError("A sourced actual river record is required")
        result = self.assess_route(side, a, b, purpose="loc")
        return True if result.status == "allowed" else False if result.status == "blocked" else None


def division_naval_control(state, port, context, graph):
    """Existing Division executor callback, exact bar context preserved."""
    return NavalResolver(state, graph).crossed_bar_control(port, context)
