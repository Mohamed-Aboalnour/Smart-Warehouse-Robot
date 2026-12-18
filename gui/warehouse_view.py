"""Draw the warehouse and animate states produced by Prolog."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QBrush, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsItemGroup, QGraphicsScene, QGraphicsView


FLOOR = "#eef1f4"
INK = "#233746"
MUTED = "#617685"
TEAL = "#007e83"
BLUE = "#2676c3"
RED = "#c3583e"
PRODUCT_COLORS = {"product_a": "#3477c4", "product_b": "#8755a7", "product_c": "#b87926"}

STATIONS = {
    "start": QPointF(132, 322),
    "shelf_a": QPointF(420, 170),
    "shelf_b": QPointF(380, 475),
    "shelf_c": QPointF(680, 475),
    "shipping": QPointF(855, 170),
}


def title(atom):
    return atom.replace("_", " ").title()


def pen(color, width=1, dashed=False):
    result = QPen(QColor(color))
    result.setWidthF(width)
    result.setCapStyle(Qt.PenCapStyle.RoundCap)
    if dashed:
        result.setDashPattern([3, 3])
    return result


class WarehouseView(QGraphicsView):
    def __init__(self, world):
        self.floor = QGraphicsScene(0, 0, 1000, 620)
        super().__init__(self.floor)
        self.world = world
        self.robot = None
        self.zoom_level = 1.0
        self.setBackgroundBrush(QColor(FLOOR))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setMinimumSize(320, 260)

    def rectangle(self, rect, fill, border=None, radius=8, width=1):
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        return self.floor.addPath(
            path, pen(border, width) if border else QPen(Qt.PenStyle.NoPen), QBrush(QColor(fill))
        )

    def text(self, value, x, y, size=13, color=INK, bold=False, centered=False, parent=None):
        item = self.floor.addSimpleText(value)
        font = QFont("Segoe UI")
        font.setPixelSize(size)
        font.setBold(bold)
        item.setFont(font)
        item.setBrush(QBrush(QColor(color)))
        if parent is not None:
            item.setParentItem(parent)
        if centered:
            x -= item.boundingRect().width() / 2
        item.setPos(x, y)
        return item

    def draw_floor(self):
        self.rectangle(QRectF(24, 24, 952, 572), "#f8fafb", "#c9d4da", 20, 2)
        for x in range(44, 970, 30):
            self.floor.addLine(x, 32, x, 588, pen("#e9eef1"))
        for y in range(42, 590, 30):
            self.floor.addLine(32, y, 968, y, pen("#e9eef1"))
        self.text("RECEIVING", 63, 425, 11, MUTED, True)
        self.text("STORAGE AISLES", 455, 566, 11, MUTED, True, centered=True)
        self.text("OUTBOUND", 855, 276, 11, MUTED, True, centered=True)

    def draw_routes(self, closed, highlight):
        for a, b in self.world["routes"]:
            start, end = STATIONS[a], STATIONS[b]
            is_closed = (a, b) in closed or (b, a) in closed
            is_highlighted = frozenset((a, b)) in highlight
            self.floor.addLine(start.x(), start.y(), end.x(), end.y(), pen("#dae2e6", 34))
            color = RED if is_closed else BLUE if is_highlighted else "#a8b9c4"
            self.floor.addLine(start.x(), start.y(), end.x(), end.y(), pen(color, 4, is_closed or not is_highlighted))
            if is_closed:
                midpoint = (start + end) / 2
                x, y = midpoint.x(), midpoint.y()
                self.rectangle(QRectF(x - 19, y - 19, 38, 38), RED, "#ffffff", 10, 2)
                self.floor.addLine(x - 7, y - 7, x + 7, y + 7, pen("#ffffff", 3))
                self.floor.addLine(x + 7, y - 7, x - 7, y + 7, pen("#ffffff", 3))

    def draw_station(self, name, products):
        point = STATIONS[name]
        x, y = point.x(), point.y()
        shipping = name == "shipping"
        start = name == "start"
        border = "#a7ccbb" if shipping else "#bdcbd3"
        fill = "#eff8f3" if shipping else "#ffffff"
        card = QRectF(x - 89, y - 90, 178, 74)
        self.rectangle(card.translated(0, 4), "#e0e7eb", radius=9)
        self.rectangle(card, fill, border, 9, 1.5)
        self.text("Shipping Area" if shipping else "Start / Robot bay" if start else title(name),
                  x, y - 84, 15, INK, True, centered=True)

        for slot in range(3):
            sx = x - 57 + slot * 39
            self.rectangle(QRectF(sx, y - 54, 36, 28), "#e7edf0", "#cfd9df", 3)
            self.floor.addLine(sx + 4, y - 30, sx + 32, y - 30, pen("#c0cdd4"))
        for slot, product in enumerate(products):
            sx = x - 57 + slot * 39
            color = PRODUCT_COLORS[product]
            self.rectangle(QRectF(sx + 2, y - 52, 32, 24), color, radius=4)
            self.text(product[-1].upper(), sx + 18, y - 50, 14, "#ffffff", True, centered=True)
        self.floor.addEllipse(x - 24, y - 24, 48, 48, pen(border, 2), QBrush(QColor("#ffffff")))
        self.floor.addEllipse(x - 6, y - 6, 12, 12, QPen(Qt.PenStyle.NoPen), QBrush(QColor(border)))

    def draw_robot(self, state):
        group = QGraphicsItemGroup()
        def body(rect, fill, border=None, radius=5):
            item = self.rectangle(rect, fill, border, radius, 2)
            item.setParentItem(group)

        body(QRectF(-21, -15, 42, 37), "#bdd0d3", radius=8)
        for side in (-1, 1):
            body(QRectF(side * 20 - 4, -14, 8, 13), "#203541", radius=3)
            body(QRectF(side * 20 - 4, 4, 8, 13), "#203541", radius=3)
        body(QRectF(-18, -20, 36, 40), TEAL, "#005b61", 8)
        body(QRectF(-11, -13, 22, 11), "#a7e1e1", radius=4)
        body(QRectF(-9, 3, 18, 10), "#07565d", radius=3)
        self.text("R", 0, -2, 12, "#ffffff", True, True, parent=group)
        if state["carrying"] != "none":
            product = state["carrying"]
            body(QRectF(8, -29, 25, 24), PRODUCT_COLORS[product], "#ffffff", 5)
            self.text(product[-1].upper(), 20.5, -27, 13, "#ffffff", True, True, parent=group)
        self.floor.addItem(group)
        group.setPos(STATIONS[state["robot"]])
        group.setZValue(10)
        self.robot = group

    def set_snapshot(self, state, closed=(), highlight=()):
        self.floor.clear()
        self.draw_floor()
        self.draw_routes(closed, highlight)
        for station in self.world["places"]:
            products = [product for product, location in state["products"].items() if location == station]
            self.draw_station(station, products)
        self.draw_robot(state)

    def move_robot(self, position):
        if self.robot is not None:
            self.robot.setPos(position)

    def position_of(self, name):
        return STATIONS[name]

    def fit_floor(self):
        self.zoom_level = 1.0
        self.fitInView(self.floor.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def zoom(self, multiplier):
        next_zoom = self.zoom_level * multiplier
        if 0.7 <= next_zoom <= 3.0:
            self.zoom_level = next_zoom
            self.scale(multiplier, multiplier)

    def wheelEvent(self, event):
        self.zoom(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.zoom_level == 1.0:
            self.fit_floor()
