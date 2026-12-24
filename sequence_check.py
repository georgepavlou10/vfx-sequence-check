#!/usr/bin/env python3
"""Read-only image sequence inspection for VFX and animation workflows."""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

IMAGE_EXTENSIONS = {".exr", ".dpx", ".cin", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".tga", ".bmp", ".webp", ".hdr", ".sgi"}
FRAME_PATTERN = re.compile(r"^(.*?)(\d+)$")


def missing_ranges(numbers, start, end):
    """Return inclusive missing intervals without allocating the full frame range."""
    if start > end:
        return []
    missing = []
    cursor = start
    for number in sorted(set(numbers)):
        if number < start:
            continue
        if number > end:
            break
        if number > cursor:
            missing.append([cursor, number - 1])
        cursor = number + 1
    if cursor <= end:
        missing.append([cursor, end])
    return missing


def scan(directory, recursive=False, extensions=None, start=None, end=None):
    """Group numbered image files by folder, prefix and extension, then audit."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {directory}")
    if start is not None and end is not None and start > end:
        raise ValueError("Start frame must not exceed end frame.")
    extensions = IMAGE_EXTENSIONS if extensions is None else {
        ext.lower() if ext.startswith(".") else "." + ext.lower()
        for ext in extensions
    }
    groups = defaultdict(lambda: defaultdict(list))
    for path in directory.rglob("*") if recursive else directory.iterdir():
        if not path.is_file() or path.suffix.lower() not in extensions:
            continue
        match = FRAME_PATTERN.fullmatch(path.stem)
        if match:
            prefix, digits = match.groups()
            groups[(path.parent.relative_to(directory).as_posix(), prefix, path.suffix.lower())][int(digits)].append((path.name, len(digits)))
    results = []
    for (folder, prefix, extension), frames in sorted(groups.items()):
        numbers = sorted(frames)
        first = numbers[0] if start is None else start
        last = numbers[-1] if end is None else end
        gaps = missing_ranges(numbers, first, last)
        duplicates = {str(n): sorted(name for name, _ in files)
                      for n, files in sorted(frames.items()) if len(files) > 1}
        results.append({
            "directory": folder,
            "pattern": prefix + "#" * max(padding for files in frames.values() for _, padding in files) + extension,
            "observed_start": numbers[0], "observed_end": numbers[-1],
            "expected_start": first, "expected_end": last,
            "unique_frames": len(numbers),
            "missing_ranges": gaps,
            "missing_count": sum(b - a + 1 for a, b in gaps),
            "duplicate_frames": duplicates,
            "outside_expected_range": [n for n in numbers if n < first or n > last],
        })
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("-r", "--recursive", action="store_true", help="Inspect subdirectories individually.")
    parser.add_argument("--ext", nargs="+", help="Image extensions to include (e.g. exr png).")
    parser.add_argument("--start", type=int, help="Override the expected first frame for every sequence.")
    parser.add_argument("--end", type=int, help="Override the expected last frame for every sequence.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args(argv)
    try:
        results = scan(args.directory, args.recursive, args.ext, args.start, args.end)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(results, indent=2))
    elif not results:
        print("No numbered image sequences found.")
    else:
        for result in results:
            print(f"{result['directory']}/{result['pattern']}: "
                  f"{result['unique_frames']} frames ({result['observed_start']}-{result['observed_end']})")
            if result["missing_ranges"]:
                print("  Missing:", ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in result["missing_ranges"]))
            for number, names in result["duplicate_frames"].items():
                print(f"  Duplicate {number}: {', '.join(names)}")
            if result["outside_expected_range"]:
                print("  Outside expected range:", ", ".join(map(str, result["outside_expected_range"])))
            if not (result["missing_count"] or result["duplicate_frames"] or result["outside_expected_range"]):
                print("  OK")
    return int(not results or any(r["missing_count"] or r["duplicate_frames"] or r["outside_expected_range"] for r in results))


if __name__ == "__main__":
    sys.exit(main())
