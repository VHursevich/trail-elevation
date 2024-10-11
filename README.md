# How much climbing was there?

The [sample walk](https://vhursevich.github.io/trail-elevation/) has 161 m of uphill steps. A three-metre reversal filter counts 146 m. Click the climb at **3.15 km** to see where the steeper hill sits on the route. Move the slider past 4.4 km to see what happens when the altimeter stops recording.

The [GPX file](examples/loop.gpx) is a synthetic loop with two track segments, missing readings and a short series of switchbacks. Its coordinates are artificial.

## Inspect a recording

Use Python 3.11 or newer. Everything runs locally with the standard library.

    python3 trail.py examples/loop.gpx --html walk.html --csv points.csv

Open the new HTML file in a browser. The plots share one marker. Tap a position on either plot or focus the slider and move with the arrow keys. The exported file contains its own data, styles and script. No map tiles or network access are needed.

    5.91 km over 2 section(s), 104 samples
    ascent 146.0 m at 3 m threshold, raw 161.0 m
    2 missing heights, 0 extra breaks, 4 untimed steps
    5.99 km/h over 5.67 km with increasing timestamps
    start_m   end_m  gain_m  grade
          0    1726    67.0   3.9%
       3150    3836    65.0   9.5%
       2698    3150     8.0   1.8%
       4243    4283     3.0   7.5%
       5540    5663     3.0   2.4%

The terminal ranks climbs by gain. The HTML table follows the path. The CSV keeps each point with its section, cumulative distance, local east and north displacement, elevation and elapsed time since the preceding point. Blank values mean a measurement was unavailable. Choose unused output filenames.

## What counts as a climb?

    python3 climb.py examples/loop.gpx --threshold 0
    python3 climb.py examples/loop.gpx --threshold 3
    python3 trail.py examples/loop.gpx --threshold 5 --break-metres 250

The lightweight command prints one gain value. The full report uses the same filter. Track the low point until the rise reaches the threshold, then keep the highest point until a fall of at least that size confirms it. The last active rise counts at the end of each run. Small reversals disappear, including any genuine hills below the cutoff.

Height gaps interrupt the filter. Distance continues when both coordinates are known. A new track segment interrupts both. Optionally split any step longer than a chosen distance. This can discard real movement on a sparsely sampled track, so the default has no distance cutoff.

Distances use a spherical Earth and the haversine formula. Grade divides net gain by horizontal travel along the path. The plan view accumulates local east and north offsets, a useful approximation on short walks. Timed speed includes stops and excludes pairs with missing or non-increasing timestamps. Supply time zones when recording times.

Use trusted local GPX files with track points and at least one elevation in metres. The reader loads the document in memory. HTML and CSV omit GPS coordinates, absolute timestamps and names, but a route's shape can still identify it. Keep personal exports private.

Run the suite with `python3 -m unittest -v`. It checks the generated demo, crossings of the date line, gaps, timing coverage and all 1,024 five-sample combinations of three heights and a missing value.
