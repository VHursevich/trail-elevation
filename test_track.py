import io
import unittest
from itertools import pairwise, product

from climb import Rise, ascent, rises
from track import load


def walk(*segments, **kwargs):
    xml = "<gpx><trk>"
    for seg in segments:
        xml += "<trkseg>"
        for lon, ele, stamp in seg:
            xml += f'<trkpt lat="0" lon="{lon}">'
            if ele is not None:
                xml += f"<ele>{ele}</ele>"
            if stamp is not None:
                xml += f"<time>{stamp}</time>"
            xml += "</trkpt>"
        xml += "</trkseg>"
    return load(io.StringIO(xml + "</trk></gpx>"), **kwargs)


class Track(unittest.TestCase):
    def test_raw_matches_every_positive_step(self):
        for row in product([0, 2, 4, None], repeat=5):
            expected = sum(
                b - a for a, b in pairwise(row) if None not in (a, b) and b > a
            )
            self.assertEqual(ascent(row, 0), expected)
            self.assertLessEqual(ascent(row, 3), expected)

    def test_flat_foot_and_peak(self):
        self.assertEqual(
            list(rises([0, 0, 3, 3, 2, 5, 2, 6], 3)), [Rise(1, 5, 5), Rise(6, 7, 4)]
        )

    def test_dont_bridge(self):
        w = walk(
            [(0, 2, None), (0.001, 5, None), (0.002, None, None), (0.003, 55, None)],
            [(1, 88, None), (1.001, 92, None)],
        )
        self.assertEqual(w.climbs, [Rise(0, 1, 3), Rise(4, 5, 4)])
        self.assertAlmostEqual(w.length, 444.78, places=1)
        self.assertEqual(w.unknown_time, 4)

    def test_jump(self):
        w = walk([(0, 0, None), (1, 100, None), (1.001, 103, None)], break_metres=150)
        self.assertEqual(w.jumps, 1)
        self.assertEqual(w.gain, 3)
        self.assertEqual(w.points[1].section, 2)
        self.assertGreater(w.points[1].east, 110000)
        self.assertAlmostEqual(w.length, 111.2, places=1)

    def test_cross_dateline(self):
        w = walk([(179.999, 0, None), (-179.999, 1, None)])
        self.assertAlmostEqual(w.length, 222.4, places=1)
        self.assertAlmostEqual(w.points[1].east, w.length, places=3)

    def test_time_coverage(self):
        w = walk(
            [
                (0, 1, "2022-01-01T10:00:00Z"),
                (0.001, 1, "2022-01-01T11:01:00+01:00"),
                (0.003, 1, "2022-01-01T10:00:59Z"),
                (0.004, 1, None),
            ]
        )
        self.assertEqual(w.timed_seconds, 60)
        self.assertAlmostEqual(w.timed_distance, 111.2, places=1)
        self.assertEqual(w.unknown_time, 2)

    def test_invalid_fixes(self):
        for value in [
            (0, None, None),
            ("NaN", 2, None),
            (181, 2, None),
            (1, "inf", None),
            (0, 1, "2022-01-01T00:00:00"),
        ]:
            with self.assertRaises(ValueError):
                walk([value])
        with self.assertRaises(ValueError):
            walk([])
        with self.assertRaises(ValueError):
            walk([(0, 0, None)], break_metres=0)
