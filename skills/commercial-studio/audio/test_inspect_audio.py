"""Offline checks for audio evidence. Run with python -B test_inspect_audio.py."""
import json
import unittest

import numpy as np
import inspect_audio as ia


def blank(ticks=100):
    return np.zeros((ticks * ia.HOP, 2), dtype=np.float32)


def mark(x, a, b, level):
    x[a*ia.HOP:b*ia.HOP] = level


class AudioEvidence(unittest.TestCase):
    def test_phrase_bridge_and_threshold(self):
        v = blank()
        mark(v, 5, 17, .1)
        mark(v, 35, 60, .1)  # 180 ms gap joins
        mark(v, 79, 95, .005)  # quieter than the default threshold
        a = ia.analyze({"mix":v, "voice":v}, splits=[.5], gate=-50)
        self.assertEqual(a["voice_activity"]["phrases_s"], [[.05,.6],[.79,.95]])
        self.assertEqual(a["voice_activity"]["sections"][0]["occupied_pct"], 90)
        self.assertEqual(a["voice_activity"]["total"]["occupied_s"], .71)
        b = ia.analyze({"mix":v, "voice":v})
        self.assertEqual(b["voice_activity"]["total"]["occupied_s"], .55)

    def test_no_voice_inference_from_full_mix(self):
        x = blank()
        mark(x, 19, 80, .15)
        r = ia.analyze({"mix":x})
        self.assertNotIn("voice_activity", r)
        self.assertNotIn("listen_for_masking", r)
        self.assertEqual(r["quiet_mix_s"], [[.80,1.]])

    def test_mono_cancellation(self):
        x = blank()
        mark(x, 0, 100, (.3,.3))
        mark(x, 55, 88, (.3,-.3))
        t = ia.analyze({"mix":x})["tracks"]["mix"]
        self.assertEqual(t["mono_loss_over_6db_s"], [[.55, .88]])
        self.assertLess(t["mono_delta_db"], -1.5)

    def test_separate_cue_offsets(self):
        v, m, fx = blank(), blank(), blank()
        mark(v, 65, 80, .5)
        mark(m, 50, 51, .3)
        mark(fx, 46, 47, .25)
        r = ia.analyze({"mix":v+m+fx, "voice":v, "music":m, "effects":fx}, cues=[.5,.7,.9])
        a,b,c = r["cue_candidates"]
        self.assertEqual(a["effects"]["offset_ms"], -40)
        self.assertEqual(a["music"]["offset_ms"], 0)
        self.assertEqual(a["mix"]["offset_ms"], 150)
        self.assertEqual(a["until_voice_ms"], 150)
        self.assertEqual(b["until_voice_ms"], 0)
        self.assertIsNone(c["until_voice_ms"])
        self.assertEqual(r["mix_minus_stems_rms_dbfs"], -120.)

    def test_masks_and_short_input(self):
        v, m, fx = blank(), blank(), blank()
        mark(v, 0, 100, .1)
        mark(m, 25, 50, .2)
        mark(m, 50, 75, .05)
        r = ia.analyze({"mix":v+m+fx, "voice":v, "music":m, "effects":fx})
        self.assertEqual(r["listen_for_masking"], [{"range_s":[.25,.50],"voice_minus_bed_db":-6.02}])
        tiny=blank(3)
        short=ia.analyze({"mix":tiny, "voice":tiny, "music":tiny, "effects":tiny}, cues=[.02])
        self.assertIsNone(short["cue_candidates"][0]["mix"])
        self.assertEqual(short["listen_for_masking"], [])
        json.dumps(short, allow_nan=False)

    def test_misalignment_and_invalid_ranges(self):
        with self.assertRaisesRegex(ValueError, "different lengths"):
            ia.analyze({"mix":blank(), "voice":blank(99)})
        for bad in [{"splits":[.8,.1]}, {"splits":[0]}, {"cues":[1.]},
                    {"gate":float("inf")}, {"cues":[float("nan")]}]:
            with self.assertRaises(ValueError):
                ia.analyze({"mix":blank()}, **bad)


if __name__ == "__main__":
    unittest.main()
