import unittest

from navigator.hud_controls_state import labels, toolbar_position


class HudControlsStateTest(unittest.TestCase):
    def test_labels_are_bilingual(self):
        self.assertEqual(labels("bg").journal, "Журнал")
        self.assertEqual(labels("en").next, "Next")
        self.assertEqual(labels("other"), labels("en"))

    def test_top_and_bottom_placement(self):
        area = (0, 0, 1920, 1040)
        self.assertEqual(toolbar_position(area, (18, 40, 350, 190), (280, 40), "top-left"), (18, 238))
        self.assertEqual(toolbar_position(area, (1500, 830, 400, 190), (280, 40), "bottom-right"), (1620, 782))

    def test_negative_monitor_and_fallback_inside_screen(self):
        area = (-1280, -100, 1280, 720)
        x, y = toolbar_position(area, (-1270, 400, 350, 210), (290, 40), "top-left")
        self.assertEqual((x, y), (-1270, 352))
        x, y = toolbar_position((10, 20, 100, 50), (1000, 1000, 300, 300), (200, 80), "top-right")
        self.assertEqual((x, y), (10, 20))


if __name__ == "__main__":
    unittest.main()
