"""
================================================================================
Interactive PyQt GUI for VF-A* Logistics Optimization
================================================================================

This is the main application. Run with:
    python app_gui.py

Or from the terminal:
    "source ai_env/bin/activate" && "python app_gui.py"

Features:
  • Step-by-step simulation with Next/Back buttons
  • Real-time visualization of vehicle routes and fusion events
  • Interactive vehicle status panel
  • Live metrics and summary dashboard
  • Detailed fusion event log

Author: Interactive Enhancement | Original: Sarvesh Naik
================================================================================
"""

import sys
import copy
from typing import Optional
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFrame, QScrollArea, QGridLayout, QTabWidget,
    QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor

from vfastar_interactive import VFAStarInteractiveSimulator, StepType
from project import PALETTE, NODE_DEPOT, NODE_PICKUP, NODE_FUSION, NODE_DELIVERY, _draw_graph_base, _draw_route


class VFAStarGUI(QMainWindow):
    """Main GUI window for interactive VF-A* visualization."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("VF-A* Logistics Optimization - Interactive Simulator")
        self.setGeometry(100, 100, 1600, 900)
        self.setStyleSheet(self._get_stylesheet())

        # Initialize simulator
        self.simulator = VFAStarInteractiveSimulator()

        # Setup UI
        self._setup_ui()
        self._update_visualization()

    def _setup_ui(self):
        """Setup the complete user interface."""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        main_layout = QHBoxLayout()
        main_widget.setLayout(main_layout)

        # ── Left Panel: Visualization ───────────────────────────────────────
        left_panel = self._create_visualization_panel()
        main_layout.addWidget(left_panel, stretch=2)

        # ── Right Panel: Controls & Info ────────────────────────────────────
        right_panel = self._create_control_panel()
        main_layout.addWidget(right_panel, stretch=1)

    def _create_visualization_panel(self) -> QFrame:
        """Create the matplotlib visualization panel."""
        panel = QFrame()
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # Create matplotlib figure
        self.figure = Figure(figsize=(10, 8), dpi=80)
        self.figure.patch.set_facecolor(PALETTE["bg"])
        self.canvas = FigureCanvas(self.figure)

        layout.addWidget(self.canvas)
        return panel

    def _create_control_panel(self) -> QFrame:
        """Create the control panel with buttons and metrics."""
        panel = QFrame()
        panel.setStyleSheet(f"background-color: {PALETTE['panel']}; border-radius: 5px;")
        layout = QVBoxLayout()
        panel.setLayout(layout)

        # ── Title ───────────────────────────────────────────────────────────
        title = QLabel("VF-A* Simulator")
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title.setStyleSheet(f"color: {PALETTE['text']};")
        layout.addWidget(title)

        # ── Step Info ───────────────────────────────────────────────────────
        self.step_label = QLabel()
        self.step_label.setStyleSheet(f"color: {PALETTE['subtext']}; font-size: 10px;")
        layout.addWidget(self.step_label)

        self.description_label = QLabel()
        self.description_label.setStyleSheet(f"color: {PALETTE['text']}; font-weight: bold; font-size: 9px;")
        self.description_label.setWordWrap(True)
        layout.addWidget(self.description_label)

        # Separator
        sep1 = QFrame()
        sep1.setStyleSheet(f"background-color: {PALETTE['bg']}; height: 2px;")
        sep1.setMaximumHeight(2)
        layout.addWidget(sep1)

        # ── Control Buttons ─────────────────────────────────────────────────
        button_layout = QHBoxLayout()

        self.btn_back = QPushButton("← Back")
        self.btn_back.clicked.connect(self._on_back_clicked)
        self.btn_back.setStyleSheet(self._get_button_style("#EF4444"))
        button_layout.addWidget(self.btn_back)

        self.btn_next = QPushButton("Next →")
        self.btn_next.clicked.connect(self._on_next_clicked)
        self.btn_next.setStyleSheet(self._get_button_style("#10B981"))
        button_layout.addWidget(self.btn_next)

        layout.addLayout(button_layout)

        # Separator
        sep2 = QFrame()
        sep2.setStyleSheet(f"background-color: {PALETTE['bg']}; height: 2px;")
        sep2.setMaximumHeight(2)
        layout.addWidget(sep2)

        # ── Tabs: Metrics | Vehicles | Fusions ──────────────────────────────
        tabs = QTabWidget()
        tabs.setStyleSheet(self._get_tab_style())

        # Tab 1: Metrics
        metrics_widget = self._create_metrics_tab()
        tabs.addTab(metrics_widget, "Metrics")

        # Tab 2: Vehicles
        vehicles_widget = self._create_vehicles_tab()
        tabs.addTab(vehicles_widget, "Vehicles")

        # Tab 3: Fusion Log
        fusion_widget = self._create_fusion_tab()
        tabs.addTab(fusion_widget, "Fusion Log")

        layout.addWidget(tabs, stretch=1)

        self.metrics_frame = metrics_widget
        self.vehicles_table = vehicles_widget
        self.fusion_table = fusion_widget

        return panel

    def _create_metrics_tab(self) -> QFrame:
        """Create the metrics dashboard tab."""
        frame = QFrame()
        layout = QGridLayout()
        frame.setLayout(layout)

        self.metrics_labels = {}
        metrics = [
            ("Total Vehicles", "total_vehicles"),
            ("Active Vehicles", "active_vehicles"),
            ("Retired Vehicles", "retired_vehicles"),
            ("Avg Util Before", "avg_utilization_before"),
            ("Avg Util After", "avg_utilization_after"),
            ("Improvement", "util_improvement"),
            ("Fusion Events", "fusion_events"),
            ("Network Nodes", "nodes_in_network"),
        ]

        for idx, (label_text, key) in enumerate(metrics):
            row = idx // 2
            col = (idx % 2) * 2

            label = QLabel(label_text)
            label.setStyleSheet(f"color: {PALETTE['subtext']}; font-size: 9px;")
            layout.addWidget(label, row, col)

            value = QLabel("—")
            value.setStyleSheet(f"color: {PALETTE['text']}; font-size: 11px; font-weight: bold;")
            self.metrics_labels[key] = value
            layout.addWidget(value, row, col + 1)

        layout.setSpacing(8)
        return frame

    def _create_vehicles_tab(self) -> QTableWidget:
        """Create the vehicles status table."""
        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["Vehicle", "Status", "Load %", "Route", "Packages", "Dest"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        table.setStyleSheet(self._get_table_style())
        return table

    def _create_fusion_tab(self) -> QTableWidget:
        """Create the fusion events log table."""
        table = QTableWidget()
        table.setColumnCount(5)
        table.setHorizontalHeaderLabels(["Giver", "Receiver", "Node", "Util Before→After", "Packages"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        table.setStyleSheet(self._get_table_style())
        return table

    def _on_next_clicked(self):
        """Handle Next button click."""
        if self.simulator.can_step_forward():
            self.simulator.step_forward()
            self._update_visualization()

    def _on_back_clicked(self):
        """Handle Back button click."""
        if self.simulator.can_step_backward():
            self.simulator.step_backward()
            self._update_visualization()

    def _update_visualization(self):
        """Update the entire visualization and info panels."""
        state = self.simulator.get_current_state()
        if state is None:
            return

        # Update visualization
        self._draw_current_step(state)

        # Update labels
        step_num = self.simulator.current_step_idx + 1
        total_steps = self.simulator.get_step_count()
        self.step_label.setText(f"Step {step_num}/{total_steps}")
        self.description_label.setText(state.description)

        # Update metrics
        self._update_metrics()

        # Update tables
        self._update_vehicles_table(state)
        self._update_fusion_table(state)

        # Update button states
        self.btn_next.setEnabled(self.simulator.can_step_forward())
        self.btn_back.setEnabled(self.simulator.can_step_backward())

    def _draw_current_step(self, state):
        """Draw the visualization for the current step."""
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        graph = state.graph
        pos = {nid: (n.x, n.y) for nid, n in graph.nodes.items()}

        # Draw base network
        _draw_graph_base(ax, graph, pos, title="", alpha_edges=0.3)

        # Visualization depends on step type
        if state.step_type == StepType.INIT_NETWORK:
            ax.set_title("Step 1: Network Initialized", color=PALETTE["text"], fontsize=10, fontweight="bold")

        elif state.step_type == StepType.INIT_VEHICLES:
            ax.set_title("Step 2: Vehicles Initialized", color=PALETTE["text"], fontsize=10, fontweight="bold")
            # Highlight vehicle start positions
            for v in state.vehicles:
                if v.start_node in pos:
                    sx, sy = pos[v.start_node]
                    ax.scatter([sx], [sy], s=250, c=v.color, marker="s", zorder=6, edgecolors="white", linewidths=1)

        elif state.step_type == StepType.COMPUTE_ROUTES:
            ax.set_title("Step 3: A* Routes Computed", color=PALETTE["text"], fontsize=10, fontweight="bold")
            for v in state.vehicles:
                _draw_route(ax, v.route, pos, v.color, lw=2.5, alpha=0.8)

        elif state.step_type == StepType.DETECT_FUSION:
            ax.set_title(f"Step 4: Fusion Opportunities Detected ({len(state.fusion_candidates)})", 
                        color=PALETTE["text"], fontsize=10, fontweight="bold")
            for v in state.vehicles:
                _draw_route(ax, v.route, pos, v.color, lw=2.0, alpha=0.6)
            
            # Highlight first fusion candidate
            if state.fusion_candidates:
                v_a_id, v_b_id, fusion_node = state.fusion_candidates[0]
                fx, fy = pos[fusion_node]
                ax.scatter([fx], [fy], s=500, c=PALETTE[NODE_FUSION], marker="*", zorder=7, edgecolors="white", linewidths=1.5)
                ax.annotate(f"⚡ {fusion_node}", xy=(fx, fy), xytext=(fx + 0.5, fy + 0.5),
                           fontsize=9, color=PALETTE[NODE_FUSION], fontweight="bold", zorder=8)

        elif state.step_type == StepType.EXECUTE_FUSION:
            ax.set_title(f"Step 5: Fusion Executed", color=PALETTE["text"], fontsize=10, fontweight="bold")
            event = state.fusion_event
            if event:
                receiver_v = next(v for v in state.vehicles if v.vehicle_id == event["receiver"])
                giver_v = next(v for v in state.vehicles if v.vehicle_id == event["giver"])

                _draw_route(ax, receiver_v.route, pos, receiver_v.color, lw=2.8, alpha=0.9)
                _draw_route(ax, giver_v.route, pos, PALETTE["retired"], lw=1.8, alpha=0.6)

                fx, fy = pos[event["fusion_node"]]
                ax.scatter([fx], [fy], s=500, c=PALETTE[NODE_FUSION], marker="*", zorder=7, edgecolors="white", linewidths=1.5)
                ax.annotate(f"✓ {event['fusion_node']}", xy=(fx, fy), xytext=(fx + 0.5, fy + 0.5),
                           fontsize=9, color="#10B981", fontweight="bold", zorder=8)

                # Info box
                info = (f"{event['giver']} → {event['receiver']} @ {event['fusion_node']}\n"
                       f"{event['util_receiver_before']*100:.0f}% → {event['util_receiver_after']*100:.0f}%")
                ax.text(0.02, 0.98, info, transform=ax.transAxes, fontsize=8, 
                       color=PALETTE["text"], verticalalignment="top",
                       bbox=dict(boxstyle="round,pad=0.5", facecolor=PALETTE["panel"], edgecolor="none", alpha=0.9))

        elif state.step_type == StepType.FINALIZE:
            ax.set_title("Step 6: Optimization Complete", color=PALETTE["text"], fontsize=10, fontweight="bold")
            active = [v for v in state.vehicles if v.active]
            retired = [v for v in state.vehicles if not v.active]

            for v in active:
                _draw_route(ax, v.route, pos, v.color, lw=2.8, alpha=0.9)
            
            for v in retired:
                _draw_route(ax, v.route, pos, PALETTE["retired"], lw=1.5, alpha=0.5)

            # Summary box
            summary = (f"Active: {len(active)}/{len(state.vehicles)}\n"
                      f"Fusions: {len(state.fusion_log)}")
            ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=8,
                   color=PALETTE["text"], verticalalignment="top",
                   bbox=dict(boxstyle="round,pad=0.5", facecolor=PALETTE["panel"], edgecolor="none", alpha=0.9))

        self.canvas.draw()

    def _update_metrics(self):
        """Update the metrics display."""
        summary = self.simulator.get_summary()
        for key, label_widget in self.metrics_labels.items():
            if key in summary:
                value = summary[key]
                if isinstance(value, float):
                    text = f"{value:.1f}%"
                else:
                    text = str(value)
                label_widget.setText(text)

    def _update_vehicles_table(self, state):
        """Update the vehicles status table."""
        self.vehicles_table.setRowCount(len(state.vehicles))

        for row, v in enumerate(state.vehicles):
            # Vehicle ID
            item = QTableWidgetItem(v.vehicle_id)
            item.setForeground(QColor(v.color))
            self.vehicles_table.setItem(row, 0, item)

            # Status
            status = "✓ ACTIVE" if v.active else "↩ RETIRED"
            item = QTableWidgetItem(status)
            item.setForeground(QColor("#10B981" if v.active else PALETTE["retired"]))
            self.vehicles_table.setItem(row, 1, item)

            # Load %
            item = QTableWidgetItem(f"{v.utilization*100:.0f}%")
            self.vehicles_table.setItem(row, 2, item)

            # Route
            route_str = " → ".join(v.route[:3]) + ("..." if len(v.route) > 3 else "")
            item = QTableWidgetItem(route_str)
            item.setForeground(QColor(PALETTE["subtext"]))
            self.vehicles_table.setItem(row, 3, item)

            # Packages
            item = QTableWidgetItem(str(len(v.packages)))
            self.vehicles_table.setItem(row, 4, item)

            # Destination
            item = QTableWidgetItem(v.destination)
            self.vehicles_table.setItem(row, 5, item)

    def _update_fusion_table(self, state):
        """Update the fusion events table."""
        self.fusion_table.setRowCount(len(state.fusion_log))

        for row, event in enumerate(state.fusion_log):
            items = [
                event["giver"],
                event["receiver"],
                event["fusion_node"],
                f"{event['util_receiver_before']*100:.0f}→{event['util_receiver_after']*100:.0f}%",
                str(event["packages_transferred"]),
            ]

            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setForeground(QColor(PALETTE["text"]))
                self.fusion_table.setItem(row, col, item)

    def _get_stylesheet(self) -> str:
        """Get the global stylesheet for the application."""
        return f"""
        QMainWindow {{
            background-color: {PALETTE['bg']};
        }}
        QWidget {{
            background-color: {PALETTE['bg']};
            color: {PALETTE['text']};
        }}
        QFrame {{
            background-color: {PALETTE['panel']};
            border: 1px solid {PALETTE['bg']};
            border-radius: 4px;
        }}
        QLabel {{
            color: {PALETTE['text']};
        }}
        QTabWidget::pane {{
            border: none;
        }}
        QTabBar::tab {{
            background-color: {PALETTE['bg']};
            color: {PALETTE['text']};
            padding: 6px 20px;
            border: none;
        }}
        QTabBar::tab:selected {{
            background-color: {PALETTE['panel']};
            border-bottom: 2px solid #10B981;
        }}
        QTableWidget {{
            background-color: {PALETTE['bg']};
            gridline-color: {PALETTE['panel']};
            border: none;
        }}
        QTableWidget::item {{
            padding: 4px;
        }}
        QHeaderView::section {{
            background-color: {PALETTE['panel']};
            color: {PALETTE['text']};
            padding: 4px;
            border: none;
        }}
        QScrollBar:vertical {{
            background-color: {PALETTE['bg']};
            width: 10px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {PALETTE['panel']};
            border-radius: 5px;
        }}
        """

    def _get_button_style(self, color: str) -> str:
        """Get stylesheet for a button."""
        return f"""
        QPushButton {{
            background-color: {color};
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px 16px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {self._lighten_color(color)};
        }}
        QPushButton:pressed {{
            background-color: {self._darken_color(color)};
        }}
        QPushButton:disabled {{
            background-color: {PALETTE['panel']};
            color: {PALETTE['subtext']};
        }}
        """

    def _get_tab_style(self) -> str:
        """Get stylesheet for tabs."""
        return f"""
        QTabWidget {{
            background-color: {PALETTE['bg']};
            border: none;
        }}
        QTabBar {{
            background-color: {PALETTE['bg']};
        }}
        """

    def _get_table_style(self) -> str:
        """Get stylesheet for tables."""
        return f"""
        QTableWidget {{
            background-color: {PALETTE['bg']};
            gridline-color: {PALETTE['panel']};
        }}
        QTableWidget::item {{
            background-color: {PALETTE['panel']};
            padding: 4px;
        }}
        QHeaderView::section {{
            background-color: {PALETTE['panel']};
            color: {PALETTE['text']};
            padding: 4px;
            border: none;
            font-weight: bold;
        }}
        """

    @staticmethod
    def _lighten_color(hex_color: str, factor: float = 1.2) -> str:
        """Lighten a hex color."""
        hex_color = hex_color.lstrip("#")
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(min(255, int(c * factor)) for c in rgb)
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

    @staticmethod
    def _darken_color(hex_color: str, factor: float = 0.8) -> str:
        """Darken a hex color."""
        hex_color = hex_color.lstrip("#")
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        rgb = tuple(int(c * factor) for c in rgb)
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def main():
    """Entry point for the application."""
    print("\n" + "=" * 70)
    print("  VF-A* Interactive Simulator")
    print("  Sarvesh Naik | Vishwakarma University, Pune")
    print("=" * 70)
    print("\nStarting PyQt5 GUI Application...")
    
    app = QApplication(sys.argv)
    window = VFAStarGUI()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
