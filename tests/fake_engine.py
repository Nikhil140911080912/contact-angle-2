"""Stand-in for the Dart engine, used only by the unit tests."""
import json, sys
paths = []
for a in sys.argv[2:]:
    if a.startswith("--"):
        break
    paths.append(a)
for i, p in enumerate(paths, 1):
    print(f"PROGRESS {i}/{len(paths)} {p}", file=sys.stderr, flush=True)
    print(json.dumps({"filename": p, "angle_numeric": 100.0 + i}), flush=True)
