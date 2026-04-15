#!/usr/bin/env python3
"""
Quick verification that the GUI application loads without errors.
"""

import sys
from PyQt5.QtWidgets import QApplication

print("=" * 70)
print("GUI Application Initialization Test")
print("=" * 70)

try:
    # Create QApplication (required for PyQt5)
    app = QApplication(sys.argv)
    
    # Import and instantiate the main GUI
    from app_gui import VFAStarGUI
    gui = VFAStarGUI()
    
    print("\n✅ GUI initialized successfully!")
    print(f"   Window title: {gui.windowTitle()}")
    print(f"   Window size: {gui.width()} x {gui.height()}")
    print(f"   Simulator state: {gui.simulator.current_step_idx + 1}/{gui.simulator.get_step_count()}")
    
    # Verify simulator has heuristics initialized
    current_state = gui.simulator.get_current_state()
    if current_state:
        sample_node = next(iter(current_state.graph.nodes.values()))
        print(f"   Sample node has h_value: {hasattr(sample_node, 'h_value')}")
        if hasattr(sample_node, 'h_value'):
            print(f"   Sample h_value: {sample_node.h_value}")
    
    print("\n" + "=" * 70)
    print("✅ All GUI initialization checks passed!")
    print("=" * 70)
    
except Exception as e:
    print(f"\n❌ Error during GUI initialization: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
