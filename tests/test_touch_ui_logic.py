"""Tests for the touch-only helpers: file picker listing/paging, USB discovery, CSV export."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui.export import export_csv  # noqa: E402
from gui.filepicker import list_dir, page_slice, usb_roots  # noqa: E402


class ListDirTests(unittest.TestCase):
    def test_images_and_folders_sorted_hidden_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            (r / "b.JPG").write_bytes(b"x")
            (r / "a.png").write_bytes(b"x")
            (r / "notes.txt").write_bytes(b"x")
            (r / ".hidden.jpg").write_bytes(b"x")
            (r / "Zdir").mkdir()
            (r / "adir").mkdir()
            dirs, files = list_dir(r)
            self.assertEqual([d.name for d in dirs], ["adir", "Zdir"])
            self.assertEqual([f.name for f in files], ["a.png", "b.JPG"])

    def test_missing_folder_is_empty(self):
        self.assertEqual(list_dir(Path("/definitely/not/here")), ([], []))


class PagingTests(unittest.TestCase):
    def test_clamps_and_slices(self):
        self.assertEqual(page_slice(25, 0, 10), (0, 0, 10))
        self.assertEqual(page_slice(25, 2, 10), (2, 20, 25))
        self.assertEqual(page_slice(25, 9, 10), (2, 20, 25))   # too far -> last page
        self.assertEqual(page_slice(25, -3, 10), (0, 0, 10))
        self.assertEqual(page_slice(0, 0, 10), (0, 0, 0))


class UsbTests(unittest.TestCase):
    def test_finds_mounts_under_media_user(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "pi" / "STICK").mkdir(parents=True)
            (Path(t) / "pi" / ".hidden").mkdir()
            got = usb_roots("pi", bases=(t,))
            self.assertEqual([p.name for p in got], ["STICK"])

    def test_none_when_absent(self):
        self.assertEqual(usb_roots("pi", bases=("/nonexistent-base",)), [])


class ExportTests(unittest.TestCase):
    def test_prefers_usb_then_home(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "results.csv"
            src.write_text("a,b\n1,2\n")
            usb, home = Path(t) / "usb", Path(t) / "home"
            usb.mkdir()
            home.mkdir()
            dest, where = export_csv(src, home=home, usb=[usb])
            self.assertEqual((where, dest.parent), ("usb", usb))
            self.assertEqual(dest.read_text(), "a,b\n1,2\n")
            dest, where = export_csv(src, home=home, usb=[])
            self.assertEqual((where, dest.parent), ("home", home))

    def test_unwritable_usb_falls_back_to_home(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t) / "r.csv"
            src.write_text("x")
            home = Path(t) / "home"
            home.mkdir()
            dest, where = export_csv(src, home=home, usb=[Path(t) / "gone"])
            self.assertEqual(where, "home")


if __name__ == "__main__":
    unittest.main()
