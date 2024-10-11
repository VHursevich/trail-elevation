import csv
import io
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from track import load
from trail import html, summary, table


class Report(unittest.TestCase):
    def test_published_sample(self):
        walk = load("examples/loop.gpx")
        self.assertEqual(
            html(walk), Path("docs/index.html").read_text(encoding="utf-8")
        )
        self.assertEqual((walk.gain, walk.raw, walk.unknown_time), (146, 161, 4))
        self.assertIn("5.91 km", summary(walk))
        rows = list(csv.DictReader(io.StringIO(table(walk))))
        self.assertEqual(len(rows), 104)
        self.assertEqual(sum(r["elevation_m"] == "" for r in rows), 2)
        self.assertEqual(rows[51]["section"], "2")
        self.assertEqual(rows[51]["distance_m"], rows[50]["distance_m"])
        self.assertEqual(rows[51]["step_seconds"], "")

    def test_no_positional_or_label_metadata(self):
        xml = """<gpx><trk><name>hidden-name</name><trkseg>
        <trkpt lat="47.47947" lon="-99.998"><ele>3</ele><time>2000-01-03T11:53:00Z</time></trkpt>
        </trkseg></trk></gpx>"""
        walk = load(io.StringIO(xml))
        for output in (summary(walk), html(walk), table(walk)):
            for sensitive in ("47.47947", "-99.998", "hidden-name", "11:53:00"):
                self.assertNotIn(sensitive, output)
        self.assertEqual(walk.length, 0)
        self.assertEqual(walk.climbs, [])

    def test_command_never_overwrites(self):
        with TemporaryDirectory() as work:
            chart = Path(work) / "inspect.html"
            data = Path(work) / "data.csv"
            args = [
                sys.executable,
                "trail.py",
                "examples/loop.gpx",
                "--html",
                chart,
                "--csv",
                data,
            ]
            subprocess.run(args, capture_output=True, check=True)
            self.assertEqual(chart.read_bytes(), Path("docs/index.html").read_bytes())
            self.assertIn("step_seconds", data.read_text())
            chart.write_text("already used")
            data.unlink()
            result = subprocess.run(args, check=False, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(data.exists())
            self.assertEqual(chart.read_text(), "already used")
