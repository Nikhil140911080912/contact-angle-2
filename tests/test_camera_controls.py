import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gui import camera, camera_controls as cc


class T(unittest.TestCase):
    def test_roundtrip_positions(self):
        for spec in cc.SLIDERS:
            for pos in (0, 1, 300, 777, cc.POS_MAX):
                v = cc.pos_to_value(spec, pos)
                p2 = cc.value_to_pos(spec, v)
                self.assertEqual(cc.pos_to_value(spec, p2), v, (spec.key, pos))

    def test_shutter_auto_end(self):
        sp = cc.SPEC["shutter_us"]
        self.assertIsNone(cc.pos_to_value(sp, 0))
        self.assertEqual(cc.pos_to_value(sp, cc.POS_MAX), 66000)
        self.assertEqual(cc.format_value(sp, None), "Auto")

    def test_defaults_add_no_flags(self):
        s = cc.CameraControls().to_capture_settings()
        cmd = camera.build_capture_command(camera.Backend("csi", "x", "rpicam-still"), Path("o.jpg"), s)
        for f in ("--brightness", "--contrast", "--sharpness", "--ev", "--shutter", "--gain"):
            self.assertNotIn(f, cmd)
        self.assertIn("2592", cmd)

    def test_flags(self):
        c = cc.CameraControls(shutter_us=4000, gain=2.0, brightness=0.1, contrast=1.3, sharpness=0, ev=-1)
        cmd = camera.build_capture_command(camera.Backend("csi", "x", "rpicam-still"), Path("o.jpg"), c.to_capture_settings())
        i = cmd.index
        self.assertEqual(cmd[i("--shutter") + 1], "4000")
        self.assertEqual(cmd[i("--gain") + 1], "2.0")
        self.assertEqual(cmd[i("--sharpness") + 1], "0")
        self.assertEqual(cmd[i("--ev") + 1], "-1")

    def test_save_load_and_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sub" / "c.json"
            cc.save(cc.CameraControls(shutter_us=1000, contrast=9, mode_index=99), p)
            c = cc.load(p)
            self.assertEqual(c.contrast, 2.0)       # clamped
            self.assertEqual(c.mode_index, len(cc.OV5647_MODES) - 1)
            p.write_text("{bad")
            self.assertEqual(cc.load(p), cc.CameraControls())


if __name__ == "__main__":
    unittest.main()


class ZoomTests(unittest.TestCase):
    def test_no_zoom_no_roi(self):
        s = cc.CameraControls().to_capture_settings()
        self.assertIsNone(s.roi)
        cmd = camera.build_capture_command(camera.Backend("csi", "x", "rpicam-still"), Path("o.jpg"), s)
        self.assertNotIn("--roi", cmd)
        self.assertNotIn("--mode", cmd)

    def test_zoom_window_and_mode(self):
        c = cc.CameraControls(zoom=2.0, pan_x=0.0, pan_y=1.0)
        s = c.to_capture_settings()
        x, y, w, h = s.roi
        self.assertAlmostEqual(w, 0.5)
        self.assertAlmostEqual(h, 0.5)
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 0.5)               # panned to the bottom edge
        self.assertEqual((s.width, s.height), (1296, 972))   # only 1296 real pixels across
        cmd = camera.build_capture_command(camera.Backend("csi", "x", "rpicam-still"), Path("o.jpg"), s)
        self.assertEqual(cmd[cmd.index("--mode") + 1], "2592:1944")
        self.assertIn("--roi", cmd)

    def test_16_9_window_keeps_aspect(self):
        c = cc.CameraControls(zoom=1.5, mode_index=2)  # 1280x720
        x, y, w, h = c.roi()
        self.assertAlmostEqual((w * 2592) / (h * 1944), 16 / 9, places=3)
        self.assertLessEqual(x + w, 1.0 + 1e-9)
        self.assertLessEqual(y + h, 1.0 + 1e-9)

    def test_window_always_inside_sensor(self):
        for z in (1.1, 3.3, 8.0):
            for p in (0.0, 0.5, 1.0):
                x, y, w, h = cc.CameraControls(zoom=z, pan_x=p, pan_y=p, mode_index=3).roi()
                self.assertGreaterEqual(x, 0); self.assertGreaterEqual(y, 0)
                self.assertLessEqual(x + w, 1.0 + 1e-9); self.assertLessEqual(y + h, 1.0 + 1e-9)

    def test_zoom_sliders_exist_on_page_1(self):
        self.assertEqual([s.key for s in cc.SLIDERS if s.page == 1], ["zoom", "pan_x", "pan_y"])
