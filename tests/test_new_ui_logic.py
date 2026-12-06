"""Tests for the 800x480 window's pure-logic parts (steppers, embedded preview, result strip)."""
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui import camera, results as rs  # noqa: E402
from gui.preview import build_stream_command, preview_size, split_mjpeg  # noqa: E402
from gui.widgets import (MAX_WIDTHS, SCALE_LABELS, SCALE_UM, SHUTTER_LABELS, SHUTTER_US,  # noqa: E402
                         StepModel)


class StepModelTests(unittest.TestCase):
    def test_clamps_at_ends(self):
        m = StepModel([1, 2, 3])
        self.assertFalse(m.step(-1))
        self.assertTrue(m.step(5))
        self.assertEqual(m.value, 3)
        self.assertFalse(m.step(1))

    def test_set_nearest(self):
        m = StepModel([None, 10, 20, 40])
        m.set_nearest(26)
        self.assertEqual(m.value, 20)
        m.set_nearest(None)
        self.assertIsNone(m.value)

    def test_label_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            StepModel([1, 2], ["a"])

    def test_shipped_choice_lists(self):
        self.assertEqual(len(SHUTTER_US), len(SHUTTER_LABELS))
        self.assertEqual(len(SCALE_UM), len(SCALE_LABELS))
        self.assertIsNone(SHUTTER_US[0])
        self.assertIsNone(SCALE_UM[0])
        nums = [v for v in SCALE_UM if v is not None]
        self.assertEqual(nums, sorted(nums))
        self.assertEqual(len(nums), len(set(nums)))
        self.assertIn(1600, MAX_WIDTHS)


def _jpeg(color):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (32, 24), color).save(b, "JPEG")
    return b.getvalue()


class MjpegTests(unittest.TestCase):
    def test_frames_split_across_arbitrary_chunks(self):
        frames = [_jpeg((255, 0, 0)), _jpeg((0, 255, 0)), _jpeg((0, 0, 255))]
        blob = b"junk" + b"".join(frames)
        chunks = [blob[i:i + 7] for i in range(0, len(blob), 7)]
        self.assertEqual(list(split_mjpeg(iter(chunks))), frames)

    def test_partial_trailing_frame_not_emitted(self):
        f = _jpeg((9, 9, 9))
        self.assertEqual(list(split_mjpeg(iter([f + f[:20]]))), [f])

    def test_garbage_without_markers(self):
        self.assertEqual(list(split_mjpeg(iter([b"abc", b"def"]))), [])


class PreviewCommandTests(unittest.TestCase):
    def test_preview_keeps_capture_aspect(self):
        self.assertEqual(preview_size(camera.CaptureSettings(1920, 1080)), (640, 360))
        self.assertEqual(preview_size(camera.CaptureSettings(2592, 1944)), (640, 480))

    def test_missing_tool_returns_none(self):
        b = camera.Backend("csi", "x", "nonexistent-still")
        self.assertIsNone(build_stream_command(b, camera.CaptureSettings()))

    def test_ffmpeg_command_has_mjpeg_stdout(self):
        import shutil
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg not installed")
        c = build_stream_command(camera.Backend("ffmpeg", "", "ffmpeg"), camera.CaptureSettings(device="/dev/video3"))
        self.assertIn("mjpeg", c)
        self.assertEqual(c[-1], "-")
        self.assertEqual(c[c.index("-i") + 1], "/dev/video3")


class ResultStripTests(unittest.TestCase):
    R = {"angle_left": 150.0, "angle_right": 160.0, "theta_circle": 155.0, "surface_type": "Superhydrophobic",
         "scale_is_calibrated": True, "quality_flags": ["a_very_long_flag_" * 10, "b"]}

    def test_five_short_lines(self):
        lines = rs.compact_lines(self.R)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(len(x) <= 60 for x in lines))
        self.assertIn("calibrated", lines[4])

    def test_caution_is_one_truncated_line(self):
        s = rs.caution_line(self.R)
        self.assertLessEqual(len(s), 92)
        self.assertEqual(rs.caution_line({}), "")


if __name__ == "__main__":
    unittest.main()
