"""Sourced map partitions for the developing complete-game engine.

These queries describe the traced map, not legal movement or a complete naval
control model. Unknown attributes stay unknown. Parallel routes and their
different blue-bar ends must survive loading; pair-based merging loses rules.
"""
from __future__ import annotations

from collections import Counter, deque
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[2]
REGIONS = ("east", "center", "west")
LAND_MODES = frozenset({"road", "rail"})
PROPERTY_FIELDS = ("resource_value", "port", "coastal_fort", "union_state_capital")


class GraphNotReady(RuntimeError):
    """A missing or unresolved source fact is not a nonexistent connection."""


@dataclass(frozen=True)
class TracedRoute:
    edge_ids: tuple[str, ...]
    spaces: tuple[str, ...]
    mode: str
    turn: int
    legal_movement_certified: bool = False


class MapGraph:
    def content_hash(self) -> str:
        """SHA-256 of the map's nodes and edges, computed once per loaded graph.

        Rules code never changes a loaded map, so the hash is cached on the
        instance (``refresh_content_hash`` recomputes it after a deliberate edit).
        """
        cached = self.__dict__.get("_content_hash")
        if cached is None:
            cached = self.refresh_content_hash()
        return cached

    def refresh_content_hash(self) -> str:
        import hashlib
        import json as _json
        value = hashlib.sha256(_json.dumps({"nodes": self.nodes, "edges": self.edges}, sort_keys=True,
                                           separators=(",", ":")).encode()).hexdigest()
        self.__dict__["_content_hash"] = value
        return value

    def __init__(self, expected_spaces: Iterable[dict], partitions: Iterable[dict]):
        self.expected = {s["name"]: deepcopy(s) for s in expected_spaces}
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []
        self.regions: set[str] = set()
        self.issues: list[dict] = []
        self._adj: dict[str, list[dict]] = {s: [] for s in self.expected}
        for index, part in enumerate(partitions):
            region = part.get("region", f"partition-{index}")
            if region in self.regions:
                self.issues.append({"kind": "duplicate_region", "region": region})
            self.regions.add(region)
            for raw in part.get("nodes", []):
                node = deepcopy(raw)
                name = node["name"]
                if name not in self.expected:
                    self.issues.append({"kind": "unknown_node", "region": region, "name": name})
                    continue
                if name in self.nodes:
                    self.issues.append({"kind": "duplicate_node", "name": name, "region": region})
                    continue
                if node.get("state") != self.expected[name]["state"]:
                    self.issues.append({"kind": "state_mismatch", "name": name, "region": region})
                node["partition"] = region
                self.nodes[name] = node
            for edge_index, raw in enumerate(part.get("edges", [])):
                edge = deepcopy(raw)
                edge["source_record_id"] = f"{region}:{edge_index:04}"
                edge["partition"] = region
                a, b = edge.get("a"), edge.get("b")
                if a not in self.expected or b not in self.expected or a == b:
                    self.issues.append({"kind": "invalid_endpoint", "edge": edge})
                    continue
                if not isinstance(edge.get("modes"), list) or not edge["modes"]:
                    self.issues.append({"kind": "missing_mode", "edge": edge})
                    continue
                self.edges.append(edge)
                self._adj[a].append(edge)
                self._adj[b].append(edge)
            for unresolved in part.get("unresolved", []):
                self.issues.append({"kind": "source_unresolved", "region": region,
                                    "detail": deepcopy(unresolved)})

    @classmethod
    def load(cls, root: Path = ROOT, *, require_all_partitions: bool = True) -> "MapGraph":
        expected = json.loads((root / "data/module_spaces.json").read_text())["spaces"]
        paths = [root / "data/simulation" / f"map_{r}.json" for r in REGIONS]
        missing = [p.name for p in paths if not p.exists()]
        if missing and require_all_partitions:
            raise GraphNotReady("Missing source partitions: " + ", ".join(missing))
        return cls(expected, [json.loads(p.read_text()) for p in paths if p.exists()])

    @staticmethod
    def available(edge: dict, mode: str, turn: int) -> bool:
        if type(turn) is not int or turn < 1:
            raise ValueError("Turn must be a positive integer")
        if mode not in edge["modes"]:
            return False
        per_mode = edge.get("mode_available_from_turn", {})
        first = per_mode.get(mode, edge.get("available_from_turn"))
        if first is None:
            raise GraphNotReady(f"Date unknown for {edge['a']}–{edge['b']} ({mode})")
        if type(first) is not int or first < 1:
            raise ValueError("Invalid connection availability")
        return turn >= first

    def structural_neighbors(self, name: str, *, mode: str, turn: int,
                             ordinary_strategy_round: bool = True) -> list[tuple[str, dict]]:
        """Return source-confirmed connections; never certify a legal move.

        An absent neighbor in a partial graph does not prove no route exists.
        Naval control, state/PC restrictions, force type, event permissions and
        supply require separate rule handlers. Coastal associations are never
        implicitly converted to land edges.
        """
        if name not in self.expected:
            raise KeyError(name)
        # The graph is read-only after loading, so the answer for one space,
        # mode, date and round type is computed (and its edges copied) once.
        cache = self.__dict__.setdefault("_neighbor_cache", {})
        key = (name, mode, turn, ordinary_strategy_round)
        cached = cache.get(key)
        if cached is not None:
            return list(cached)
        modes = LAND_MODES if mode == "land" else {mode}
        result = []
        for edge in self._adj[name]:
            if not edge.get("reviewed", False):
                continue
            if ordinary_strategy_round and edge.get("ordinary_strategy_movement") is False:
                continue
            if any(self.available(edge, m, turn) for m in sorted(modes) if m in edge["modes"]):
                other = edge["b"] if edge["a"] == name else edge["a"]
                result.append((other, deepcopy(edge)))
        result = sorted(result, key=lambda x: (x[0], x[1]["source_record_id"]))
        cache[key] = tuple(result)
        return list(result)

    def structural_paths(self, origin: str, destination: str, *, mode: str = "land",
                         turn: int = 1, limit: int = 2, max_edges: int = 10) -> list[TracedRoute]:
        """A bounded structural search for later legality review, not action AI."""
        if origin not in self.expected or destination not in self.expected:
            raise KeyError((origin, destination))
        if type(limit) is not int or limit < 1 or type(max_edges) is not int or max_edges < 0:
            raise ValueError("Invalid path-search bounds")
        queue = deque([(origin, (origin,), ())])
        found = []
        # Bound expansion as well as returned paths on densely connected maps.
        expanded = 0
        while queue and len(found) < limit and expanded < 100_000:
            name, spaces, ids = queue.popleft()
            expanded += 1
            if name == destination:
                found.append(TracedRoute(ids, spaces, mode, turn))
                continue
            if len(ids) >= max_edges:
                continue
            for neighbor, edge in self.structural_neighbors(name, mode=mode, turn=turn):
                if neighbor not in spaces:
                    queue.append((neighbor, spaces + (neighbor,), ids + (edge["source_record_id"],)))
        return found

    def require_legal_route(self, *_args, **_kwargs):
        raise GraphNotReady("Structural map data is not a force/PC/naval-control legality engine")

    def manifest(self) -> dict:
        unknown_properties = Counter()
        unreviewed_nodes = []
        for name, node in self.nodes.items():
            if not node.get("reviewed", False):
                unreviewed_nodes.append(name)
            for key in PROPERTY_FIELDS:
                if node.get("properties", {}).get(key) is None:
                    unknown_properties[key] += 1
        pairs = Counter(tuple(sorted((e["a"], e["b"]))) for e in self.edges)
        crossing_unknown = sum(
            any(e.get("blue_bar_at_endpoints", {}).get(end) is None for end in (e["a"], e["b"]))
            for e in self.edges if LAND_MODES.intersection(e["modes"])
        )
        missing = sorted(set(self.expected) - set(self.nodes))
        return {
            "scope": "Visual source graph; not legal-action generation or naval pressure/LOC enforcement",
            "source_map": "Supplied 2014 module map; full2024 physical map parity unverified",
            "regions_loaded": sorted(self.regions), "expected_nodes": len(self.expected),
            "nodes_recorded": len(self.nodes), "missing_nodes": missing,
            "unreviewed_nodes": unreviewed_nodes, "edge_records": len(self.edges),
            "distinct_endpoint_pairs": len(pairs),
            "multiple_records_per_pair": sum(n > 1 for n in pairs.values()),
            "mode_record_counts": dict(Counter(m for e in self.edges for m in e["modes"])),
            "unknown_node_properties": dict(unknown_properties),
            "land_records_with_unknown_endpoint_bars": crossing_unknown,
            "issues": deepcopy(self.issues),
            "structural_node_inventory_complete": not missing and not unreviewed_nodes,
            "full_game_ready": False,
            "remaining_rule_handlers": ["Directional crossing restrictions", "Naval pressure topology",
                "Force/card/PC movement legality", "Interception and retreat connectivity", "LOC resolver"],
        }


def source_hashes(root: Path = ROOT) -> dict[str, str]:
    paths = [root / "data/module_spaces.json", Path(__file__)]
    paths += [root / "data/simulation" / f"map_{r}.json" for r in REGIONS]
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in paths if p.exists()}
