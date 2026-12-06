"""Unit tests for the GUI's pure-logic modules (no display, camera or engine needed).

Run:  python3 -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gui import camera, engine_client as ec, results as rs  # noqa: E402
from gui.roi import Viewport  # noqa: E402


class ViewportTests(unittest.TestCase):
    def test_roundtrip_and_letterbox(self):
        v = Viewport(2000, 1000, 1000, 800)  # wide image in a 1000x800 canvas
        self.assertAlmostEqual(v.scale, 0.5)
        self.assertEqual(v.offset, (0.0, 150.0))
        x, y = v.to_canvas(400, 200)
        self.assertEqual(v.to_image(x, y), (400, 200))

    def test_box_clamped_and_ordered(self):
        v = Viewport(2000, 1000, 1000, 800)
        roi = v.canvas_box_to_roi(900, 600, -50, 100)  # reversed + outside
        self.assertEqual(roi, (0, 0, 1800, 900))

    def test_tiny_box_rejected(self):
        v = Viewport(1000, 1000, 500, 500)
        self.assertIsNone(v.canvas_box_to_roi(10, 10, 15, 15))


class EngineClientTests(unittest.TestCase):
    def test_build_command(self):
        o = ec.AnalysisOptions(roi=(1, 2, 300, 400), um_per_px=12.5, scale_uncertainty=0.02,
                               max_width=1000, use_calibration=False,
                               out_dir=Path("/o"), csv_path=Path("/o/r.csv"))
        cmd = ec.build_command(["eng"], [Path("/a.jpg")], o)
        self.assertEqual(cmd[:3], ["eng", "analyze", "/a.jpg"])
        for tok in ("--json", "--no-calibration"):
            self.assertIn(tok, cmd)
        self.assertEqual(cmd[cmd.index("--roi") + 1], "1,2,300,400")
        self.assertEqual(cmd[cmd.index("--scale-um-per-px") + 1], "12.5")
        self.assertEqual(cmd[cmd.index("--max-width") + 1], "1000")

    def test_no_scale_flags_when_uncalibrated(self):
        cmd = ec.build_command(["e"], ["x.png"], ec.AnalysisOptions())
        self.assertNotIn("--scale-um-per-px", cmd)
        self.assertNotIn("--roi", cmd)

    def test_parse_result_lines_ignores_noise(self):
        txt = 'warning\n{"angle_numeric": 120.5}\n\n{bad json\n{"angle_numeric": 99}\n'
        self.assertEqual([r["angle_numeric"] for r in ec.parse_result_lines(txt)], [120.5, 99])

    def test_parse_progress(self):
        self.assertEqual(ec.parse_progress("PROGRESS 2/5 /tmp/a b.jpg"), (2, 5, "/tmp/a b.jpg"))
        self.assertIsNone(ec.parse_progress("hello"))

    def test_run_analysis_with_fake_engine(self):
        fake = Path(__file__).parent / "fake_engine.py"
        res = ec.run_analysis(["a.jpg", "b.jpg"], ec.AnalysisOptions(),
                              prefix=[sys.executable, str(fake)])
        self.assertEqual([r["filename"] for r in res], ["a.jpg", "b.jpg"])


class CameraTests(unittest.TestCase):
    def test_csi_command(self):
        b = camera.Backend("csi", "x", "rpicam-still")
        s = camera.CaptureSettings(width=1280, height=720, shutter_us=8000, gain=1.0, lens_position=0.0)
        c = camera.build_capture_command(b, Path("/t/a.jpg"), s)
        self.assertEqual(c[0], "rpicam-still")
        self.assertIn("--shutter", c)
        self.assertEqual(c[c.index("--width") + 1], "1280")
        self.assertEqual(c[c.index("-o") + 1], "/t/a.jpg")
        self.assertIn("--lens-position", c)

    def test_usb_commands(self):
        s = camera.CaptureSettings(device="/dev/video2")
        f = camera.build_capture_command(camera.Backend("fswebcam", "", "fswebcam"), Path("o.jpg"), s)
        self.assertEqual(f[f.index("-d") + 1], "/dev/video2")
        g = camera.build_capture_command(camera.Backend("ffmpeg", "", "ffmpeg"), Path("o.jpg"), s)
        self.assertIn("v4l2", g)

    def test_unknown_backend(self):
        with self.assertRaises(ValueError):
            camera.build_capture_command(camera.Backend("zzz", "", "zzz"), Path("o"), camera.CaptureSettings())


class ResultsTests(unittest.TestCase):
    R = {"angle_numeric": 160.04, "uncertainty_numeric": 5.7, "angle_left": 150.0, "angle_right": 162.0,
         "scale_is_calibrated": False, "quality_flags": ["edge_soft"]}

    def test_headline(self):
        self.assertEqual(rs.headline(self.R), "160.0° ± 5.7°")
        self.assertEqual(rs.headline({"angle_numeric": None}), "No angle could be measured")

    def test_warnings(self):
        w = rs.warnings_for(self.R)
        self.assertTrue(any("differ by 12.0" in x for x in w))
        self.assertTrue(any("not calibrated" in x for x in w))
        self.assertIn("edge_soft", w)

    def test_detail_lines_handle_missing(self):
        self.assertTrue(rs.detail_lines({}))


if __name__ == "__main__":
    unittest.main()
