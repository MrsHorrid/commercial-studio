"""Offline planning checks. Run with python -B scripts/test_studio.py."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().with_name("studio.py")


class StudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.file = self.folder / "two shots.json"
        self.demo = dict(start=0, end=30, role="demo", name="Save",
                         picture="Click save", sound="Click", decision="keep",
                         test="Which item was saved?", basis="recorded",
                         source="capture", shows=["saved item"])
        self.payoff = dict(start=30, end=60, role="payoff", name="Recall",
                           picture="Reopen board", sound="Room tone", decision="keep",
                           test="Can you recognize it?", basis="planned", needs=["saved item"])
        self.plan = dict(title="Save for later", version="v01", fps=30, frames=60,
                         viewer="Editor", promise="Recover a saved item",
                         a={"name": "Before"}, b={"name": "After"},
                         sources={"capture": "Save flow take 1"},
                         beats=[self.demo, self.payoff])

    def run_cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", CLI, *args],
                                cwd=self.folder, capture_output=True, encoding="utf-8",
                                timeout=20)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        if status == 1:
            self.assertIn("Studio input error", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def save(self):
        self.file.write_text(json.dumps(self.plan, ensure_ascii=False), encoding="utf-8-sig")

    def check(self, status=0, strict=True):
        self.save()
        args = ["check", self.file]
        if strict:
            args.append("--strict")
        output = self.run_cli(*args, status=status)
        if status != 1:
            return json.loads(output)["questions"]

    def test_init_fractional_rate_creates_unfinished_brief(self):
        self.run_cli("init", self.file, "--title", "Cut 1", "--fps", "30000/1001",
                     "--seconds", "10.01")
        draft = json.loads(self.file.read_text(encoding="utf-8-sig"))
        self.assertEqual((draft["title"], draft["fps"], draft["frames"]),
                         ("Cut 1", "30000/1001", 300))
        self.assertEqual([(b["start"], b["end"]) for b in draft["beats"]], [(0, 300)])
        self.run_cli("check", self.file, status=1)

    def test_init_rejects_invalid_duration_without_creating_file(self):
        for duration in ("0", "-1", "86401"):
            with self.subTest(duration=duration):
                self.run_cli("init", self.file, "--title", "Cut", "--seconds", duration,
                             status=1)
                self.assertFalse(self.file.exists())

    def test_timeline_rejects_gap_overlap_empty_and_uncovered_end(self):
        for start, end in [(31, 60), (29, 60), (30, 30), (30, 59), (30, 61)]:
            with self.subTest(start=start, end=end):
                self.payoff.update(start=start, end=end)
                self.check(status=1)

    def test_only_prior_recordings_supply_evidence(self):
        self.assertEqual(self.check(), [])
        for basis in ("illustration", "planned", "pending"):
            with self.subTest(basis=basis):
                self.demo["basis"] = basis
                flags = self.check(status=2)
                self.assertEqual(flags, self.check(strict=False))
                expected = [("gap", 30)]
                if basis in ("planned", "pending"):
                    expected.append(("source", 0))
                self.assertCountEqual([(f["kind"], f["frame"]) for f in flags], expected)
        self.demo.update(basis="recorded", needs=["saved item"])
        self.assertEqual([(f["kind"], f["frame"]) for f in self.check(2)], [("gap", 0)])
        self.demo["source"] = "unlisted"
        self.check(status=1)

    def test_planned_proof_without_a_downstream_dependency_is_flagged(self):
        self.demo.update(basis="planned")
        self.payoff.update(needs=[])
        self.assertEqual([(f["kind"], f["frame"]) for f in self.check(2)], [("source", 0), ("link", 30)])

    def test_read_length_counts_only_settled_frames(self):
        self.payoff.update(settled=43, read=17)
        self.assertEqual(self.check(), [])
        self.payoff["read"] = 18
        flag, = self.check(status=2)
        self.assertEqual((flag["kind"], flag["frame"]), ("hold", 30))
        self.assertIn("17", flag["text"])

    def test_missing_payoff_prompts_review(self):
        self.payoff["role"] = "bridge"
        flag, = self.check(status=2)
        self.assertEqual((flag["kind"], flag["frame"]), ("question", 0))

    def test_sound_can_lead_across_cut_and_offsets_are_signed(self):
        for intent, attack, valid in [("lead", 29, True), ("lead", 30, False),
                                      ("contact", 30, True), ("contact", 32, False),
                                      ("tail", 31, True), ("tail", 29, False),
                                      ("free", 12, True)]:
            with self.subTest(intent=intent, attack=attack):
                self.payoff.update(landing=30, attack=attack, sync=intent)
                flags = self.check(status=0 if valid else 2)
                if valid:
                    self.assertEqual(flags, [])
                else:
                    flag, = flags
                    self.assertEqual(flag["kind"], "sync")
                    self.assertIn(f"{attack-30:+d}", flag["text"])

    def test_desk_escapes_embedded_data_and_rebases_local_paths(self):
        self.plan["title"] = 'Show </script><script>alert("test")</script>\u2028x\u2029y'
        self.plan["a"]["file"] = "clips/first take.mp4"
        self.plan["stems"] = {"fx": "audio/click.wav"}
        self.demo["basis"] = "illustration"
        self.save()
        out = self.folder / "review" / "desk.html"
        out.parent.mkdir()
        self.run_cli("desk", self.file, out)
        html = out.read_text(encoding="utf-8-sig")
        template = (CLI.parents[1] / "assets" / "desk.html").read_text(encoding="utf-8-sig")
        prefix, suffix = template.split("/*PROJECT*/null")
        self.assertTrue(html.startswith(prefix) and html.endswith(suffix))
        data = html[len(prefix):len(html)-len(suffix)]
        self.assertNotIn("</script", data.lower())
        self.assertNotIn("\u2028", data)
        self.assertNotIn("\u2029", data)
        project = json.loads(data)
        self.assertEqual(project["plan"]["title"], self.plan["title"])
        self.assertEqual(project["plan"]["a"]["file"], "../clips/first take.mp4")
        self.assertEqual(project["plan"]["stems"]["fx"], "../audio/click.wav")
        self.assertEqual(project["issues"][0]["kind"], "gap")
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8-sig")), self.plan)

    def test_csv_unicode_quoted_text_durations_and_formula_prefixes(self):
        self.demo.update(name="=1+1", picture='“Saved”, "again"\nTake 2', owner=" @name",
                         voice="+123", note="-2", shows=["saved item", "board"])
        self.save()
        out = self.folder / "shots.csv"
        self.run_cli("csv", self.file, out)
        with out.open(encoding="utf-8-sig", newline="") as f:
            demo, payoff = csv.DictReader(f)
        self.assertEqual(demo["picture"], self.demo["picture"])
        for k in ("name", "owner", "voice", "note"):
            self.assertEqual(demo[k], "'" + self.demo[k])
        self.assertEqual(float(demo["seconds"]), 1)
        self.assertEqual((demo["shows"], payoff["needs"]), ("saved item / board", "saved item"))

    def test_malformed_and_invalid_inputs_fail_cleanly(self):
        self.file.write_text("{bad", encoding="utf-8")
        self.run_cli("check", self.file, status=1)
        for bad in [dict(fps="1/0"), dict(frames=True), dict(viewer=" "),
                    dict(a=dict(name="A", file="https://example.org/movie.mp4")),
                    dict(b=dict(name="B", file=r"  \/server/movie.mp4")),
                    dict(stems={"fx": "%2f%2fserver/click.wav"}),
                    dict(stems={"score": "music\nbad.wav"}),
                    dict(stems={"vo": r"C:\audio.wav"}), dict(beats=[None])]:
            with self.subTest(bad=bad):
                self.file.write_text(json.dumps({**self.plan, **bad}), encoding="utf-8")
                self.run_cli("check", self.file, status=1)
        for bad in [dict(start=False), dict(read=3), dict(settled=60, read=3),
                    dict(attack=1), dict(landing=60), dict(landing=32, attack=35),
                    dict(landing=32, sync="lead"),
                    dict(needs="item"), dict(role="unknown")]:
            with self.subTest(bad=bad):
                self.plan["beats"][1] = {**self.payoff, **bad}
                self.check(status=1)

    def test_review_markers(self):
        from markers import sheet
        self.assertEqual(len(sheet(self.plan).splitlines()), 3)
        notes = dict(revision="Save for later · v01", frames=60, fps=30,
                     media={"a": "Before", "b": "After"},
                     notes=[dict(frame=35, mix="b", text="Line\n break"),
                            dict(frame=0, mix="a", text="First"),
                            dict(frame=35, mix="bed", text="Snare\thit")])
        lines = sheet(self.plan, notes).splitlines()
        self.assertEqual(lines[1:], ["0\t[a] First", "35\t[b] Line break // [bed] Snare hit"])
        self.assertIn("B = After", lines[0])
        for bad in [dict(revision="v02"), dict(fps=24), dict(frames=62),
                    dict(media=None), dict(notes=[]),
                    dict(notes=[dict(frame=60, mix="solo", text="Out of range")]),
                    dict(notes=[dict(frame=5, mix="a", text="x"*2001)])]:
            with self.subTest(fields=list(bad)), self.assertRaises(ValueError):
                sheet(self.plan, {**notes, **bad})

    def test_existing_files_are_never_replaced(self):
        self.save()
        out = self.folder / "existing"
        out.write_bytes(b"keep me")
        for args in [("init", out, "--title", "New"), ("desk", self.file, out),
                     ("csv", self.file, out)]:
            with self.subTest(command=args[0]):
                self.run_cli(*args, status=1)
                self.assertEqual(out.read_bytes(), b"keep me")


if __name__ == "__main__":
    unittest.main()
