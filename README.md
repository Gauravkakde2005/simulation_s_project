# VF-A* Interactive Logistics Optimization Simulator

## Overview

This is an **interactive, step-by-step simulator** for the Volumetric Fusion A* (VF-A*) algorithm - a modified A* pathfinding algorithm for multi-vehicle logistics optimization with cargo fusion capabilities.

**Original Project**: Sarvesh Naik | B.Tech CSE | Vishwakarma University, Pune (2025-2026)
**Interactive Enhancement**: Adds PyQt5 GUI with step-by-step control

---

## What is VF-A*?

The VF-A* algorithm optimizes logistics delivery routes by:

1. **Finding Optimal Routes**: Each vehicle computes its optimal path using A* algorithm
2. **Detecting Fusion Nodes**: Identifies highway junctions where two vehicles' routes intersect
3. **Transferring Cargo**: If volumetric constraints allow, transfers cargo from one vehicle to another
4. **Retiring Empty Vehicles**: The "empty" vehicle is retired and returns to depot
5. **Maximizing Utilization**: Reduces empty-mile travel and improves fleet efficiency

---

## Project Structure

```
sarvesh Project/
├── project.py                    # Core VF-A* algorithm & data models
├── vfastar_interactive.py       # Step-by-step state manager
├── app_gui.py                   # PyQt5 GUI application
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

### File Descriptions

#### `project.py` (Core Algorithm)
- **Data Models**: `Node`, `Edge`, `Vehicle`, `Package`
- **LogisticsGraph**: Models the road network as a directed weighted graph
- **AStarOptimizer**: Implements A* pathfinding with Fusion Potential (Φ) awareness
- **FusionEngine**: Manages cargo transfer and vehicle retirement logic
- **Visualization Helpers**: Functions to draw graphs and routes using Matplotlib

**Key Components**:
- Pure algorithm implementation (unchanged from original)
- No GUI dependencies
- All core logic preserved

#### `vfastar_interactive.py` (State Manager)
- **StepType Enum**: Defines pipeline phases (INIT_NETWORK → COMPLETE)
- **SimulationState**: Snapshot of entire system at a given step
- **VFAStarInteractiveSimulator**: Steps through algorithm with state history

**Architecture**:
- Breaks the pipeline into discrete steps
- Maintains a history stack for undo/redo
- Tracks fusion opportunities at each step
- Provides status queries for UI updates

#### `app_gui.py` (PyQt5 GUI)
- **VFAStarGUI**: Main application window
- **Control Panel**: Next/Back buttons, step info
- **Visualization Panel**: Matplotlib canvas for dynamic rendering
- **Status Tabs**: Metrics, Vehicles, Fusion Log

**Features**:
- Real-time visualization synchronized with step
- Interactive vehicle status table
- Fusion event log with transfer details
- Performance metrics dashboard
- Dark theme styling

---

## Installation

### Prerequisites
- Python 3.7+
- Virtual environment (recommended)

### Step 1: Activate Virtual Environment

```bash
# On Windows (PowerShell)
source ai_env/bin/activate

# Or on Windows (Command Prompt)
ai_env\Scripts\activate

# On macOS/Linux
source ai_env/bin/activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install matplotlib numpy PyQt5
```

### Step 3: Verify Installation

```bash
python -c "import PyQt5; import matplotlib; print('✓ All dependencies installed')"
```

---

## Running the Application

```bash
# Option 1: Direct
python app_gui.py

# Option 2: From your terminal command
"source ai_env/bin/activate" && "python app_gui.py"

# Option 3: In Windows PowerShell
. ai_env/Scripts/Activate.ps1; python app_gui.py
```

The GUI will open with the simulation at Step 1 (Network Initialization).

---

## Using the Simulator

### Step-by-Step Interface

1. **START**: Begin at Step 1 (Network Initialized)
2. **NEXT**: Click "Next →" button to advance to the next step
3. **BACK**: Click "← Back" button to return to previous step
4. **REPEAT**: Navigate forward/backward through all 7 steps

### Step Breakdown

| Step | Phase | What Happens |
|------|-------|--------------|
| 1 | **Network Init** | Road network with 25 nodes (depots, pickups, junctions, deliveries) |
| 2 | **Vehicle Init** | 4 delivery vehicles initialized with packages |
| 3 | **Route Computation** | A* algorithm computes optimal route for each vehicle |
| 4 | **Fusion Detection** | System detects where vehicle routes intersect at fusion nodes |
| 5 | **Fusion Execution** | Cargo transferred, giving vehicle retired, routes updated |
| 6 | **Finalization** | No more fusions possible; summary prepared |
| 7 | **Complete** | Simulation finished |

### Key Controls

| Control | Action |
|---------|--------|
| **Next →** button | Advance to next algorithmic step |
| **← Back** button | Revert to previous step |
| **Metrics** tab | View KPIs (vehicles, utilization, improvement) |
| **Vehicles** tab | See status of each truck (load, route, packages) |
| **Fusion Log** tab | Review all cargo transfer events |

### Visualization

The **left panel** shows:
- **Network graph** with all nodes color-coded
- **Vehicle routes** as colored arrows (each vehicle has unique color)
- **Fusion nodes** highlighted when fusion is detected/executed
- **Step-specific info** boxes with key metrics

### Metrics & Info

**Right panel tabs**:
- **Metrics**: Total vehicles, active/retired counts, utilization before/after, fusion events
- **Vehicles**: Real-time status table (ID, Status, Load %, Route, Packages, Destination)
- **Fusion Log**: Detailed log of cargo transfers (Giver, Receiver, Node, Util Changes, Packages)

---

## Architecture & Design

### Core Algorithm Separation

The GUI **does not modify** the core VF-A* algorithm. Instead:

```
project.py (Core Logic)
    ↓
vfastar_interactive.py (State Manager)
    ↓
app_gui.py (PyQt GUI)
```

### State Management

Each step is a **complete snapshot**:
```python
SimulationState {
    graph,          # Current road network
    vehicles,       # All vehicles with current routes
    fusion_event,   # Current fusion details (if any)
    fusion_log,     # History of all fusions executed
    ...
}
```

### Stepping Logic

```
Step 1: INIT_NETWORK ──next──> Step 2: INIT_VEHICLES ──next──> Step 3: COMPUTE_ROUTES
                                                                        ↓
Step 6: FINALIZE <──────---- Step 5: EXECUTE_FUSION <──── Step 4: DETECT_FUSION
```

**Note**: Steps 4-5 may loop if multiple fusions are pending.

---

## Example Interaction Flow

1. **Start App**: User sees Step 1 (Network Initialized)
   - Map shows 25 nodes (2 depots, 5 pickups, 6 fusion junctions, 12 deliveries)

2. **Click Next**: Advance to Step 2 (Vehicles Initialized)
   - 4 vehicles shown at their starting positions
   - Metrics tab shows total vehicle count

3. **Click Next**: Advance to Step 3 (Routes Computed)
   - Each vehicle's A* path displayed as colored arrows
   - Vehicles tab shows routes and utilization

4. **Click Next**: Advance to Step 4 (Fusion Detected)
   - Highlighter shows first fusion opportunity
   - Metrics shows "1 fusion opportunity detected"

5. **Click Next**: Advance to Step 5 (Fusion Executed)
   - Cargo transferred visually
   - Giving vehicle marked as retired (grey color)
   - Vehicles table updated; Fusion Log populated

6. **Click Next**: Return to Step 4 (Check for more fusions)
   - If more fusions exist, repeat steps 4-5
   - Otherwise, advance to Step 6 (Finalization)

7. **Back Button**: Return to any previous step
   - State fully restored
   - All visualizations re-rendered

---

## Customization

### Changing the Network

Edit `build_pune_network()` in `project.py`:
```python
def build_pune_network() -> LogisticsGraph:
    G = LogisticsGraph()
    # Add your nodes and edges
    G.add_node(Node("NEW_NODE", NODE_DELIVERY, x=5.0, y=5.0))
    G.add_edge("A", "NEW_NODE", distance=2.5, traffic=1.1)
    return G
```

### Changing Vehicles

Edit `create_vehicles()` in `project.py`:
```python
def create_vehicles() -> List[Vehicle]:
    vehicles = [
        Vehicle(
            vehicle_id="V_CUSTOM",
            start_node="P1",
            destination="DL1",
            max_capacity=15.0,  # Increase capacity
            packages=[
                Package("PKG1", weight=50, volume=2.0, destination="DL1"),
                # Add more packages
            ]
        )
    ]
    return vehicles
```

### Changing Colors

Edit `PALETTE` in `project.py`:
```python
PALETTE = {
    NODE_PICKUP: "#3B82F6",    # Blue
    NODE_DELIVERY: "#22C55E",  # Green
    # Change as needed
}
```

---

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'PyQt5'"

**Solution**:
```bash
pip install PyQt5 --upgrade
```

### Issue: "No module named 'project'"

**Solution**: Ensure `project.py` is in the same directory as `app_gui.py`

### Issue: GUI appears but visualization is empty

**Solution**: 
```bash
pip install matplotlib --upgrade
```

### Issue: Application crashes on "Next" button

**Solution**: 
```bash
pip install numpy --upgrade
```

---

## Performance Notes

- **Network Computation**: O(V log V) for A* with Euclidean heuristic
- **Fusion Detection**: O(V²) pairwise vehicle comparison per step
- **Memory**: ~10-50 MB total (small network, 25 nodes)
- **Visualization**: ~200ms per frame at 80 DPI

Steps 4-5 may iterate multiple times if cascading fusions occur.

---

## Files Generated

Current version saves data in-memory. To enable file export, uncomment in `app_gui.py`:

```python
# Planned: Route export as CSV
# Planned: Fusion event JSON report
# Planned: Final visualization PNG save
```

---

## License

Original VF-A* Algorithm: Sarvesh Naik | Vishwakarma University, Pune
Interactive Enhancement: Educational Use

---

## Author Notes

### What Makes This Interactive

1. **Step-by-Step Control**: Every algorithmic phase is a discrete, pausable step
2. **State History**: Full undo/redo with complete state restoration
3. **Real-Time Visualization**: Matplotlib renders synchronized with step
4. **Detailed Logging**: Metrics, vehicle status, fusion events all tracked
5. **UI Feedback**: Buttons disable when unavailable; labels show progress

### Design Decisions

- **Core Logic Untouched**: All modifications in `vfastar_interactive.py` & `app_gui.py`
- **PyQt5 for GUI**: Native look, good performance, easy deployment
- **State Snapshots**: Simpler than event logs; full restore capability
- **Matplotlib for Visualization**: Integrates cleanly with PyQt5; good for dynamic updates

---

## Contact & Feedback

For issues or suggestions, document the step number and exact action that caused it.

**Happy Optimizing!** 🚚📦✨
