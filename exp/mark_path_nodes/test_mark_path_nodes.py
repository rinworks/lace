"""Exercise the effect on small SVG documents and the Lace sample shapes."""

import io
from pathlib import Path
import unittest

import inkex

from mark_path_nodes import MarkPathNodes


def load_effect(content, *ids):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg">{content}</svg>'
    effect = MarkPathNodes()
    effect.parse_arguments([f"--id={item}" for item in ids])
    effect.document = effect.load(io.BytesIO(svg.encode()))
    return effect


def centers(group):
    return [tuple(dot.center) for dot in group]


class MarkPathNodesTest(unittest.TestCase):
    def test_sample_shapes(self):
        sample = Path(__file__).resolve().parents[1] / "svgs" / "shapes.svg"
        counts = {"l1": 2, "p1": 2, "pl1": 4, "rect1": 4,
                  "circle1": 4, "tri1": 3, "el1": 4, "shape1": 4}
        for item, count in counts.items():
            with self.subTest(item=item):
                output = io.BytesIO()
                MarkPathNodes().run([f"--id={item}", str(sample)], output=output)
                root = inkex.load_svg(io.BytesIO(output.getvalue())).getroot()
                path = root.getElementById(item)
                self.assertIsInstance(path, inkex.PathElement)
                dots = path.getnext()
                self.assertIsInstance(dots, inkex.Group)
                self.assertEqual(len(dots), count)
                # Inkscape might otherwise assign an existing ID (e.g. circle1).
                ids = [el.get("id") for el in list(root) + list(dots)]
                self.assertNotIn(None, ids)
                self.assertEqual(len(ids), len(set(ids)))
                for dot in dots:
                    self.assertIsInstance(dot, inkex.Circle)
                    self.assertGreater(dot.radius, 0)

    def test_transformed_rectangle(self):
        effect = load_effect("""
            <g transform="translate(20,30)">
              <rect id="r" width="4" height="3" transform="scale(2,3)"
                    fill="red" class="tile"><title>Tile</title></rect>
              <line id="other" x2="10"/>
            </g>""", "r")
        effect.effect()
        path, dots, other = effect.svg[0]
        self.assertEqual(path.get("id"), "r")
        self.assertEqual(path.get("class"), "tile")
        self.assertEqual(path.get("fill"), "red")
        self.assertEqual(path[0].text, "Tile")
        self.assertIsNone(path.get("width"))
        self.assertEqual(centers(dots), [(0, 0), (8, 0), (8, 9), (0, 9)])
        self.assertEqual(other.get("id"), "other")

    def test_rounded_rectangle_nodes(self):
        for rx, ry, count in [(5, 5, 8), (15, 5, 6), (5, 10, 6), (16, 10, 4)]:
            with self.subTest(rx=rx, ry=ry):
                effect = load_effect(
                    f'<rect id="r" width="30" height="20" rx="{rx}" ry="{ry}"/>', "r")
                effect.effect()
                path, dots = effect.svg
                self.assertEqual(len(dots), count)
                self.assertEqual(len(set(centers(dots))), count)
                self.assertEqual(len(path.path), count + 2)  # final arc and close return to start

    def test_single_positive_radius_matches_inkscape(self):
        # Inkscape 1.4 uses the positive radius for both axes in these cases.
        for radii in ('rx="4"', 'ry="4"', 'rx="4" ry="0"', 'rx="0" ry="4"'):
            with self.subTest(radii=radii):
                effect = load_effect(
                    f'<rect id="r" width="40" height="20" {radii}/>', "r")
                effect.effect()
                self.assertEqual(centers(effect.svg[1]), [
                    (4, 0), (36, 0), (40, 4), (40, 16),
                    (36, 20), (4, 20), (0, 16), (0, 4)])

    def test_invalid_rectangle_is_left_intact(self):
        for dimensions in ('width="40"', 'height="20"',
                           'width="0" height="20"', 'width="40" height="0"',
                           'width="-1" height="20"', 'width="40" height="-1"',
                           'width="40" height="20" rx="-4"',
                           'width="40" height="20" ry="-2px"'):
            with self.subTest(dimensions=dimensions):
                effect = load_effect(f'<rect id="r" {dimensions}/>', "r")
                before = effect.svg.tostring()
                with self.assertRaises(inkex.AbortExtension):
                    effect.effect()
                self.assertEqual(effect.svg.tostring(), before)

    def test_existing_path_keeps_coincident_nodes(self):
        d = "M0 0 L0 0 L5 5"
        effect = load_effect(f'<path id="p" d="{d}"/>', "p")
        effect.effect()
        path, dots = effect.svg
        self.assertEqual(path.get("d"), d)
        self.assertEqual(centers(dots), [(0, 0), (0, 0), (5, 5)])

    def test_unsupported_geometry_is_left_intact(self):
        for shape in ['<rect id="r" width="50%" height="10"/>',
                      '<line id="r" x2="1em"/>', '<polygon id="r"/>',
                      '<ellipse id="r" rx="5" ry="0"/>']:
            with self.subTest(shape=shape):
                effect = load_effect(shape, "r")
                before = effect.svg.tostring()
                with self.assertRaises(inkex.AbortExtension):
                    effect.effect()
                self.assertEqual(effect.svg.tostring(), before)

    def test_curves_and_subpaths(self):
        d = "m1 2 c3 4 5 6 7 8 q2 1 4 0 L1 2z M20 20 h5 v3z"
        effect = load_effect(f'<path id="p" d="{d}"/>', "p")
        effect.effect()
        path, dots = effect.svg
        self.assertEqual(path.get("d"), d)
        self.assertEqual(centers(dots), [(1, 2), (8, 10), (12, 10),
                                         (20, 20), (25, 20), (25, 23)])

    def test_invalid_selection(self):
        for ids in [(), ("a", "b"), ("a",), ("b",)]:
            with self.subTest(ids=ids):
                effect = load_effect('<g id="a"/><path id="b" d=""/>', *ids)
                with self.assertRaises(inkex.AbortExtension):
                    effect.effect()
                self.assertEqual(len(effect.svg), 2)


if __name__ == "__main__":
    unittest.main()
