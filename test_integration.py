#!/usr/bin/env python3
"""
Integration test to verify that existing functionality is preserved
and heuristics are properly integrated.
"""

import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for testing

import matplotlib.pyplot as plt
from project import (
    build_pune_network, initialize_heuristics, 
    create_vehicles, AStarOptimizer, FusionEngine,
    _draw_graph_base, _node_positions
)

def test_integration():
    """Test that the VF-A* algorithm works with heuristics."""
    print("=" * 70)
    print("Integration Test: VF-A* with Heuristics")
    print("=" * 70)
    
    # Build and initialize
    graph = build_pune_network()
    initialize_heuristics(graph)
    vehicles = create_vehicles()
    optimizer = AStarOptimizer(graph)
    engine = FusionEngine(graph, optimizer)
    
    print("\n1. Initial State:")
    print("-" * 70)
    print(f"   Graph nodes: {len(graph.nodes)}")
    print(f"   Graph edges: {sum(len(edges) for edges in graph.edges.values())}")
    print(f"   Vehicles: {len(vehicles)}")
    
    active_before = sum(1 for v in vehicles if v.active)
    util_before = [v.utilization for v in vehicles]
    print(f"   Active vehicles: {active_before}")
    print(f"   Utilization: {[f'{u*100:.0f}%' for u in util_before]}")
    
    # Compute routes with A*
    print("\n2. Computing A* Routes:")
    print("-" * 70)
    for v in vehicles:
        path, cost = optimizer.find_route(v.start_node, v.destination)
        v.route = path
        print(f"   {v.vehicle_id}: {v.start_node} -> {v.destination}")
        print(f"          Path: {' -> '.join(path)}")
        print(f"          Cost: {cost:.2f} km")
    
    # Run fusion engine
    print("\n3. Running Fusion Engine:")
    print("-" * 70)
    vehicles_updated = engine.run(vehicles)
    
    active_after = sum(1 for v in vehicles_updated if v.active)
    util_after = [v.utilization for v in vehicles_updated]
    fusions = len(engine.fusion_log)
    
    print(f"   Fusions executed: {fusions}")
    print(f"   Active vehicles: {active_before} -> {active_after}")
    print(f"   Avg utilization: {sum(util_before)/len(util_before)*100:.0f}% -> {sum(util_after)/len(util_after)*100:.0f}%")
    
    if fusions > 0:
        print("\n   Fusion Events:")
        for event in engine.fusion_log:
            print(f"   - {event['giver']} -> {event['receiver']} @ {event['fusion_node']}")
    
    # Test visualization
    print("\n4. Testing Visualization:")
    print("-" * 70)
    
    fig, ax = plt.subplots(figsize=(8, 8))
    pos = _node_positions(graph)
    
    # Draw with heuristics shown
    _draw_graph_base(ax, graph, pos, title="Test with Heuristics", show_heuristics=True)
    fig.savefig('test_heuristics_visual.png', dpi=100, bbox_inches='tight')
    print("   ✓ Visualization with heuristics saved to 'test_heuristics_visual.png'")
    
    # Draw without heuristics
    fig2, ax2 = plt.subplots(figsize=(8, 8))
    _draw_graph_base(ax2, graph, pos, title="Test without Heuristics", show_heuristics=False)
    fig2.savefig('test_no_heuristics_visual.png', dpi=100, bbox_inches='tight')
    print("   ✓ Visualization without heuristics saved to 'test_no_heuristics_visual.png'")
    
    plt.close('all')
    
    # Verify all nodes have h_value attribute
    print("\n5. Verifying Node h_value Attributes:")
    print("-" * 70)
    all_have_h = all(hasattr(n, 'h_value') for n in graph.nodes.values())
    all_h_positive = all(n.h_value >= 0 for n in graph.nodes.values())
    
    if all_have_h and all_h_positive:
        print("   ✓ All nodes have valid h_value attributes")
    else:
        print("   ✗ Some nodes missing or invalid h_value")
        return False
    
    print("\n" + "=" * 70)
    print("✅ Integration test passed!")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = test_integration()
    exit(0 if success else 1)
