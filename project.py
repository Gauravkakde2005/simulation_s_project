# =============================================================================
# Volumetric Fusion A* (VF-A*) Algorithm for Logistics Optimization
# Sarvesh Naik | Vishwakarma University, Pune | 2025-2026
# =============================================================================

# ── Standard library ────────────────────────────────────────────────────────
import heapq
import math
import random
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# ── Visualisation ────────────────────────────────────────────────────────────
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.patheffects as pe
import numpy as np

# ── Reproducibility ──────────────────────────────────────────────────────────
random.seed(42)
np.random.seed(42)

# =============================================================================
# SECTION 1 — DATA MODELS
# =============================================================================

# Node-type constants
NODE_PICKUP   = "pickup"
NODE_DELIVERY = "delivery"
NODE_FUSION   = "fusion"
NODE_DEPOT    = "depot"

# Colour palette used across all figures
PALETTE = {
    NODE_PICKUP   : "#3B82F6",   # blue
    NODE_DELIVERY : "#22C55E",   # green
    NODE_FUSION   : "#EAB308",   # yellow
    NODE_DEPOT    : "#EF4444",   # red
    "edge"        : "#94A3B8",
    "route_a"     : "#6366F1",   # indigo  – vehicle A
    "route_b"     : "#F97316",   # orange  – vehicle B
    "route_c"     : "#EC4899",   # pink    – vehicle C
    "route_d"     : "#14B8A6",   # teal    – vehicle D
    "fused_route" : "#10B981",   # emerald – post-fusion
    "retired"     : "#6B7280",   # grey
    "bg"          : "#0F172A",   # dark background
    "panel"       : "#1E293B",
    "text"        : "#F8FAFC",
    "subtext"     : "#94A3B8",
}

VEHICLE_COLORS = [
    PALETTE["route_a"], PALETTE["route_b"],
    PALETTE["route_c"], PALETTE["route_d"],
]


@dataclass
class Node:
    """Represents a location in the logistics graph."""
    node_id  : str
    node_type: str          # pickup | delivery | fusion | depot
    x        : float        # geographic x-coordinate (used for heuristic)
    y        : float        # geographic y-coordinate
    h_value  : float = 0.0  # predefined heuristic value for this node

    def __hash__(self):  return hash(self.node_id)
    def __eq__(self, o): return self.node_id == o.node_id


@dataclass
class Edge:
    """Directed road segment between two nodes."""
    source  : str
    target  : str
    distance: float         # km
    traffic : float         # multiplier ≥ 1.0

    @property
    def cost(self) -> float:
        """Effective travel cost = distance × traffic weight."""
        return self.distance * self.traffic


@dataclass
class Package:
    """A cargo item assigned to a vehicle."""
    pkg_id     : str
    weight     : float      # kg
    volume     : float      # m³
    destination: str        # node_id


@dataclass
class Vehicle:
    """A delivery vehicle operating in the logistics network."""
    vehicle_id  : str
    start_node  : str
    destination : str
    max_capacity: float     # m³
    packages    : List[Package] = field(default_factory=list)
    active      : bool = True
    route       : List[str] = field(default_factory=list)
    color       : str = "#6366F1"

    @property
    def current_load(self) -> float:
        return sum(p.volume for p in self.packages)

    @property
    def utilization(self) -> float:
        return self.current_load / self.max_capacity if self.max_capacity else 0.0

    def can_absorb(self, other: "Vehicle") -> bool:
        """True if this vehicle can take on all of other's cargo."""
        return (self.current_load + other.current_load) <= self.max_capacity


# =============================================================================
# SECTION 2 — GRAPH
# =============================================================================

class LogisticsGraph:
    """
    Directed weighted graph modelling the road network.
    G = (V, E) where V = logistics hubs, E = road connections.
    """

    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.edges: Dict[str, List[Edge]] = defaultdict(list)

    def add_node(self, node: Node):
        self.nodes[node.node_id] = node

    def add_edge(self, source: str, target: str,
                 distance: float, traffic: float = 1.0):
        self.edges[source].append(Edge(source, target, distance, traffic))

    def add_undirected_edge(self, a: str, b: str,
                            distance: float, traffic: float = 1.0):
        self.add_edge(a, b, distance, traffic)
        self.add_edge(b, a, distance, traffic)

    def get_neighbors(self, node_id: str) -> List[Edge]:
        return self.edges.get(node_id, [])

    def euclidean(self, a_id: str, b_id: str) -> float:
        """Straight-line distance — admissible heuristic h(n) for A*."""
        a, b = self.nodes[a_id], self.nodes[b_id]
        return math.hypot(a.x - b.x, a.y - b.y)


# =============================================================================
# HEURISTIC INITIALIZATION
# =============================================================================

def initialize_heuristics(graph: LogisticsGraph) -> None:
    """
    Initialize predefined heuristic values h(n) for all nodes.
    
    Heuristic Strategy:
    - Depot nodes (h=0): Starting points, no distance penalty
    - Pickup nodes (h=1): Source nodes with minimal lookahead
    - Fusion nodes (h=2): Junction nodes, moderate lookahead benefit
    - Delivery nodes (h=3): Destination-like nodes, high lookahead value
    
    These values represent the estimated cost to reach a favorable state from each node.
    The h(n) values are combined with euclidean distance in A* for informed search.
    """
    node_type_heuristics = {
        NODE_DEPOT    : 0.0,
        NODE_PICKUP   : 1.0,
        NODE_FUSION   : 2.0,
        NODE_DELIVERY : 3.0,
    }
    
    for node_id, node in graph.nodes.items():
        node.h_value = node_type_heuristics.get(node.node_type, 0.0)


# =============================================================================
# SECTION 3 — A* SEARCH ENGINE
# =============================================================================

class AStarOptimizer:
    """
    Core A* pathfinder extended with Fusion Potential (Φ) awareness.

    Standard evaluation:   f(n) = g(n) + h(n)
    VF-A* evaluation:      f(n) = g(n) + h(n) − Φ(n)

    Φ(n) is non-zero only when a fusion opportunity is detected at node n,
    acting as a "negative cost" that pulls the search toward consolidation.
    """

    def __init__(self, graph: LogisticsGraph):
        self.graph = graph

    # ------------------------------------------------------------------
    # Plain A* (used for initial routes and return-to-depot paths)
    # ------------------------------------------------------------------
    def find_route(self, start: str, goal: str,
                   fusion_bonus: Dict[str, float] = None) -> Tuple[List[str], float]:
        """
        Returns (path, cost) from start to goal.
        fusion_bonus: optional dict {node_id: Φ value} for VF-A* mode.
        
        f(n) = g(n) + h(n) - Φ(n)
        where h(n) = h_euclidean(n, goal) + h_node(n) [predefined node heuristic]
        """
        if fusion_bonus is None:
            fusion_bonus = {}

        # Priority queue entries: (f_score, g_score, current_node, path)
        open_heap: List[Tuple[float, float, str, List[str]]] = []
        heapq.heappush(open_heap, (0.0, 0.0, start, [start]))

        visited: Dict[str, float] = {}   # node_id → best g_score seen

        while open_heap:
            f, g, current, path = heapq.heappop(open_heap)

            if current == goal:
                return path, g

            if current in visited and visited[current] <= g:
                continue
            visited[current] = g

            for edge in self.graph.get_neighbors(current):
                new_g = g + edge.cost
                phi   = fusion_bonus.get(edge.target, 0.0)
                
                # Combined heuristic: euclidean distance + predefined node heuristic
                h_euclidean = self.graph.euclidean(edge.target, goal)
                h_node      = self.graph.nodes[edge.target].h_value
                h           = h_euclidean + h_node
                
                new_f = new_g + h - phi            # VF-A* formula with node heuristic

                if edge.target not in visited or visited.get(edge.target, math.inf) > new_g:
                    heapq.heappush(open_heap,
                                   (new_f, new_g, edge.target, path + [edge.target]))

        return [], math.inf   # No path found

    # ------------------------------------------------------------------
    # Fusion-aware route (slightly prefers nodes where fusion is possible)
    # ------------------------------------------------------------------
    def find_route_with_fusion(self, vehicle: Vehicle,
                               all_vehicles: List[Vehicle],
                               time_window: float = 5.0) -> Tuple[List[str], float]:
        """
        Computes A* route for `vehicle` biased toward nodes where another
        vehicle's projected path intersects (fusion opportunity).
        """
        fusion_bonus: Dict[str, float] = {}

        # Build a set of all nodes covered by other active vehicles' routes
        other_nodes: Dict[str, List[str]] = {}   # node → [vehicle_ids]
        for v in all_vehicles:
            if v.vehicle_id != vehicle.vehicle_id and v.active and v.route:
                for n in v.route:
                    other_nodes.setdefault(n, []).append(v.vehicle_id)

        # Assign Φ only to fusion-type nodes where another vehicle passes
        for node_id, vids in other_nodes.items():
            node = self.graph.nodes.get(node_id)
            if node and node.node_type == NODE_FUSION:
                # Φ increases if a feasible load transfer is possible
                for vid in vids:
                    other = next((v for v in all_vehicles
                                  if v.vehicle_id == vid), None)
                    if other and vehicle.can_absorb(other):
                        fusion_bonus[node_id] = fusion_bonus.get(node_id, 0) + 2.0

        return self.find_route(vehicle.start_node,
                               vehicle.destination,
                               fusion_bonus)

    # ------------------------------------------------------------------
    # Detect shared fusion nodes between two vehicle routes
    # ------------------------------------------------------------------
    @staticmethod
    def find_intersection(route_a: List[str], route_b: List[str],
                          graph: LogisticsGraph) -> Optional[str]:
        """
        Returns the first shared fusion-type node in both routes, or None.
        Earlier nodes in route_a take priority.
        """
        set_b = set(route_b)
        for node_id in route_a:
            if node_id in set_b:
                node = graph.nodes.get(node_id)
                if node and node.node_type == NODE_FUSION:
                    return node_id
        return None


# =============================================================================
# SECTION 4 — FUSION ENGINE
# =============================================================================

class FusionEngine:
    """
    Manages the multi-vehicle fusion lifecycle:
      • Detect fusion opportunities between active vehicle pairs.
      • Validate volumetric constraint before triggering a merge.
      • Transfer packages, retire the giving vehicle, reroute if needed.
    """

    def __init__(self, graph: LogisticsGraph, optimizer: AStarOptimizer):
        self.graph     = graph
        self.optimizer = optimizer
        self.fusion_log: List[dict] = []   # audit trail for visualisation

    def run(self, vehicles: List[Vehicle]) -> List[Vehicle]:
        """
        Main loop: iteratively detect and execute fusions until no more
        are possible.  Returns the updated vehicle list.
        """
        changed = True
        while changed:
            changed = False
            active  = [v for v in vehicles if v.active]

            for i, va in enumerate(active):
                for vb in active[i + 1:]:
                    fusion_node = AStarOptimizer.find_intersection(
                        va.route, vb.route, self.graph
                    )
                    if fusion_node is None:
                        continue

                    # Determine receiver (higher remaining capacity gets cargo)
                    receiver = va if va.max_capacity >= vb.max_capacity else vb
                    giver    = vb if receiver is va else va

                    if receiver.can_absorb(giver):
                        self._execute_fusion(receiver, giver,
                                             fusion_node, vehicles)
                        changed = True
                        break  # restart scan after a fusion
                if changed:
                    break

        return vehicles

    def _execute_fusion(self, receiver: Vehicle, giver: Vehicle,
                        fusion_node: str, all_vehicles: List[Vehicle]):
        """
        Transfers all packages from giver → receiver at the fusion node.
        Giver is retired and assigned a direct depot return route.
        Receiver's route is updated from the fusion node onward.
        """
        load_before_receiver = receiver.utilization
        load_before_giver    = giver.utilization

        # Transfer cargo
        receiver.packages.extend(giver.packages)
        giver.packages.clear()

        # Retire giver — find nearest depot for return path
        depot_id = self._nearest_depot(fusion_node)
        ret_route, _ = self.optimizer.find_route(fusion_node, depot_id)
        giver.route  = ret_route
        giver.active = False   # removed from active delivery queue

        # Receiver continues from fusion node to its original destination
        new_route, _ = self.optimizer.find_route(fusion_node,
                                                 receiver.destination)
        # Prepend the path up to (and including) the fusion node
        prefix = []
        for n in receiver.route:
            prefix.append(n)
            if n == fusion_node:
                break
        receiver.route = prefix + new_route[1:]  # avoid duplicating fusion node

        self.fusion_log.append({
            "receiver"          : receiver.vehicle_id,
            "giver"             : giver.vehicle_id,
            "fusion_node"       : fusion_node,
            "packages_transferred": len(receiver.packages),
            "util_receiver_before": load_before_receiver,
            "util_receiver_after" : receiver.utilization,
            "util_giver_before"   : load_before_giver,
        })

    def _nearest_depot(self, from_node: str) -> str:
        depots = [n.node_id for n in self.graph.nodes.values()
                  if n.node_type == NODE_DEPOT]
        if not depots:
            return from_node
        return min(depots, key=lambda d: self.graph.euclidean(from_node, d))


# =============================================================================
# SECTION 5 — SYNTHETIC DATASET (Pune Industrial Corridor)
# =============================================================================

def build_pune_network() -> LogisticsGraph:
    """
    Constructs a synthetic logistics network inspired by the Hinjewadi–
    Chakan–Talegaon industrial corridor around Pune, Maharashtra.
    """
    G = LogisticsGraph()

    # ── Depots ──────────────────────────────────────────────────────────────
    G.add_node(Node("D1", NODE_DEPOT,    1.0,  5.0))   # Hinjewadi Depot
    G.add_node(Node("D2", NODE_DEPOT,    9.0,  5.0))   # Chakan Depot

    # ── Pickup / Distribution centres ────────────────────────────────────────
    G.add_node(Node("P1", NODE_PICKUP,   2.0,  8.0))   # Hinjewadi Phase-2
    G.add_node(Node("P2", NODE_PICKUP,   2.0,  2.0))   # Hinjewadi Phase-3
    G.add_node(Node("P3", NODE_PICKUP,   8.0,  8.5))   # Chakan MIDC North
    G.add_node(Node("P4", NODE_PICKUP,   8.0,  1.5))   # Talegaon MIDC
    G.add_node(Node("P5", NODE_PICKUP,   5.0,  9.0))   # Bhosari

    # ── Fusion nodes (highway junctions) ────────────────────────────────────
    G.add_node(Node("F1", NODE_FUSION,   4.0,  7.0))   # Wakad Junction
    G.add_node(Node("F2", NODE_FUSION,   6.0,  7.0))   # Dehu Road Junction
    G.add_node(Node("F3", NODE_FUSION,   5.0,  5.0))   # Pimpri Junction
    G.add_node(Node("F4", NODE_FUSION,   4.0,  3.0))   # Ravet Junction
    G.add_node(Node("F5", NODE_FUSION,   6.0,  3.0))   # Chinchwad Junction
    G.add_node(Node("F6", NODE_FUSION,   5.0,  7.5))   # Moshi Junction

    # ── Delivery nodes (customer sites) ─────────────────────────────────────
    G.add_node(Node("DL1",  NODE_DELIVERY, 3.0,  9.0))
    G.add_node(Node("DL2",  NODE_DELIVERY, 7.0,  9.0))
    G.add_node(Node("DL3",  NODE_DELIVERY, 1.5,  6.5))
    G.add_node(Node("DL4",  NODE_DELIVERY, 2.5,  5.0))
    G.add_node(Node("DL5",  NODE_DELIVERY, 7.5,  6.5))
    G.add_node(Node("DL6",  NODE_DELIVERY, 8.5,  4.0))
    G.add_node(Node("DL7",  NODE_DELIVERY, 3.5,  1.5))
    G.add_node(Node("DL8",  NODE_DELIVERY, 6.5,  1.5))
    G.add_node(Node("DL9",  NODE_DELIVERY, 5.0,  2.0))
    G.add_node(Node("DL10", NODE_DELIVERY, 5.0,  6.0))
    G.add_node(Node("DL11", NODE_DELIVERY, 3.0,  4.5))
    G.add_node(Node("DL12", NODE_DELIVERY, 7.0,  4.5))

    # ── Road connections (undirected for simplicity) ─────────────────────────
    edges = [
        # Depots ↔ nearby hubs
        ("D1", "P1", 2.2, 1.1), ("D1", "P2", 2.2, 1.0),
        ("D1", "F1", 3.0, 1.2), ("D1", "F4", 3.2, 1.0),
        ("D2", "P3", 1.8, 1.1), ("D2", "P4", 2.5, 1.0),
        ("D2", "F2", 3.0, 1.2), ("D2", "F5", 3.2, 1.0),

        # Pickup ↔ Fusion
        ("P1", "F1", 2.1, 1.3), ("P1", "F6", 2.5, 1.1),
        ("P2", "F4", 2.0, 1.1), ("P2", "F3", 2.8, 1.2),
        ("P3", "F2", 1.9, 1.2), ("P3", "F6", 2.3, 1.1),
        ("P4", "F5", 1.8, 1.0), ("P4", "F4", 3.0, 1.3),
        ("P5", "F6", 1.5, 1.1), ("P5", "F2", 2.0, 1.0),

        # Fusion ↔ Fusion (inter-junction roads)
        ("F1", "F2", 2.0, 1.4), ("F1", "F3", 2.2, 1.2),
        ("F2", "F3", 2.0, 1.3), ("F2", "F6", 1.5, 1.1),
        ("F3", "F4", 2.2, 1.1), ("F3", "F5", 2.2, 1.0),
        ("F4", "F5", 2.0, 1.2), ("F6", "F3", 2.5, 1.2),

        # Fusion / Pickup ↔ Delivery
        ("F1", "DL1", 2.0, 1.1), ("F1", "DL3", 1.5, 1.0),
        ("F2", "DL2", 2.0, 1.1), ("F2", "DL5", 1.5, 1.2),
        ("F3", "DL4", 1.8, 1.0), ("F3", "DL10", 1.0, 1.0),
        ("F3", "DL11", 1.5, 1.1),("F3", "DL12", 1.5, 1.1),
        ("F4", "DL7", 2.0, 1.0), ("F4", "DL11", 1.2, 1.1),
        ("F5", "DL6", 1.5, 1.0), ("F5", "DL8", 2.0, 1.1),
        ("F5", "DL12", 1.2, 1.0),("F5", "DL9", 1.5, 1.2),
        ("P5", "DL2", 2.5, 1.2),
    ]
    for a, b, dist, traffic in edges:
        G.add_undirected_edge(a, b, dist, traffic)

    return G


def create_vehicles() -> List[Vehicle]:
    """Defines 4 delivery vehicles."""
    vehicles = [
        Vehicle(
            vehicle_id   = "V1",
            start_node   = "P1",
            destination  = "DL5",
            max_capacity = 10.0,
            packages     = [
                Package("PKG-V1-A", 50, 1.8, "DL5"),
                Package("PKG-V1-B", 30, 1.5, "DL5"),
            ],
            color = VEHICLE_COLORS[0],
        ),
        Vehicle(
            vehicle_id   = "V2",
            start_node   = "P2",
            destination  = "DL12",
            max_capacity = 10.0,
            packages     = [
                Package("PKG-V2-A", 40, 1.6, "DL12"),
                Package("PKG-V2-B", 25, 1.2, "DL12"),
            ],
            color = VEHICLE_COLORS[1],
        ),
        Vehicle(
            vehicle_id   = "V3",
            start_node   = "P3",
            destination  = "DL10",
            max_capacity = 10.0,
            packages     = [
                Package("PKG-V3-A", 60, 2.0, "DL10"),
                Package("PKG-V3-B", 20, 1.0, "DL10"),
            ],
            color = VEHICLE_COLORS[2],
        ),
        Vehicle(
            vehicle_id   = "V4",
            start_node   = "P4",
            destination  = "DL9",
            max_capacity = 10.0,
            packages     = [
                Package("PKG-V4-A", 35, 1.4, "DL9"),
            ],
            color = VEHICLE_COLORS[3],
        ),
    ]
    return vehicles


# =============================================================================
# SECTION 6 — VISUALIZATION HELPERS
# =============================================================================

def _node_positions(graph: LogisticsGraph) -> Dict[str, Tuple[float, float]]:
    return {nid: (n.x, n.y) for nid, n in graph.nodes.items()}


def _draw_graph_base(ax, graph: LogisticsGraph, pos: Dict,
                     title: str = "", alpha_edges: float = 0.4,
                     show_heuristics: bool = True):
    """
    Draws the base road network (edges + nodes) on `ax`.
    
    Args:
        ax: matplotlib axis
        graph: LogisticsGraph instance
        pos: node positions dict {node_id: (x, y)}
        title: title for the plot
        alpha_edges: edge transparency
        show_heuristics: if True, display h(n) values below node IDs
    """
    ax.set_facecolor(PALETTE["bg"])

    # Draw edges
    drawn = set()
    for src, edges in graph.edges.items():
        for e in edges:
            key = tuple(sorted([e.source, e.target]))
            if key in drawn:
                continue
            drawn.add(key)
            x0, y0 = pos[e.source]
            x1, y1 = pos[e.target]
            ax.plot([x0, x1], [y0, y1], color=PALETTE["edge"],
                    lw=1.0, alpha=alpha_edges, zorder=1)

    # Draw nodes
    node_type_order = [NODE_DEPOT, NODE_PICKUP, NODE_FUSION, NODE_DELIVERY]
    sizes = {NODE_DEPOT: 280, NODE_PICKUP: 220,
             NODE_FUSION: 180, NODE_DELIVERY: 140}

    for ntype in node_type_order:
        nodes = [n for n in graph.nodes.values() if n.node_type == ntype]
        xs = [pos[n.node_id][0] for n in nodes]
        ys = [pos[n.node_id][1] for n in nodes]
        ax.scatter(xs, ys, s=sizes[ntype], c=PALETTE[ntype],
                   zorder=3, edgecolors="white", linewidths=0.6)
        for n in nodes:
            # Display node ID
            ax.annotate(n.node_id,
                        xy=(pos[n.node_id][0], pos[n.node_id][1]),
                        xytext=(0, 6), textcoords="offset points",
                        fontsize=5.5, color=PALETTE["text"],
                        ha="center", zorder=4)
            
            # Display heuristic value h(n) if requested
            if show_heuristics and n.h_value > 0:
                h_label = f"h={n.h_value:.0f}"
                ax.annotate(h_label,
                            xy=(pos[n.node_id][0], pos[n.node_id][1]),
                            xytext=(0, -12), textcoords="offset points",
                            fontsize=4.5, color=PALETTE["subtext"],
                            ha="center", zorder=4, style="italic")

    if title:
        ax.set_title(title, color=PALETTE["text"], fontsize=9,
                     fontweight="bold", pad=6)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 10.5)
    ax.axis("off")


def _draw_route(ax, route: List[str], pos: Dict,
                color: str, lw: float = 2.0, label: str = "", alpha: float = 1.0):
    """Draws a route as coloured arrows on `ax`."""
    for i in range(len(route) - 1):
        x0, y0 = pos[route[i]]
        x1, y1 = pos[route[i + 1]]
        ax.annotate("",
                    xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(
                        arrowstyle="-|>",
                        color=color, lw=lw, alpha=alpha,
                        mutation_scale=10,
                        connectionstyle="arc3,rad=0.06",
                    ), zorder=5)


if __name__ == "__main__":
    print("Use the interactive GUI application (run 'app_gui.py')")
