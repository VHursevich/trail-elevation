"""Read GPX tracks into cumulative distances and independent ascent runs."""

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from xml.etree import ElementTree as ET

from climb import Rise, rises

EARTH = 6_371_008.8


@dataclass(frozen=True)
class Fix:
    lat: float
    lon: float
    elevation: float | None
    stamp: datetime | None


@dataclass(frozen=True)
class Sample:
    section: int
    metres: float
    east: float
    north: float
    elevation: float | None
    seconds: float | None


@dataclass(frozen=True)
class Walk:
    points: list[Sample]
    climbs: list[Rise]
    raw: float
    threshold: float
    jumps: int
    timed_seconds: float
    timed_distance: float
    unknown_time: int

    @property
    def gain(self):
        return sum(c.gain for c in self.climbs)

    @property
    def length(self):
        return self.points[-1].metres


def field(text, label, limit):
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise ValueError(f"missing or invalid {label}") from None
    if not -limit <= value <= limit:
        raise ValueError(f"{label} outside range")
    return value


def fix(node):
    ele = node.findtext("{*}ele")
    time = node.findtext("{*}time")
    stamp = None
    if time:
        try:
            stamp = datetime.fromisoformat(time.strip())
            if stamp.tzinfo is None:
                raise ValueError("missing timezone")
            stamp = stamp.astimezone(UTC)
        except (ValueError, OverflowError):
            raise ValueError("expected an ISO timestamp with time zone") from None
    return Fix(
        field(node.get("lat"), "latitude", 90),
        field(node.get("lon"), "longitude", 180),
        field(ele, "elevation", 100_000) if ele else None,
        stamp,
    )


def delta(a, b):
    """Great-circle length and local east/north displacements in metres."""
    lat_a, lat_b = math.radians(a.lat), math.radians(b.lat)
    dlat = lat_b - lat_a
    dlon = math.radians((b.lon - a.lon + 180) % 360 - 180)
    half = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(dlon / 2) ** 2
    )
    distance = 2 * EARTH * math.asin(math.sqrt(max(0, min(1, half))))
    return distance, EARTH * dlon * math.cos((lat_a + lat_b) / 2), EARTH * dlat


def load(source, threshold=3.0, break_metres=None):
    if break_metres is not None and not 0 < break_metres < math.inf:
        raise ValueError("break distance must be finite and positive")
    tracks = ET.parse(source)
    points = []
    previous = None
    metres = east = north = timed_distance = timed_seconds = 0.0
    section = jumps = unknown_time = 0
    for segment in tracks.iterfind(".//{*}trkseg"):
        first = True
        for node in segment.findall("{*}trkpt"):
            try:
                current = fix(node)
            except ValueError as exc:
                raise ValueError(f"track point {len(points) + 1}: {exc}") from exc
            elapsed = None
            if previous is not None:
                dist, dx, dy = delta(previous, current)
                # The map keeps the relative displacement even when no
                # connecting segment is drawn or counted.
                east += dx
                north += dy
                if not first and break_metres is not None and dist > break_metres:
                    jumps += 1
                    first = True
                if not first:
                    metres += dist
                    if (
                        previous.stamp
                        and current.stamp
                        and current.stamp > previous.stamp
                    ):
                        elapsed = (current.stamp - previous.stamp).total_seconds()
                        timed_seconds += elapsed
                        timed_distance += dist
                    else:
                        unknown_time += 1
            if first:
                section += 1
                first = False
            points.append(
                Sample(section, metres, east, north, current.elevation, elapsed)
            )
            previous = current
    if not points:
        raise ValueError("no track points")
    if all(p.elevation is None for p in points):
        raise ValueError("no elevation readings")
    climbs = []
    raw = 0.0
    start = 0
    for i, p in enumerate(points):
        if i + 1 < len(points) and points[i + 1].section == p.section:
            continue
        values = [p.elevation for p in points[start : i + 1]]
        raw += sum(r.gain for r in rises(values, 0))
        climbs.extend(
            Rise(start + r.start, start + r.end, r.gain)
            for r in rises(values, threshold)
        )
        start = i + 1
    return Walk(
        points,
        climbs,
        raw,
        threshold,
        jumps,
        timed_seconds,
        timed_distance,
        unknown_time,
    )
