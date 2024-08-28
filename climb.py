import argparse, math
from xml.etree import ElementTree as ET


def ascent(values, threshold):
    if threshold < 0 or not math.isfinite(threshold):
        raise ValueError("invalid threshold")
    low = high = None
    total = 0.0
    rising = False
    for x in values:
        if x is None:
            if rising:
                total += high - low
            low = high = None
            rising = False
            continue
        if not math.isfinite(x):
            raise ValueError("invalid elevation")
        if low is None:
            low = high = x
        elif rising:
            high = max(high, x)
            if high - x >= threshold and x < high:
                total += high - low
                low = high = x
                rising = False
        else:
            low = min(low, x)
            if x - low >= threshold and x > low:
                high = x
                rising = True
    return total + (high - low if rising else 0)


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
