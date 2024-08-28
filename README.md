# How much climbing was there?

A noisy altimeter can turn an hour on flat ground into a climb. Compare a raw sum with a three-metre reversal filter.

```sh
python3 climb.py hike.gpx --threshold 0
python3 climb.py hike.gpx --threshold 3
```

The filter tracks a candidate extreme until an opposite movement confirms a reversal. The final active rise counts at the end of each segment. Missing elevation breaks the run. This deliberately does not bridge gaps between track segments.

Use trusted local GPX files with elevations in metres. Only track points are read. Run `python3 -m unittest` for noise, gaps and switchbacks.
