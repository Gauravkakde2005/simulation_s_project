"""
================================================================================
Interactive State Manager for VF-A* Algorithm
================================================================================

This module provides step-by-step execution of the VF-A* algorithm with
full state history for back/forward navigation.

Key Features:
  • Breaks the algorithm into discrete, interactive steps
  • Maintains complete state history for undo/redo
  • Detects fusion opportunities step-by-step
  • Visualizes each step's changes

Author: Interactive Enhancement | Original: Sarvesh Naik
================================================================================
"""

import copy
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum

from project import (
    LogisticsGraph, Vehicle, AStarOptimizer, FusionEngine,
    build_pune_network, create_vehicles, _node_positions,
    initialize_heuristics
)


class StepType(Enum):
    """Enumeration of step types in the VF-A* pipeline."""
    INIT_NETWORK = "network_init"
    INIT_VEHICLES = "vehicles_init"
    COMPUTE_ROUTES = "compute_initial_routes"
    DETECT_FUSION = "detect_fusion_opportunity"
    EXECUTE_FUSION = "execute_fusion"
    FINALIZE = "finalization"
    COMPLETE = "complete"


@dataclass
class SimulationState:
    """
    Represents a snapshot of the entire simulation at a given step.
    Used for step history and undo/redo functionality.
    """
    step_index: int
    step_type: StepType
    description: str
    
    graph: LogisticsGraph
    vehicles: List[Vehicle]
    optimizer: AStarOptimizer
    engine: FusionEngine
    
    # Context for current step
    current_vehicle_idx: Optional[int] = None
    fusion_event: Optional[dict] = None
    fusion_candidates: List[Tuple[str, str, str]] = None  # (v_a_id, v_b_id, fusion_node)
    
    util_before: Dict[str, float] = None
    fusion_log: List[dict] = None

    def __post_init__(self):
        if self.fusion_candidates is None:
            self.fusion_candidates = []
        if self.util_before is None:
            self.util_before = {}
        if self.fusion_log is None:
            self.fusion_log = []


class VFAStarInteractiveSimulator:
    """
    Main simulator class that manages step-by-step execution of VF-A*.
    
    Architecture:
      • Maintains a list of states (history stack)
      • Current state index points to the active state
      • Can navigate back/forward through history
      • Each step() call advances to the next logical step
    """

    def __init__(self):
        self.states: List[SimulationState] = []
        self.current_step_idx: int = -1
        self._init_simulation()

    def _init_simulation(self):
        """Initialize the simulation with the first step."""
        graph = build_pune_network()
        initialize_heuristics(graph)  # Initialize h(n) values for all nodes
        vehicles = create_vehicles()
        optimizer = AStarOptimizer(graph)
        engine = FusionEngine(graph, optimizer)
        pos = _node_positions(graph)

        # Initial state
        state = SimulationState(
            step_index=0,
            step_type=StepType.INIT_NETWORK,
            description="Network initialized: Pune Industrial Corridor road network with heuristic values",
            graph=graph,
            vehicles=vehicles,
            optimizer=optimizer,
            engine=engine,
            util_before={v.vehicle_id: v.utilization for v in vehicles},
            fusion_log=[]
        )
        self.states.append(state)
        self.current_step_idx = 0

    def step_forward(self) -> Optional[SimulationState]:
        """
        Advance to the next step in the simulation.
        Returns the new SimulationState or None if at the end.
        """
        current = self.get_current_state()
        if current is None:
            return None

        # Determine next step based on current step type
        if current.step_type == StepType.INIT_NETWORK:
            return self._step_init_vehicles()
        elif current.step_type == StepType.INIT_VEHICLES:
            return self._step_compute_routes()
        elif current.step_type == StepType.COMPUTE_ROUTES:
            return self._step_detect_fusion()
        elif current.step_type == StepType.DETECT_FUSION:
            return self._step_execute_fusion()
        elif current.step_type == StepType.EXECUTE_FUSION:
            return self._step_detect_fusion()  # Check for next fusion
        elif current.step_type == StepType.FINALIZE:
            return self._step_complete()
        elif current.step_type == StepType.COMPLETE:
            return None

        return None

    def _step_init_vehicles(self) -> Optional[SimulationState]:
        """Step 1 → 2: Initialize vehicles."""
        current = self.get_current_state()
        vehicles = copy.deepcopy(current.vehicles)

        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.INIT_VEHICLES,
            description=f"Initialized {len(vehicles)} delivery vehicles with packages",
            graph=current.graph,
            vehicles=vehicles,
            optimizer=current.optimizer,
            engine=current.engine,
            util_before={v.vehicle_id: v.utilization for v in vehicles},
            fusion_log=[]
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def _step_compute_routes(self) -> Optional[SimulationState]:
        """Step 2 → 3: Compute initial A* routes."""
        current = self.get_current_state()
        vehicles = copy.deepcopy(current.vehicles)
        optimizer = current.optimizer

        # Compute routes for all vehicles
        for v in vehicles:
            v.route, cost = optimizer.find_route(v.start_node, v.destination)

        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.COMPUTE_ROUTES,
            description="A* routes computed for all active vehicles",
            graph=current.graph,
            vehicles=vehicles,
            optimizer=optimizer,
            engine=current.engine,
            util_before={v.vehicle_id: v.utilization for v in vehicles},
            fusion_log=[]
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def _step_detect_fusion(self) -> Optional[SimulationState]:
        """Step 3/4 → 4: Detect fusion opportunities."""
        current = self.get_current_state()
        vehicles = current.vehicles
        graph = current.graph
        optimizer = current.optimizer

        fusion_candidates = []
        active = [v for v in vehicles if v.active]

        # Find all possible fusion pairs
        for i, va in enumerate(active):
            for vb in active[i + 1:]:
                fusion_node = optimizer.find_intersection(va.route, vb.route, graph)
                if fusion_node is not None:
                    # Check if receiver can absorb giver
                    receiver = va if va.max_capacity >= vb.max_capacity else vb
                    giver = vb if receiver is va else va
                    if receiver.can_absorb(giver):
                        fusion_candidates.append((va.vehicle_id, vb.vehicle_id, fusion_node))

        if not fusion_candidates:
            # No more fusions possible → finalize
            return self._step_finalize()

        # Create state showing first fusion candidate
        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.DETECT_FUSION,
            description=f"Detected {len(fusion_candidates)} fusion opportunity(ies)",
            graph=graph,
            vehicles=copy.deepcopy(vehicles),
            optimizer=optimizer,
            engine=current.engine,
            fusion_candidates=fusion_candidates,
            util_before=current.util_before,
            fusion_log=current.fusion_log
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def _step_execute_fusion(self) -> Optional[SimulationState]:
        """Step 4 → 5: Execute the detected fusion."""
        current = self.get_current_state()

        if not current.fusion_candidates:
            return self._step_finalize()

        # Get the first fusion candidate
        v_a_id, v_b_id, fusion_node = current.fusion_candidates[0]

        vehicles = copy.deepcopy(current.vehicles)
        va = next(v for v in vehicles if v.vehicle_id == v_a_id)
        vb = next(v for v in vehicles if v.vehicle_id == v_b_id)

        # Determine receiver and giver
        if va.max_capacity >= vb.max_capacity:
            receiver, giver = va, vb
        else:
            receiver, giver = vb, va

        # Record state before fusion
        load_before_receiver = receiver.utilization
        load_before_giver = giver.utilization

        # Execute fusion using engine's logic
        engine = current.engine
        receiver.packages.extend(giver.packages)
        giver.packages.clear()

        depot_id = engine._nearest_depot(fusion_node)
        ret_route, _ = engine.optimizer.find_route(fusion_node, depot_id)
        giver.route = ret_route
        giver.active = False

        new_route, _ = engine.optimizer.find_route(fusion_node, receiver.destination)
        prefix = []
        for n in receiver.route:
            prefix.append(n)
            if n == fusion_node:
                break
        receiver.route = prefix + new_route[1:]

        fusion_event = {
            "receiver": receiver.vehicle_id,
            "giver": giver.vehicle_id,
            "fusion_node": fusion_node,
            "packages_transferred": len(receiver.packages),
            "util_receiver_before": load_before_receiver,
            "util_receiver_after": receiver.utilization,
            "util_giver_before": load_before_giver,
        }

        fusion_log = current.fusion_log + [fusion_event]

        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.EXECUTE_FUSION,
            description=f"Fusion executed: {giver.vehicle_id} → {receiver.vehicle_id} @ {fusion_node}",
            graph=current.graph,
            vehicles=vehicles,
            optimizer=current.optimizer,
            engine=engine,
            fusion_event=fusion_event,
            util_before=current.util_before,
            fusion_log=fusion_log
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def _step_finalize(self) -> Optional[SimulationState]:
        """Step 5 → 6: Finalize (prepare summary)."""
        current = self.get_current_state()

        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.FINALIZE,
            description="Optimization complete. All fusion events processed.",
            graph=current.graph,
            vehicles=copy.deepcopy(current.vehicles),
            optimizer=current.optimizer,
            engine=current.engine,
            util_before=current.util_before,
            fusion_log=current.fusion_log
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def _step_complete(self) -> Optional[SimulationState]:
        """Step 6 → 7: Complete."""
        current = self.get_current_state()

        state = SimulationState(
            step_index=len(self.states),
            step_type=StepType.COMPLETE,
            description="Simulation complete.",
            graph=current.graph,
            vehicles=current.vehicles,
            optimizer=current.optimizer,
            engine=current.engine,
            util_before=current.util_before,
            fusion_log=current.fusion_log
        )
        self.states.append(state)
        self.current_step_idx = len(self.states) - 1
        return state

    def step_backward(self) -> Optional[SimulationState]:
        """Go back one step in the simulation history."""
        if self.current_step_idx > 0:
            self.current_step_idx -= 1
            return self.get_current_state()
        return None

    def get_current_state(self) -> Optional[SimulationState]:
        """Get the current simulation state."""
        if 0 <= self.current_step_idx < len(self.states):
            return self.states[self.current_step_idx]
        return None

    def get_step_count(self) -> int:
        """Get total number of steps visited so far."""
        return len(self.states)

    def can_step_forward(self) -> bool:
        """Check if we can move forward."""
        current = self.get_current_state()
        if current is None:
            return False
        return current.step_type != StepType.COMPLETE

    def can_step_backward(self) -> bool:
        """Check if we can move backward."""
        return self.current_step_idx > 0

    def get_vehicle_status(self, vehicle_id: str) -> Optional[dict]:
        """Get the status of a specific vehicle in current state."""
        current = self.get_current_state()
        if current is None:
            return None

        vehicle = next((v for v in current.vehicles if v.vehicle_id == vehicle_id), None)
        if vehicle is None:
            return None

        return {
            "vehicle_id": vehicle.vehicle_id,
            "active": vehicle.active,
            "start": vehicle.start_node,
            "destination": vehicle.destination,
            "route": vehicle.route,
            "load": vehicle.current_load,
            "capacity": vehicle.max_capacity,
            "utilization": vehicle.utilization,
            "packages": len(vehicle.packages),
            "color": vehicle.color,
        }

    def get_summary(self) -> dict:
        """Get summary statistics for the current state."""
        current = self.get_current_state()
        if current is None:
            return {}

        active = [v for v in current.vehicles if v.active]
        retired = [v for v in current.vehicles if not v.active]

        avg_util_before = sum(current.util_before.values()) / len(current.util_before)
        avg_util_after = (
            sum(v.utilization for v in active) / len(active)
            if active
            else 0
        )

        return {
            "total_vehicles": len(current.vehicles),
            "active_vehicles": len(active),
            "retired_vehicles": len(retired),
            "avg_utilization_before": avg_util_before * 100,
            "avg_utilization_after": avg_util_after * 100,
            "util_improvement": (avg_util_after - avg_util_before) * 100,
            "fusion_events": len(current.fusion_log),
            "nodes_in_network": len(current.graph.nodes),
            "edges_in_network": sum(len(v) for v in current.graph.edges.values()) // 2,
        }
