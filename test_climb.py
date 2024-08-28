from climb import ascent, gain
import unittest, io


class Climb(unittest.TestCase):
    def test_dip(self):
        levels = [0, 5, 4, 8, 2, 6]
        self.assertEqual(ascent(levels, 3), 12)
        self.assertEqual(ascent(levels, 0), 13)

    def test_flat(self):
        self.assertEqual(ascent([0, 1, 0, 2] * 30, 3), 0)

    def test_gap(self):
        self.assertEqual(ascent([1, 5, None, 40, 44], 2), 8)

    def test_xml(self):
        s = '<gpx xmlns="urn:a"><trk><trkseg><trkpt><ele>4</ele></trkpt><trkpt><ele>11</ele></trkpt></trkseg></trk></gpx>'
        self.assertEqual(gain(io.StringIO(s), 2), 7)
