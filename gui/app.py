"""PySide6 desktop interface for sequential warehouse deliveries."""

import sys
from PySide6.QtCore import QEasingCurve, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from .prolog_client import PrologClient, PrologError
from .warehouse_view import PRODUCT_COLORS, WarehouseView, title


STYLE = """
QWidget { color: #243745; font-family: "Segoe UI"; font-size: 13px; }
QMainWindow, QWidget#central { background: #edf1f4; }
QFrame#header { background: #172f3b; border-radius: 12px; }
QLabel#brand { color: white; font-size: 24px; font-weight: 700; }
QLabel#subtitle { color: #b8ced6; font-size: 12px; }
QLabel#connected { color: #b9f3d8; background: #245047; border-radius: 12px; padding: 7px 12px; }
QFrame#panel, QFrame#metric, QFrame#inventory { background: white; border: 1px solid #dce4e8; border-radius: 12px; }
QLabel#section { font-size: 16px; font-weight: 700; }
QLabel#field { color: #647784; font-size: 12px; font-weight: 600; }
QLabel#metricValue { font-size: 21px; font-weight: 700; color: #203b48; }
QLabel#metricCaption { color: #667c89; font-size: 11px; font-weight: 600; }
QLabel#legend { color: #617685; font-size: 12px; }
QLabel#status { color: #39545f; font-size: 13px; }
QLabel#stateTerm { color: #536d7b; font-family: "Consolas"; font-size: 11px; }
QPushButton { background: #f0f4f6; color: #294652; border: 1px solid #dce5e9; border-radius: 7px; padding: 8px 12px; font-weight: 600; }
QPushButton:hover { background: #e0eaee; }
QPushButton:pressed { background: #d5e2e7; }
QPushButton:disabled { color: #9aacb5; background: #f3f6f7; border-color: #e3eaed; }
QPushButton#primary { background: #007e83; color: white; border: none; padding: 11px 14px; }
QPushButton#primary:hover { background: #006c70; }
QPushButton#primary:disabled { background: #a5c7c8; color: #f5f9f9; }
QComboBox { background: #f8fafb; border: 1px solid #d6e1e6; border-radius: 7px; padding: 7px 10px; min-height: 19px; }
QComboBox:hover { border-color: #7ea3af; }
QComboBox QAbstractItemView { background: white; selection-background-color: #007e83; }
QCheckBox { color: #526b78; spacing: 6px; font-size: 12px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #abbcc5; border-radius: 4px; background: white; }
QCheckBox::indicator:checked { background: #c3583e; border: 1px solid #a9432e; }
QListWidget { background: #f5f8f9; border: 1px solid #e0e8ec; border-radius: 7px; outline: none; font-family: "Consolas"; font-size: 13px; }
QListWidget::item { padding: 7px 8px; border-bottom: 1px solid #e7eef1; }
QListWidget::item:selected { background: #dceef0; color: #006c70; }
QGraphicsView { border: 0; background: #eef1f4; }
"""


def text(value, object_name=""):
    result = QLabel(value)
    if object_name:
        result.setObjectName(object_name)
    return result


def button(value, callback, primary=False):
    result = QPushButton(value)
    result.setCursor(Qt.CursorShape.PointingHandCursor)
    result.clicked.connect(callback)
    if primary:
        result.setObjectName("primary")
    return result


def panel(name="panel"):
    result = QFrame()
    result.setObjectName(name)
    return result


def select_choices(choices):
    selector = QComboBox()
    for name, value in choices:
        selector.addItem(name, value)
    return selector


class WarehouseWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.prolog = PrologClient()
        self.world = self.prolog.request("map")
        self.state = self.world["state"]
        self.steps = []
        self.step_index = 0
        self.playing = False
        self.in_flight = False
        self.has_request = False
        self.route_boxes = {}
        self.inventory_labels = {}

        self.animation = QVariantAnimation(self)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.finished.connect(self.finish_step)
        self.next_timer = QTimer(self)
        self.next_timer.setSingleShot(True)
        self.next_timer.timeout.connect(self.advance)

        self.setWindowTitle("Smart Warehouse Robot")
        self.resize(1320, 870)
        self.setMinimumSize(1050, 720)
        self.build_interface()
        self.refresh()
        self.set_status("Choose a product to generate a delivery plan.")

    def build_interface(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(18, 16, 18, 12)
        outer.setSpacing(13)

        header = panel("header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(22, 15, 22, 15)
        brand = QVBoxLayout()
        brand.setSpacing(3)
        brand.addWidget(text("Smart Warehouse Robot", "brand"))
        brand.addWidget(text("Sequential delivery simulator  •  Logic Programming", "subtitle"))
        header_layout.addLayout(brand)
        header_layout.addStretch()
        header_layout.addWidget(text("●  SWI-Prolog connected", "connected"))
        outer.addWidget(header)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.location_value = self.make_metric(metrics, "ROBOT LOCATION")
        self.carry_value = self.make_metric(metrics, "CARRYING")
        self.delivery_value = self.make_metric(metrics, "PRODUCTS DELIVERED")
        self.progress_value = self.make_metric(metrics, "PLAN PROGRESS")
        outer.addLayout(metrics)

        body = QHBoxLayout()
        body.setSpacing(13)
        body.addWidget(self.build_warehouse_panel(), 1)
        body.addWidget(self.build_controls())
        outer.addLayout(body, 1)
        self.status_label = text("", "status")
        self.status_label.setMinimumHeight(25)
        outer.addWidget(self.status_label)

    def make_metric(self, parent, caption):
        widget = panel("metric")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(14, 9, 14, 10)
        layout.setSpacing(2)
        layout.addWidget(text(caption, "metricCaption"))
        value = text("—", "metricValue")
        layout.addWidget(value)
        parent.addWidget(widget, 1)
        return value

    def build_warehouse_panel(self):
        widget = panel()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(13, 12, 13, 12)
        layout.setSpacing(9)
        header = QHBoxLayout()
        header.addWidget(text("Warehouse floor", "section"))
        header.addStretch()
        self.view = WarehouseView(self.world)
        self.animation.valueChanged.connect(self.view.move_robot)
        header.addWidget(button("−", lambda: self.view.zoom(1 / 1.2)))
        header.addWidget(button("Fit", self.view.fit_floor))
        header.addWidget(button("+", lambda: self.view.zoom(1.2)))
        layout.addLayout(header)
        layout.addWidget(self.view, 1)
        legend = QHBoxLayout()
        for label, color in (
            ("● Robot", "#007e83"), ("━ Planned route", "#2676c3"),
            ("┄ Open route", "#8397a3"), ("× Closed route", "#c3583e"),
        ):
            item = text(label, "legend")
            item.setStyleSheet(f"color: {color};")
            legend.addWidget(item)
        legend.addStretch()
        layout.addLayout(legend)
        layout.addWidget(self.build_inventory())
        self.state_term = text("", "stateTerm")
        self.state_term.setWordWrap(True)
        layout.addWidget(self.state_term)
        return widget

    def build_inventory(self):
        widget = panel("inventory")
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(12)
        layout.addWidget(text("Inventory", "section"))
        for product in self.world["products"]:
            group = QVBoxLayout()
            group.setSpacing(2)
            name = text("■ " + title(product), "field")
            name.setStyleSheet(f"color: {PRODUCT_COLORS[product]}; font-weight: 700;")
            group.addWidget(name)
            location = text("—", "legend")
            group.addWidget(location)
            layout.addLayout(group, 1)
            self.inventory_labels[product] = location
        return widget

    def build_controls(self):
        widget = panel()
        widget.setFixedWidth(345)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        layout.addWidget(text("Delivery request", "section"))
        request = QGridLayout()
        request.setHorizontalSpacing(10)
        request.setVerticalSpacing(4)
        request.addWidget(text("Target product", "field"), 0, 0)
        request.addWidget(text("Reset robot to", "field"), 0, 1)
        self.target = select_choices((title(p), p) for p in self.world["products"])
        self.target.currentIndexChanged.connect(self.target_changed)
        self.start = select_choices((title(p), p) for p in self.world["places"])
        request.addWidget(self.target, 1, 0)
        request.addWidget(self.start, 1, 1)
        request.setColumnStretch(0, 1)
        request.setColumnStretch(1, 1)
        layout.addLayout(request)
        self.compute_button = button("Compute plan", self.compute_plan, True)
        layout.addWidget(self.compute_button)

        layout.addWidget(text("Route closures", "section"))
        closures = QGridLayout()
        closures.setHorizontalSpacing(6)
        closures.setVerticalSpacing(5)
        for index, route in enumerate(self.world["routes"]):
            a, b = route
            box = QCheckBox(f"{title(a)} – {title(b)}")
            box.setToolTip(f"Close the route between {title(a)} and {title(b)}")
            box.toggled.connect(self.route_changed)
            closures.addWidget(box, index // 2, index % 2)
            self.route_boxes[tuple(route)] = box
        layout.addLayout(closures)

        plan_header = QHBoxLayout()
        plan_header.addWidget(text("Action plan", "section"))
        plan_header.addStretch()
        self.plan_summary = text("0 steps", "field")
        plan_header.addWidget(self.plan_summary)
        layout.addLayout(plan_header)
        self.plan_list = QListWidget()
        self.plan_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.plan_list.setMinimumHeight(65)
        self.plan_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.plan_list, 1)

        playback = QHBoxLayout()
        self.play_button = button("Play", self.toggle_play, True)
        self.step_button = button("Next step", self.step_once)
        playback.addWidget(self.play_button, 1)
        playback.addWidget(self.step_button, 1)
        layout.addLayout(playback)
        controls = QHBoxLayout()
        controls.addWidget(text("Speed", "field"))
        self.speed = select_choices([("0.5×", 0.5), ("1×", 1.0), ("2×", 2.0)])
        self.speed.setCurrentIndex(1)
        controls.addWidget(self.speed)
        controls.addStretch()
        controls.addWidget(button("Reset", self.reset_warehouse))
        layout.addLayout(controls)
        return widget

    def closed_routes(self):
        return [route for route, box in self.route_boxes.items() if box.isChecked()]

    def set_status(self, message, error=False):
        self.status_label.setText(("⚠  " if error else "•  ") + message)
        self.status_label.setStyleSheet("color: #ac4b37;" if error else "color: #39545f;")

    def update_controls(self):
        remaining = self.step_index < len(self.steps)
        self.compute_button.setEnabled(not self.playing and not self.in_flight)
        self.play_button.setText("Pause" if self.playing else "Play")
        self.play_button.setEnabled(self.playing or (remaining and not self.in_flight))
        self.step_button.setEnabled(remaining and not self.playing and not self.in_flight)

    def refresh(self):
        self.location_value.setText(title(self.state["robot"]))
        self.carry_value.setText(title(self.state["carrying"]))
        delivered = sum(location == "shipping" for location in self.state["products"].values())
        self.delivery_value.setText(f"{delivered} / {len(self.world['products'])}")
        self.progress_value.setText(f"{self.step_index} / {len(self.steps)}")
        for product, location in self.state["products"].items():
            self.inventory_labels[product].setText("Delivered" if location == "shipping" else title(location))
        locations = ", ".join(f"{product}-{location}" for product, location in self.state["products"].items())
        self.state_term.setText(f"state({self.state['robot']}, {self.state['carrying']}, [{locations}])")
        self.plan_summary.setText(f"{len(self.steps)} actions")
        self.draw_snapshot()
        self.update_controls()

    def draw_snapshot(self):
        # Highlight the remaining movement actions already returned by Prolog.
        route = set()
        position = self.state["robot"]
        for step in self.steps[self.step_index:]:
            if step["kind"] == "move":
                target = step["state"]["robot"]
                route.add(frozenset((position, target)))
                position = target
        self.view.set_snapshot(self.state, self.closed_routes(), route)

    def cancel_plan(self):
        self.animation.stop()
        self.next_timer.stop()
        self.playing = self.in_flight = False
        self.steps = []
        self.step_index = 0
        self.plan_list.clear()
        self.refresh()

    def target_changed(self):
        self.has_request = False
        self.cancel_plan()
        self.set_status("Target changed. Compute a plan from the current robot state.")

    def route_changed(self):
        # A route change invalidates any old plan. Prolog recomputes from the committed state.
        if self.has_request:
            self.compute_plan()
        else:
            self.cancel_plan()
            self.set_status("Route map updated. Compute a plan when ready.")

    def reset_warehouse(self):
        try:
            initial = self.prolog.request("reset", robot=self.start.currentData())
        except PrologError as error:
            self.set_status(str(error), True)
            return
        self.state = initial["state"]
        self.has_request = False
        for box in self.route_boxes.values():
            box.blockSignals(True)
            box.setChecked(False)
            box.blockSignals(False)
        self.cancel_plan()
        self.set_status("Warehouse reset. Products are back in storage and all routes are open.")

    def compute_plan(self):
        self.cancel_plan()
        self.has_request = True
        try:
            response = self.prolog.request(
                "plan", product=self.target.currentData(), state=self.state, closed=self.closed_routes()
            )
        except PrologError as error:
            self.set_status(str(error), True)
            return
        status = response["status"]
        if status != "found":
            message = {"no_path": "No route reaches the delivery goal.", "invalid_state": "Invalid robot state.",
                       "invalid_product": "Unknown target product."}.get(status, status)
            self.set_status(message, True)
            return
        self.steps = response["steps"]
        for number, step in enumerate(self.steps, 1):
            self.plan_list.addItem(QListWidgetItem(f"{number:02}.  {step['term']}"))
        self.refresh()
        self.set_status(f"Shortest plan found. {len(self.steps)} actions."
                        if self.steps else "The selected product is already delivered.")

    def toggle_play(self):
        self.playing = not self.playing
        self.next_timer.stop()
        if self.playing and not self.in_flight:
            self.advance()
        else:
            self.update_controls()

    def step_once(self):
        self.playing = False
        self.next_timer.stop()
        self.advance()

    def advance(self):
        if self.in_flight or self.step_index >= len(self.steps):
            return
        step = self.steps[self.step_index]
        self.in_flight = True
        self.plan_list.setCurrentRow(self.step_index)
        self.update_controls()
        self.set_status(f"Executing {step['term']}…")
        start = self.view.position_of(self.state["robot"])
        end = self.view.position_of(step["state"]["robot"])
        self.animation.setStartValue(start)
        self.animation.setEndValue(end)
        milliseconds = 650 if step["kind"] == "move" else 280
        self.animation.setDuration(int(milliseconds / self.speed.currentData()))
        self.animation.start()

    def finish_step(self):
        if not self.in_flight:
            return
        step = self.steps[self.step_index]
        # Commit exactly the next state verified by the Prolog transition rules.
        self.state = step["state"]
        item = self.plan_list.item(self.step_index)
        item.setForeground(QColor("#27825f"))
        item.setText(f"✓ {self.step_index + 1:02}.  {step['term']}")
        self.step_index += 1
        self.in_flight = False
        if self.step_index == len(self.steps):
            self.playing = False
            self.set_status(f"{self.target.currentText()} delivered. Choose another product to continue.")
        else:
            self.set_status(f"Completed {step['term']}.")
            if self.playing:
                self.next_timer.start(int(230 / self.speed.currentData()))
        self.refresh()

    def closeEvent(self, event):
        self.animation.stop()
        self.next_timer.stop()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLE)
    try:
        window = WarehouseWindow()
    except PrologError as error:
        QMessageBox.critical(None, "Smart Warehouse Robot", str(error))
        return 1
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
