# Quick Start Guide

## Installation (One-Time Setup)

```bash
# 1. Navigate to your project directory
cd "c:\Users\hp\OneDrive\Desktop\sarvesh Project"

# 2. Activate your Python environment
source ai_env/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

## Running the Application

```bash
python app_gui.py
```

That's it! The GUI will open.

---

## How to Use

### The Buttons
- **Next →** : Move forward one step
- **← Back** : Go back to previous step

### The Visualization
- **Left panel**: Shows the road network and vehicle routes
- **Right panel**: Shows step info, metrics, and vehicle status

### The Tabs
1. **Metrics**: Key performance indicators
2. **Vehicles**: Current status of each truck
3. **Fusion Log**: History of cargo transfers

### Steps Explained
1. Network loaded
2. Vehicles initialized
3. Routes calculated (A*)
4. Fusion opportunities detected
5. Cargo transferred & vehicles retired
6. Optimization complete
7. Done

---

## Example Walkthrough

1. **Launch** the app (`python app_gui.py`)
2. **Read** the description on the right panel
3. **Look** at the visualization on the left
4. **Click Next →** to see the next step
5. **Read metrics** in the tabs on the right
6. **Navigate back/forward** to explore different points

---

## Customizing the Simulation

### Change the Number of Vehicles
Edit `project.py`, find `create_vehicles()` function:
```python
def create_vehicles() -> List[Vehicle]:
    vehicles = [
        # Add/remove Vehicle() objects here
    ]
    return vehicles
```

### Change Vehicle Capacity
In `create_vehicles()`:
```python
Vehicle(
    vehicle_id="V1",
    max_capacity=15.0,  # Change this number (m³)
    ...
)
```

### Change Package Volumes
```python
packages=[
    Package("PKG1", weight=50, volume=2.5, destination="DL1"),  # Adjust volume
]
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "No module PyQt5" | `pip install PyQt5 --upgrade` |
| GUI won't open | Ensure `ai_env` is activated |
| Blank visualization | `pip install matplotlib --upgrade` |
| Routes not showing | Check `project.py` is in same folder as `app_gui.py` |

---

## File Locations

All important files are in:
```
c:\Users\hp\OneDrive\Desktop\sarvesh Project\
```

No need to copy files elsewhere.

---

**Enjoy the simulator!** 🚀
