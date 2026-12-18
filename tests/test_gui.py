"""Integration checks for the Qt interface and its Prolog requests."""

import unittest

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from gui.app import STYLE, WarehouseWindow


class WarehouseGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.window = WarehouseWindow()
        self.window.show()
        self.window.speed.setCurrentIndex(2)
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        self.app.processEvents()

    def wait_for(self, condition, timeout=7000):
        elapsed = 0
        while not condition() and elapsed < timeout:
            QTest.qWait(25)
            elapsed += 25
        self.assertTrue(condition())

    def test_sequential_delivery(self):
        window = self.window
        window.compute_plan()
        self.assertEqual(len(window.steps), 4)
        window.step_once()
        self.wait_for(lambda: window.step_index == 1)
        self.assertEqual(window.state["robot"], "shelf_a")
        window.toggle_play()
        self.wait_for(lambda: window.step_index == len(window.steps))
        self.assertEqual(window.state["products"]["product_a"], "shipping")

        window.target.setCurrentIndex(1)
        window.compute_plan()
        self.assertEqual(window.state["robot"], "shipping")
        self.assertEqual(window.steps[0]["term"], "move(shelf_c)")
        window.toggle_play()
        self.wait_for(lambda: window.step_index == len(window.steps))
        self.assertEqual(window.state["products"]["product_b"], "shipping")

        window.target.setCurrentIndex(2)
        window.compute_plan()
        window.toggle_play()
        self.wait_for(lambda: window.step_index == len(window.steps))
        self.assertEqual(set(window.state["products"].values()), {"shipping"})
        window.compute_plan()
        self.assertFalse(window.steps)
        self.assertIn("already delivered", window.status_label.text())

    def test_route_changes_and_reset(self):
        window = self.window
        window.compute_plan()
        window.route_boxes[("shelf_a", "shipping")].setChecked(True)
        self.assertEqual(len(window.steps), 7)
        window.route_boxes[("shelf_c", "shipping")].setChecked(True)
        self.assertFalse(window.steps)
        self.assertIn("No route", window.status_label.text())
        window.reset_warehouse()
        self.assertEqual(window.state["robot"], "start")
        self.assertFalse(window.closed_routes())
        self.assertEqual(window.state["products"]["product_a"], "shelf_a")

    def test_cancel_animation_when_route_changes(self):
        window = self.window
        window.compute_plan()
        window.step_once()
        self.assertTrue(window.in_flight)
        window.route_boxes[("start", "shelf_a")].setChecked(True)
        self.assertFalse(window.in_flight)
        self.assertEqual(window.state["robot"], "start")
        self.assertEqual(window.steps[0]["term"], "move(shelf_b)")


if __name__ == "__main__":
    unittest.main()
