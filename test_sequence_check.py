import tempfile
import unittest
from pathlib import Path
from sequence_check import missing_ranges, scan


class SequenceCheckTests(unittest.TestCase):
    def test_missing_ranges(self):
        self.assertEqual(missing_ranges([1002, 1005], 1001, 1007), [[1001, 1001], [1003, 1004], [1006, 1007]])
        self.assertEqual(missing_ranges([1, 1000000000], 1, 1000000000), [[2, 999999999]])

    def test_groups_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("shot.1001.exr", "shot.1003.exr", "shot.01003.exr", "mask.1001.png", "notes.txt"):
                (directory / name).touch()
            results = scan(directory)
            self.assertEqual(len(results), 2)
            shot = next(r for r in results if r["pattern"].startswith("shot."))
            self.assertEqual(shot["missing_ranges"], [[1002, 1002]])
            self.assertEqual(shot["duplicate_frames"], {"1003": ["shot.01003.exr", "shot.1003.exr"]})

    def test_recursive_and_expected_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for folder in ("a", "b"):
                child = directory / folder
                child.mkdir()
                (child / "render.1002.exr").touch()
            self.assertEqual(scan(directory), [])
            results = scan(directory, recursive=True, start=1001, end=1003)
            self.assertEqual(len(results), 2)
            self.assertEqual(results[0]["missing_ranges"], [[1001, 1001], [1003, 1003]])
            self.assertEqual(scan(directory, recursive=True, extensions=["png"]), [])


if __name__ == "__main__":
    unittest.main()
