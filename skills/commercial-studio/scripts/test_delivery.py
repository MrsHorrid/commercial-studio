"""Generated local media only. Requires NumPy, ffprobe and FFmpeg with libx264."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import delivery


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.demo = cls.root/"A #1 & thử.mp4"
        cls.quiet = cls.root/"silent.mp4"
        cls.blank = cls.root/"blank.mp4"
        cls.mute = cls.root/"mute.mp4"
        cls.short = cls.root/"early.mp4"
        cls.novideo = cls.root/"radio.mp4"
        tone = "sine=frequency=440:sample_rate=48000:duration=1"
        image = "testsrc2=s=90x160:r=24:duration=1"
        for target, video, sound in [
            (cls.demo, image, tone), (cls.quiet, image, None),
            (cls.blank, "color=black:s=160x90:r=24:duration=1", tone),
            (cls.mute, image, "anullsrc=r=48000:cl=stereo:d=1"),
            (cls.short, image, "sine=frequency=900:duration=0.48"),
            (cls.novideo, None, tone),
        ]:
            args = ["ffmpeg","-nostdin","-v","error","-n"]
            for stream in (video, sound):
                if stream:
                    args += ["-f","lavfi","-i",stream]
            subprocess.run(args+["-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",
                                 str(target)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_check(self, code, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = delivery.main(list(map(str,args)))
        self.assertEqual(result, code, out.getvalue())
        return out.getvalue()

    def test_player_and_report(self):
        page, report = self.root/"Watch.html", self.root/"report.json"
        sub = self.root/"demo.srt"
        sub.write_text('1\n00:00:00,100 --> 00:00:01,000\n</script><b>Привет</b>\n', encoding="utf8")
        self.run_check(0,self.demo,"--player",page,"--report",report,"--srt",sub,
                       "--title",'<img src="hostile">__W__',"--expect-frames",24,
                       "--fps",24,"--size","90x160")
        data = json.loads(report.read_text(encoding="utf8"))
        self.assertEqual(data["picture"]["frames"],24)
        self.assertEqual(data["caption_count"],1)
        self.assertTrue(data["sound"]["signal_detected"])
        markup = page.read_text(encoding="utf8")
        self.assertIn("A%20%231%20%26%20th%E1%BB%AD.mp4",markup)
        self.assertNotIn(str(self.root),markup)
        self.assertIn("data:image/jpeg;base64,",markup)
        self.assertEqual(markup.count("</script>"),1)
        self.assertIn(r"\u003c/script>",markup)
        self.assertIn("&lt;img src=&quot;hostile&quot;&gt;__W__",markup)
        self.assertIn("aspect-ratio:90/160",markup)
        self.assertNotIn("__CUES__",markup)
        self.run_check(1,self.demo,"--player",page)
        self.assertEqual(page.read_text(encoding="utf8"),markup)

    def test_audio_only_fails(self):
        self.assertIn("picture track",self.run_check(1,self.novideo,"--allow-silent"))

    def test_blank_fails(self):
        self.assertIn("black or white",self.run_check(1,self.blank))

    def test_silent_is_explicit(self):
        for movie in [self.mute,self.quiet]:
            self.run_check(1,movie)
            self.run_check(0,movie,"--allow-silent")

    def test_sound_stops_early(self):
        self.assertIn("lengths disagree",self.run_check(1,self.short))

    def test_wrong_specs(self):
        for flag, target in [("--expect-frames",25),("--fps","24000/1001"),("--size","160x90")]:
            self.assertIn("Unexpected",self.run_check(1,self.demo,flag,target))

    def test_scope_and_collisions(self):
        folder = self.root/"new"
        folder.mkdir()
        self.run_check(1,self.demo,"--player",folder/"Watch.html")
        self.run_check(1,self.demo,"--report",folder/"report.txt")
        self.assertFalse(any(folder.iterdir()))

    def test_overlapping_and_late_cues(self):
        for end in ["00:00:00,900","00:00:01,123"]:
            srt = self.root/"overlap.srt"
            srt.write_text("00:00:00,000 --> 00:00:00,700\nA\n\n00:00:00,600 --> "+end+"\nB\n",encoding="utf8")
            with self.assertRaises(ValueError):
                delivery.read_cues(srt,1)
        srt.write_text("00:00:00,500 --> 00:00:01,050\nAfter\n",encoding="utf8")
        with self.assertRaises(ValueError):
            delivery.read_cues(srt,1)

    def test_ranges(self):
        self.assertEqual(delivery.runs([True,True,False,True,False,True,True],2),[[0,2],[5,7]])
        self.assertEqual(delivery.runs([False,False],1),[])


if __name__ == "__main__":
    unittest.main()
