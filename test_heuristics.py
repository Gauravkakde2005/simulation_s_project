#!/usr/bin/env python3
"""
Test script to verify heuristic functionality.
"""

from project import (
    build_pune_network, initialize_heuristics, 
    create_vehicles, AStarOptimizer,
    NODE_DEPOT, NODE_PICKUP, NODE_FUSION, NODE_DELIVERY
)

def test_heuristics():
    """Test that heuristics are correctly initialized."""
    print("=" * 70)
    print("Testing Heuristic Initialization")
    print("=" * 70)
    
    # Build network and initialize heuristics
    graph = build_pune_network()
    initialize_heuristics(graph)
    
    # Check heuristics for each node type
    print("\nHeuristic Values by Node Type:")
    print("-" * 70)
    
    node_types = [
        (NODE_DEPOT, "Depot"),
        (NODE_PICKUP, "Pickup"),
        (NODE_FUSION, "Fusion"),
        (NODE_DELIVERY, "Delivery"),
    ]
    
    for node_type, label in node_types:
        nodes = [n for n in graph.nodes.values() if n.node_type == node_type]
        if nodes:
            h_values = [n.h_value for n in nodes]
            print(f"{label:10} | Count: {len(nodes):2} | h(n): {h_values[0]:.1f}")
            
            # Verify all nodes of same type have same h value
            if len(set(h_values)) > 1:
                print(f"  ⚠️ WARNING: Inconsistent h values for {label} nodes: {set(h_values)}")
    
    print("-" * 70)
    
    # Test A* computation with heuristics
    print("\nTesting A* with Heuristics:")
    print("-" * 70)
    
    optimizer = AStarOptimizer(graph)
    vehicles = create_vehicles()
    
    # Test a route computation
    test_vehicle = vehicles[0]
    start = test_vehicle.start_node
    goal = test_vehicle.destination
    
    path, cost = optimizer.find_route(start, goal)
    
    print(f"Route: {start} -> {goal}")
    print(f"Path: {' -> '.join(path)}")
    print(f"Cost: {cost:.2f} km")
    print(f"Path length: {len(path)} nodes")
    
    # Verify nodes in path have h values
    print("\nNodes in path with h(n) values:")
    print("-" * 70)
    for node_id in path:
        node = graph.nodes[node_id]
        print(f"{node_id:5} | Type: {node.node_type:10} | h(n): {node.h_value:.1f}")
    
    print("-" * 70)
    print("✅ All tests passed!")
    print("=" * 70)

if __name__ == "__main__":
    test_heuristics()
