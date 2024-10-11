"""Generate a local GPX field report and a point-by-point data export."""

import argparse
import csv
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from track import load

ASSETS = Path(__file__).with_name("viewer")


def summary(walk):
    p = walk.points
    missing = sum(x.elevation is None for x in p)
    out = [
        f"{walk.length / 1000:.2f} km over {p[-1].section} section(s), {len(p)} samples",
        f"ascent {walk.gain:.1f} m at {walk.threshold:g} m threshold, raw {walk.raw:.1f} m",
        f"{missing} missing heights, {walk.jumps} extra breaks, {walk.unknown_time} untimed steps",
    ]
    if walk.timed_seconds:
        speed = 3.6 * walk.timed_distance / walk.timed_seconds
        out.append(
            f"{speed:.2f} km/h over {walk.timed_distance / 1000:.2f} km with increasing timestamps"
        )
    if walk.climbs:
        out.append("start_m   end_m  gain_m  grade")
        for rise in sorted(walk.climbs, key=lambda c: c.gain, reverse=True):
            left = p[rise.start].metres
            right = p[rise.end].metres
            grade = (
                f"{100 * rise.gain / (right - left):.1f}%" if right > left else "n/a"
            )
            out.append(f"{left:7.0f} {right:7.0f} {rise.gain:7.1f} {grade:>6}")
    return "\n".join(out)


def table(walk):
    stream = io.StringIO()
    rows = csv.writer(stream, lineterminator="\n")
    rows.writerow(
        [
            "point",
            "section",
            "distance_m",
            "east_m",
            "north_m",
            "elevation_m",
            "step_seconds",
        ]
    )
    for i, p in enumerate(walk.points, 1):
        rows.writerow(
            [
                i,
                p.section,
                round(p.metres, 2),
                round(p.east, 2),
                round(p.north, 2),
                p.elevation,
                p.seconds,
            ]
        )
    return stream.getvalue()


def html(walk):
    # Only numbers enter the template. Never embed filenames, coordinates,
    # free-form XML tags or absolute timestamps from a recording.
    data = {
        "points": [
            [
                p.section,
                round(p.metres, 3),
                round(p.east, 3),
                round(p.north, 3),
                p.elevation,
            ]
            for p in walk.points
        ],
        "climbs": [[r.start, r.end, round(r.gain, 2)] for r in walk.climbs],
        "raw": round(walk.raw, 1),
        "gain": round(walk.gain, 1),
        "threshold": walk.threshold,
        "untimed": walk.unknown_time,
        "jumps": walk.jumps,
    }
    template = (ASSETS / "index.html").read_text(encoding="utf-8")
    return (
        template.replace(
            "/*style*/", (ASSETS / "profile.css").read_text(encoding="utf-8")
        )
        .replace("/*logic*/", (ASSETS / "profile.js").read_text(encoding="utf-8"))
        .replace("/*track*/", json.dumps(data, allow_nan=False, separators=(",", ":")))
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gpx", type=Path)
    parser.add_argument(
        "--threshold", type=float, default=3.0, help="minimum rise or reversal in metres"
    )
    parser.add_argument(
        "--break-metres", type=float, help="split any step longer than this distance"
    )
    parser.add_argument("--html", type=Path, help="new standalone HTML file")
    parser.add_argument("--csv", type=Path, help="new point CSV file")
    args = parser.parse_args()
    try:
        paths = [p.resolve() for p in (args.html, args.csv) if p]
        if len(set(paths)) != len(paths) or any(p.exists() for p in paths):
            parser.error("choose separate, unused output paths")
        walk = load(args.gpx, args.threshold, args.break_metres)
        reports = [
            (path, render(walk))
            for path, render in [(args.html, html), (args.csv, table)]
            if path
        ]
        for path, content in reports:
            with path.open("x", encoding="utf-8", newline="") as out:
                out.write(content)
        print(summary(walk))
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
