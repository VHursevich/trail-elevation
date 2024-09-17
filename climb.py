"""Find rises that survive a reversal threshold, preserving sample indices."""

import argparse
import math
from dataclasses import dataclass
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class Rise:
    start: int
    end: int
    gain: float


def rises(values, threshold):
    if threshold < 0 or not math.isfinite(threshold):
        raise ValueError("invalid threshold")
    low = high = None
    for i, value in enumerate(values):
        if value is None:
            if high is not None:
                yield Rise(low[0], high[0], high[1] - low[1])
            low = high = None
            continue
        if not math.isfinite(value):
            raise ValueError("invalid elevation")
        if high is None:
            if low is None or value <= low[1]:
                low = i, value
            elif value - low[1] >= threshold:
                high = i, value
        elif value > high[1]:
            high = i, value
        elif value < high[1] and high[1] - value >= threshold:
            yield Rise(low[0], high[0], high[1] - low[1])
            low = i, value
            high = None
    if high is not None:
        yield Rise(low[0], high[0], high[1] - low[1])


def ascent(values, threshold):
    return sum((rise.gain for rise in rises(values, threshold)), 0.0)


def gain(stream, threshold):
    def elevations():
        for seg in ET.parse(stream).iterfind(".//{*}trkseg"):
            for point in seg.findall("{*}trkpt"):
                v = point.findtext("{*}ele")
                yield float(v) if v else None
            yield None

    return ascent(elevations(), threshold)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("gpx")
    p.add_argument("--threshold", type=float, default=3)
    a = p.parse_args()
    try:
        print(f"{gain(a.gpx, a.threshold):.1f} m")
    except (ValueError, OSError, ET.ParseError) as e:
        p.error(str(e))
