# VFX Sequence Check

A small, dependency-free Python command-line utility to audit numbered image sequences before rendering, compositing, delivery or library transfers. It reports missing frame ranges, duplicate frame numbers and frames outside an optional expected range. It is read-only and never opens, renames or deletes image data.

## Usage

Requires Python 3.8 or newer. Clone or download this repository, then run:

```bash
python sequence_check.py /path/to/plates
python sequence_check.py /path/to/renders --recursive --start 1001 --end 1100
python sequence_check.py /path/to/renders --ext exr png --json
```

Files such as `shot.1001.exr` and `shot.1003.exr` are grouped by directory, filename prefix and extension. Different representations of the same frame number (e.g. `shot.1001.exr` and `shot.01001.exr`) are reported as duplicates.

Without explicit start and end arguments, missing frames are measured between the first and last observed frame. Provide an expected range when checking for omitted leading and trailing frames. The expected range applies to every detected sequence.

Exit status: 0 = all detected sequences pass; 1 = missing/duplicate/out-of-range frames or no sequences; 2 = invalid input or I/O error.

## Tests

```bash
python -m unittest -v
```

## Scope

This initial release checks filenames, not pixel integrity, metadata, negative frame numbering, signed filenames or file contents. A numbered still image may also be recognized as a one-frame sequence. The tool is intended as a lightweight preflight check, not a replacement for full media validation.

## License

MIT. See LICENSE.
