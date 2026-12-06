"""Tests for the pre-analysis photo check and the exposure-tuning chooser."""
import glob
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from gui import capture_check as cc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def scene(w=960, h=540, bright=225, with_surface=True, blur=0.0, drop_frac=0.11):
    """Back-lit drop sitting on a dark surface band (like the lab photos)."""
    im = Image.new("L", (w, h), bright)
    d = ImageDraw.Draw(im)
    band = int(h * 0.72)
    if with_surface:
        d.rectangle((0, band, w, h), fill=int(bright * 0.12))
    r = int(h * drop_frac)
    cx, cy = w // 2, band - r + 3
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(bright * 0.1))
    d.rectangle((cx - r // 2, cy - r // 6, cx + r // 2, cy + r // 10), fill=bright)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


def codes(rep, level=None):
    return {i.code for i in rep.items if level is None or i.level == level}


class CheckTests(unittest.TestCase):
    def test_good_photo_has_no_problems(self):
        rep = cc.analyse(scene(blur=1.2))
        self.assertTrue(rep.ok_to_analyse, rep.lines())
        self.assertEqual(rep.worst, cc.OK, rep.lines())

    def test_no_surface_is_flagged_like_the_users_photo(self):
        rep = cc.analyse(scene(with_surface=False))
        self.assertIn("no_substrate", codes(rep, cc.BAD))
        self.assertFalse(rep.ok_to_analyse)

    def test_blur_detected(self):
        self.assertIn("blurry", codes(cc.analyse(scene(blur=14)), cc.BAD))

    def test_flat_and_black_images(self):
        for img in (Image.new("L", (640, 360), 120), Image.new("L", (640, 360), 3)):
            self.assertIn("no_contrast", codes(cc.analyse(img), cc.BAD))

    def test_drop_cut_by_edge(self):
        im = scene()
        ImageDraw.Draw(im).rectangle((0, 100, 80, 300), fill=10)
        self.assertIn("drop_cut", codes(cc.analyse(im), cc.BAD))

    def test_small_drop_warns(self):
        rep = cc.analyse(scene(drop_frac=0.02))
        self.assertTrue({"drop_small", "no_drop"} & codes(rep))

    def test_suggested_shutter_when_background_dim(self):
        rep = cc.analyse(scene(bright=70), current_shutter_us=4000)
        self.assertGreater(rep.metrics.get("suggested_shutter_us", 0), 4000)

    def test_live_summary_mentions_focus_and_surface(self):
        txt = cc.live_summary(cc.analyse(scene(with_surface=False)))
        self.assertIn("NOT VISIBLE", txt)
        self.assertIn("focus", txt)

    @unittest.skipUnless(glob.glob(str(ROOT / "data/validation/imagej_18aug/*.jpg")), "reference images not present")
    def test_no_false_alarms_on_working_reference_photos(self):
        files = sorted(glob.glob(str(ROOT / "data/validation/imagej_18aug/*.jpg"))) + \
            sorted(glob.glob(str(ROOT / "data/validation/pfotes/*.JPG")))
        flagged = {Path(f).name: rep.lines(True) for f in files for rep in [cc.analyse(f)] if rep.worst != cc.OK}
        self.assertEqual(flagged, {})


class TuningTests(unittest.TestCase):
    def test_picks_brightest_unsaturated(self):
        results = [(us, cc.analyse(scene(bright=min(255, int(255 * us / 18000)) or 5))) for us in
                   (1000, 2000, 4000, 8000, 12000, 16000, 24000, 33000)]
        us, rep = cc.choose_shutter(results)
        self.assertIn(us, (12000, 16000), [(u, round(cc.score_for_tuning(r), 2)) for u, r in results])
        self.assertTrue(rep.ok_to_analyse)

    def test_none_when_all_unusable(self):
        flat = [(us, cc.analyse(Image.new("L", (320, 180), 4))) for us in (1000, 2000)]
        self.assertIsNone(cc.choose_shutter(flat))


if __name__ == "__main__":
    unittest.main()


class FocusAndTuneTests(unittest.TestCase):
    def _scene(self, window_level, blur=0):
        from PIL import Image, ImageDraw, ImageFilter
        im = Image.new("L", (640, 360), 10)
        d = ImageDraw.Draw(im)
        d.rectangle((120, 60, 520, 260), fill=window_level)      # back-light window
        d.ellipse((290, 190, 350, 260), fill=10)                  # drop
        return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im

    def test_focus_index_falls_with_blur(self):
        vals = [cc.focus_index(self._scene(220, b)) for b in (0, 1, 3, 6)]
        self.assertEqual(vals, sorted(vals, reverse=True))
        self.assertGreater(vals[0], 2 * vals[-1])

    def test_tuning_prefers_unsaturated_backlight(self):
        sat = cc.analyse(self._scene(255))
        ok = cc.analyse(self._scene(215))
        self.assertGreater(cc.score_for_tuning(ok), cc.score_for_tuning(sat))
        best = cc.choose_shutter([(12000, sat), (3000, ok)])
        self.assertEqual(best[0], 3000)

    def test_live_summary_shows_focus_numbers(self):
        s = cc.live_summary(cc.analyse(self._scene(215)), 40.0, 55.0)
        self.assertIn("(best 55)", s)


class SaturationGateTests(unittest.TestCase):
    def test_saturated_backlight_is_a_hard_failure(self):
        from PIL import Image, ImageDraw
        im = Image.new("L", (640, 360), 5)
        d = ImageDraw.Draw(im)
        d.rectangle((60, 30, 580, 260), fill=255)
        d.ellipse((290, 190, 350, 260), fill=5)
        rep = cc.analyse(im, 8000)
        self.assertTrue(rep.has("saturated"))
        self.assertEqual(rep.worst, "bad")
        self.assertLess(rep.metrics["suggested_shutter_us"], 8000)

    def test_light_grey_backlight_is_not_flagged(self):
        from PIL import Image, ImageDraw
        im = Image.new("L", (640, 360), 5)
        d = ImageDraw.Draw(im)
        d.rectangle((60, 30, 580, 260), fill=215)
        d.ellipse((290, 190, 350, 260), fill=5)
        self.assertFalse(cc.analyse(im, 4000).has("saturated"))
