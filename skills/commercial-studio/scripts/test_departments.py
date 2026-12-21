"""Repeatable offline production drills. Use unittest discovery from the skill root."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
for folder in ("edit", "direct", "sources", "audio", "after-effects", "review", "scripts"):
    sys.path.insert(0, str(HERE / folder))
import assemble
import rehearse
import coach
import exercise
import drill
import timecheck
import framing
import scout
import selects
import sync


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def quiet(fn, *args, **kwargs):
    with redirect_stdout(StringIO()):
        return fn(*args, **kwargs)


class Job(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="studio-job-")
        self.addCleanup(d.cleanup)
        self.job = Path(d.name).resolve()

    def write(self, rel, data):
        dest = self.job / rel
        dest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
        return dest


class Coach(Job):
    def test_modes_and_lessons(self):
        self.assertEqual(coach.flow("review", ["blender", "sources"]), ["scope", "review"])
        self.assertEqual(
            coach.flow("pitch", ["voice", "sources"]),
            ["scope", "premise", "sequence", "sources", "board"],
        )
        self.assertNotIn("mix", coach.flow("produce", ["silent"]))
        self.assertRaises(ValueError, coach.initialize, "test", "produce", "silent,voice")
        d = coach.initialize("Do a silent review", "review", "silent")
        coach.log(d, self.job, "scope", "First film only", "Leave the edit alone", [], False)
        prompt = coach.prompt(d, self.job)
        self.assertIn("No new edit", prompt)
        self.assertNotIn("Fix the highest-impact", prompt)
        self.assertIn("Leave the project", prompt)

    def test_full_route_offers_small_tasks(self):
        d = coach.initialize("Private vertical cut", "produce", "sources,voice,blender,ae")
        for k in d["sequence"]:
            body = coach.prompt(d, self.job)
            self.assertIn("Stop after this step", body)
            self.assertIn(coach.PROOFS[k], body)
            self.assertTrue((HERE / coach.guide(d, k)).is_file())
            if k == "voice":
                self.assertIn("continuous thought", body)
                self.assertNotIn("Score decisions and silence", body)
            if k == "mix":
                self.assertIn("Score decisions and silence", body)
                self.assertNotIn("continuous thought", body)
            if k == "build":
                self.assertIn("Blender event label", body)
            coach.log(d, self.job, k, "Unavailable in this test", "Keep the step open", [], True)
        summary = coach.report(d, self.job, True)
        self.assertIn("OPEN", summary)
        self.assertNotIn("Record complete", summary)

    def test_reopen_on_change_and_preserve_history(self):
        d = coach.initialize("Short spot", "produce", "voice")
        asset = self.job / "cue.txt"
        asset.write_text("25 fps", encoding="utf-8")
        self.assertRaises(ValueError, coach.log, d, self.job, "voice", "x", "y", [], True)
        coach.log(d, self.job, "scope", "25 fps", "Conform once", [asset.name], False)
        coach.log(d, self.job, "premise", "Choose one take", "Show a complete action", [], False)
        coach.log(
            d,
            self.job,
            "sequence",
            "The last note is missing",
            "Hold back the full phrase",
            [],
            False,
        )
        self.assertRaises(ValueError, coach.log, d, self.job, "voice", "edit", "use it", [], False)
        self.assertFalse(coach.stale(d, self.job))
        asset.write_text("24 fps", encoding="utf8")
        self.assertEqual(coach.stale(d, self.job), [("scope", asset.name)])
        self.assertRaises(ValueError, coach.prompt, d, self.job)
        coach.reopen(d, "scope", "The plate changed")
        self.assertEqual(coach.next_task(d), "scope")
        self.assertEqual(len(d["history"]), 3)
        self.assertTrue(asset.exists())

    def test_local_artifacts_only(self):
        self.assertRaises(ValueError, coach.snapshot, HERE / "LICENSE", self.job)
        self.assertRaises(ValueError, coach.snapshot, self.write("run.json", {}), self.job)


class Shot(Job):
    def test_in_between_failure(self):
        a = framing.check(read(HERE / "direct/crossing.json"))
        self.assertEqual(a, {"count / word": [[2, 11]]})
        self.assertEqual(framing.check(read(HERE / "direct/clear.json")), {})

    def test_rotation(self):
        r = framing.place(
            [2000, 3000], [1080, 1920], [670, 940, 1290, 1098], [130, 560, 886, 916], -7
        )
        self.assertTrue(r["inside_target"])
        self.assertEqual(r["AE_anchor"], [1000, 1500])
        self.assertEqual(len(r["highlight_corners"]), 4)
        self.assertRaises(
            ValueError, framing.place, [40, 40], [90, 90], [20, 0, 42, 20], [0, 0, 40, 40]
        )

    def test_first_cut_is_literal_and_relocatable(self):
        data = read(HERE / "after-effects/first-cut.json")
        text = 'Quoted "words" and \\ paths'
        data["shots"][0]["titles"][0]["text"] = text
        doc = self.write("edit.json", data)
        file = quiet(assemble.compile_plan, doc, "Edit03")
        jsx = file.read_text(encoding="utf-8")
        parsed = json.loads(jsx.split("var plan=", 1)[1].split(";\n", 1)[0])
        self.assertEqual(parsed["shots"][0]["titles"][0]["text"], text)
        self.assertFalse(parsed["headless"])
        self.assertNotIn(str(self.job), jsx)
        self.assertRaises(ValueError, assemble.compile_plan, doc, "Edit03")
        self.assertRaises(ValueError, assemble.compile_plan, doc, "../escape")

    def test_reject_gaps_and_untrusted_keys(self):
        data = read(HERE / "after-effects/first-cut.json")
        data["shots"][1]["start"] += 1
        self.assertRaises(ValueError, assemble.validate, data, self.job)
        data["shots"][1]["start"] -= 1
        data["shots"][1]["constructor"] = "invalid"
        doc = self.write("edit.json", data)
        self.assertRaises(ValueError, assemble.compile_plan, doc, "Edit02")
        self.assertFalse((self.job / "Edit02.jsx").exists())

    def test_ledger_context_quote_and_release(self):
        source = read(HERE / "sources/ledger.json")
        doc = self.write("ledger.json", source)
        self.assertEqual(quiet(scout.ledger, doc), 0)
        self.assertEqual(quiet(scout.ledger, doc, True), 1)
        source[1].update(rights="own", basis="Original exercise")
        self.assertEqual(quiet(scout.ledger, self.write("ledger.json", source), True), 0)
        source[1]["proves"] = "the claim"
        self.assertEqual(quiet(scout.ledger, self.write("ledger.json", source)), 1)
        source[0].update(
            use="quote",
            words="Door",
            speaker="Actor",
            before="Test",
            after="Again",
            compared_to_audio="yes",
        )
        self.assertEqual(quiet(scout.ledger, self.write("ledger.json", source[:1])), 1)
        source[0]["compared_to_audio"] = True
        self.assertEqual(quiet(scout.ledger, self.write("ledger.json", source[:1])), 0)


class Drill(Job):
    def test_measure_samples_not_only_container_length(self):
        def frame(t):
            return dict(best_effort_timestamp_time=str(t), nb_samples=1024)

        self.assertLess(
            timecheck.continuity([frame(0), frame(0.021333), frame(0.042667)], 48000), 0.001
        )
        with self.assertRaisesRegex(ValueError, "sample clock"):
            timecheck.continuity([frame(0), frame(0.021333), frame(0.021354)], 48000)

    def test_identical_brief_and_variant_scoring(self):
        root = self.job / "input"
        quiet(drill.make, root, 41)
        n, order = drill.recipe(41)
        blank = drill.grade(root, root / "decisions.json")
        self.assertFalse(any(blank["decisions"].values()))
        d = dict(
            first_mint_source_frame=n,
            attack_edit_frame=n - 30,
            take_number=order.index("rise") + 1,
            crop_ltrb=[948, 2, 1452, 898],
            use_certified_headline=False,
        )
        path = self.write("submission.json", d)
        self.assertTrue(all(drill.grade(root, path)["decisions"].values()))
        d.update(attack_edit_frame=n - 32, crop_ltrb=[0, 2, 504, 898], use_certified_headline=True)
        bad = drill.grade(root, self.write("submission.json", d))
        self.assertEqual(
            [k for k, v in bad["decisions"].items() if not v], ["placement", "crop", "claim"]
        )
        # Verify against decoded pixels independently of the fixture recipe.
        frames = scout.exact_frames(
            root / "Panel.mp4", scout.probe(root / "Panel.mp4"), [(n - 0.4) / 30, (n + 0.4) / 30]
        )
        self.assertGreater(frames[0][2].getpixel((960, 318))[0], 210)
        self.assertLess(frames[1][2].getpixel((960, 318))[0], 140)
        (root / "Roll.wav").write_bytes(b"changed input")
        self.assertRaisesRegex(ValueError, "fixture changed", drill.grade, root, path)


class Media(Job):
    def create_clip(self):
        path = self.job / "switch.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-n",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=red:s=192x108:r=30:d=5,drawbox=x=0:y=0:w=iw:h=ih:color=lime:t=fill:enable='gte(n,99)'",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=410:sample_rate=48000:duration=5",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                str(path),
            ],
            check=True,
        )
        return path

    def test_playhead_before_and_after_cut(self):
        p = self.create_clip()
        out = self.job / "look.png"
        quiet(scout.sheet, p, out, 3.286, 3.326, 2, [0.5, 0.5], [0.5, 0.5])
        rows = read(out.with_suffix(".json"))["samples"]
        self.assertEqual([r["display_frame"] for r in rows], [98, 99])
        with Image.open(out) as img:
            before = img.getpixel((500, 110))
            after = img.getpixel((1120, 110))
            self.assertGreater(before[0] - before[1], 150)
            self.assertGreater(after[1] - after[0], 150)
        self.assertRaises(ValueError, scout.sheet, p, out, 0.0, 1.0, 1, [0.5, 0.5], [0.5, 0.5])

    def test_handled_plate(self):
        p = self.create_clip()
        out = self.job / "shot.mov"
        quiet(scout.plate, p, out, 2.0, 4.0, "25", 8, True)
        data = read(out.with_suffix(".json"))
        self.assertEqual(data["select"], [8, 58])
        self.assertEqual(data["total_frames"], 66)
        self.assertEqual(data["input_sha256"], scout.fingerprint(p))
        self.assertEqual(data["conformed"]["audio"]["sample_rate"], "48000")
        self.assertEqual(int(data["conformed"]["video"]["nb_frames"]), 66)
        self.assertRaises(ValueError, scout.plate, p, out, 2.0, 4.0, "25", 8, True)

    def recording(self):
        items = np.zeros((48000, 2), np.float32)
        rng = np.random.default_rng(83)
        for at in [4800, 33600]:
            items[at : at + 9600] = rng.integers(-4200000, 4200000, (9600, 2)) / 8388608.0
        p = self.job / "original.wav"
        selects.save(p, items)
        return p, items

    def test_scan_and_sample_exact_edit(self):
        file, items = self.recording()
        bounds = quiet(selects.scan, file, self.job / "listen.csv")
        self.assertEqual(bounds, [[10, 30], [70, 90]])
        plan = self.write(
            "edit.json",
            {
                "fps": 25,
                "frames": 25,
                "clips": [
                    dict(
                        track="Voice",
                        file=file.name,
                        at=5,
                        in_s=0.7,
                        out_s=0.9,
                        fade_ms=[0, 0],
                        caption="בדיקה 2",
                    )
                ],
            },
        )
        out = self.job / "print"
        report = quiet(selects.render, plan, out)
        self.assertEqual(report["samples"], 48000)
        self.assertEqual(report["cuts"][0]["start_sample"], 9600)
        self.assertIn(
            "00:00:00,200 --> 00:00:00,400", (out / "captions.srt").read_text(encoding="utf-8-sig")
        )
        with wave.open(str(file)) as src, wave.open(str(out / "Voice.wav")) as mix:
            src.setpos(33600)
            mix.setpos(9600)
            self.assertEqual(src.readframes(9600), mix.readframes(9600))
        self.assertTrue(
            np.array_equal(selects.read_audio(out / "Mix.wav")[9600:19200], items[33600:43200])
        )
        self.assertRaises(FileExistsError, selects.render, plan, out)

    def test_fractional_timebase_and_rejections(self):
        p, _ = self.recording()
        clip = dict(
            track="Voice",
            file=p.name,
            at=3,
            in_s=0.1,
            out_s=0.3,
            fade_ms=[3, 4],
            caption="S",
            caption_end=9,
        )
        d = {"fps": "30000/1001", "frames": 30, "clips": [clip]}
        out = self.job / "mix"
        r = quiet(selects.render, self.write("take.json", d), out)
        self.assertEqual(r["samples"], 48048)
        self.assertEqual(r["cuts"][0]["start_sample"], 4805)
        self.assertIn(
            "00:00:00,100 --> 00:00:00,300", (out / "captions.srt").read_text(encoding="utf-8-sig")
        )
        for update in [
            {"at": 29},
            {"fade_ms": [148, 100]},
            {"file": "../unavailable.wav"},
            {"in_s": 0.8, "out_s": 1.08},
        ]:
            bad = dict(d, clips=[dict(clip, **update)])
            self.assertRaises(
                ValueError, selects.render, self.write("take.json", bad), self.job / "reject"
            )
        bad = dict(d, clips=[clip, dict(clip, track="Archive")])
        self.assertRaises(
            ValueError, selects.render, self.write("take.json", bad), self.job / "reject"
        )
        self.assertFalse((self.job / "reject").exists())

    def test_sync_checks_signed_offset_and_polarity(self):
        p, waveform = self.recording()
        delayed = self.job / "delay.wav"
        selects.save(delayed, np.roll(waveform, 2400, axis=0))
        r = sync.audit(p, delayed, [(0.1, 0.1, 0.18), (0.7, 0.75, 0.18)])
        self.assertEqual(r[0]["status"], "check offset")
        self.assertAlmostEqual(r[0]["offset_ms"], 50, delta=0.25)
        self.assertEqual(r[1]["status"], "aligned")
        inv = self.job / "phase.wav"
        selects.save(inv, -waveform)
        self.assertEqual(sync.audit(p, inv, [(0.1, 0.1, 0.18)])[0]["status"], "check polarity")

    def test_worked_film(self):
        root = self.job / "lab"
        quiet(exercise.create, root)
        with Image.open(root / "Print.png") as print_file:
            self.assertEqual(print_file.size, (2000, 2560))
        report = read(root / "mix/cuts.json")
        self.assertEqual(report["frames"], 357)
        self.assertEqual(report["samples"], 357 * 1920)
        anchors = sync.audit(
            root / "Roll.wav",
            root / "mix/Mix.wav",
            [(0.20, 1.76, 0.72), (2.20, 5.60, 0.98), (2.20, 11.68, 0.95)],
        )
        self.assertEqual([a["status"] for a in anchors], ["aligned"] * 3)


class Rehearsals(Job):
    def picture(self):
        leaf = "한 컷.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-f",
                "lavfi",
                "-i",
                "color=red:s=48x80:r=25:d=0.4",
                "-f",
                "lavfi",
                "-i",
                "color=blue:s=48x80:r=25:d=0.4",
                "-filter_complex",
                "[0:v][1:v]concat=n=2:v=1:a=0",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                str(self.job / leaf),
            ],
            check=True,
        )
        return leaf

    def test_reorder_pixels_and_place_sound(self):
        leaf = self.picture()
        rng = np.random.default_rng(9)
        signal = rng.uniform(-0.17, 0.17, 16 * 1920)
        selects.save(self.job / "cue.wav", np.column_stack((signal, signal)))
        plan = {
            "fps": 25,
            "video": [[leaf, 12, 20], [leaf, 0, 10]],
            "audio": [["cue.wav", 2, 14, 5, -3]],
        }
        film = self.job / "result.mp4"
        quiet(rehearse.make, plan, self.job, film)
        self.assertEqual(rehearse.probe(film), (48, 80, 25, 18, True))
        rgb = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(film),
                "-an",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
        )
        colors = np.frombuffer(rgb, dtype="u1").reshape(18, 80, 48, 3).mean(axis=(1, 2))
        self.assertTrue((colors[:8, 2] > 220).all() and (colors[8:, 0] > 220).all())
        audit = sync.audit(self.job / "cue.wav", film, [(0.14, 0.26, 0.22)])
        self.assertEqual(audit[0]["status"], "aligned")
        with self.assertRaises(ValueError):
            quiet(rehearse.make, plan, self.job, film)

    def test_picture_cut_has_no_implied_sound(self):
        leaf = self.picture()
        film = self.job / "silent.mp4"
        quiet(rehearse.make, {"fps": 25, "video": [[leaf, 7, 20]]}, self.job, film)
        self.assertEqual(rehearse.probe(film), (48, 80, 25, 13, False))

    def test_bad_media_and_durations(self):
        leaf = self.picture()
        for row in [
            [leaf, 1, 21],
            [leaf, -1, 3],
            [leaf, False, 1],
            [leaf, 3, 3],
            ["../other.mp4", 0, 1],
        ]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                rehearse.prepare({"fps": 25, "video": [row]}, self.job)
        plan = {"fps": 25, "video": [[leaf, 0, 18]], "audio": [["absent.wav", 0, 6, 13, 0]]}
        with self.assertRaisesRegex(ValueError, "placement"):
            rehearse.prepare(plan, self.job)
        with self.assertRaisesRegex(ValueError, "Match size"):
            rehearse.prepare({"fps": 30, "video": [[leaf, 0, 12]]}, self.job)


if __name__ == "__main__":
    unittest.main()
