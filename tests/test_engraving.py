import re
import unittest
import xml.etree.ElementTree as ET

from rosette_press.engraving import PATTERNS, Plate, render_svg


NS = {"s": "http://www.w3.org/2000/svg"}


class EngravingTests(unittest.TestCase):
    def test_a_layer_is_one_closed_scalable_path(self):
        for pattern in PATTERNS:
            with self.subTest(pattern=pattern):
                plate = Plate.from_options(pattern, lobes=24, layers=8, twist=45)
                root = ET.fromstring(render_svg(plate))
                self.assertEqual(root.get("viewBox"), "0 0 1000 1000")
                paths = root.findall(".//s:path", NS)
                self.assertEqual(len(paths), 8)
                for path in paths:
                    data = path.attrib["d"]
                    self.assertTrue(data.startswith("M") and data.endswith("Z"))
                    coords = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", data)]
                    self.assertTrue(all(0 < n < 1000 for n in coords))

    def test_transparent_print_drops_only_the_paper(self):
        plate = Plate.from_options("aster")
        plain = ET.fromstring(render_svg(plate))
        clear = ET.fromstring(render_svg(plate, transparent=True))
        self.assertIsNotNone(plain.find("s:rect", NS))
        self.assertIsNone(clear.find("s:rect", NS))
        self.assertEqual([p.attrib for p in plain.findall(".//s:path", NS)],
                         [p.attrib for p in clear.findall(".//s:path", NS)])

    def test_invalid_inputs_report_the_field(self):
        for field, value in (("lobes", 0), ("layers", 999), ("twist", "x"),
                             ("pattern", "missing"), ("palette", "missing")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                Plate.from_options(**{field: value})

    def test_same_settings_reproduce_the_same_print(self):
        a = Plate.from_options("orbit", lobes="9", layers="16", twist="15")
        b = Plate.from_options("orbit", lobes=9, layers=16, twist=15)
        self.assertEqual(render_svg(a), render_svg(b))
        self.assertNotEqual(render_svg(a), render_svg(Plate.from_options("ripple", lobes=9, layers=16, twist=15)))
