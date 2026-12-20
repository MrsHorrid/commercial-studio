"""Fixture-only tests of notes, study, listening and local case retrieval."""
from pathlib import Path
import contextlib
import io
import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

from library import audio_check, BASE, search, validate
from markers import screening
from studio import read
from study import peaks, ranges, report, sheet
from paper import captions, trial
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"audio"))
import audition


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.p=read(BASE.with_name("pitch.json"))
        self.p["a"].update(frames=1725,fps=30)
        self.p["pairs"]=[dict(name="Same job",a=[1230,1320],b=[100,150])]
        rev=self.p["title"]+" · "+self.p["version"]
        sig=[rev,dict(a=dict(frames=1725,fps=30),b=dict(frames=300,fps=25)),
             [[[0,1725],[0,300]],[[1230,1320],[100,150]]]]
        self.exp=dict(format="screen-2",revision=rev,signature=json.dumps(sig),
                      media=dict(a=self.p["a"]["name"],b=self.p["b"]["name"]),notes=[
                       dict(part=1,time=.2,view="ab",mix="b",a=1236,b=105,text="paired"),
                       dict(part=1,time=2.5,view="ab",mix="a",a=1305,b=149,text="hold"),
                       dict(part=0,time=1,view="a",mix="mute",a=30,text="reference only")])

    def test_notes_are_projected_to_native_clocks(self):
        a,b=(screening(self.p,self.exp,k) for k in ("a","b"))
        self.assertIn("STUDIO1\t1725\t30.",a)
        self.assertIn("1236\t[b] paired",a)
        self.assertIn("105\t[b] paired",b)
        self.assertIn("1305\t[a] hold",a)
        self.assertIn("149\t[a] hold",b)
        self.assertIn("reference only",a)
        self.assertNotIn("reference only",b)

    def test_removal_is_a_paper_comparison_not_a_spoiler_verdict(self):
        self.p["direction"]["probe_terms"]=["door","room"]
        srt="1\r\n00:00:00,100 --> 00:00:01,400\r\nWhich door?\r\n\r\n2\r\n00:00:03.000 --> 00:00:04.100\r\nNew room\r\nshown\r\n\r\n3\r\n00:00:06,200 --> 00:00:07,000\r\nTurn right."
        out=trial(self.p,srt)
        self.assertEqual(out["remaining_copy"],"Which door?")
        self.assertEqual(out["crossing_cues"],["Turn right."])
        self.assertEqual(out["proof_at"],4.64)
        self.assertEqual(out["before_evidence"][0]["terms"],["door"])
        self.p["beats"][1]["omit"]=False
        self.assertIn("New room shown",trial(self.p,srt)["remaining_copy"])
        for bad in ("","00:01:00,000 --> 00:02:00,000\nPast end", "00:00:02,050 --> 00:00:01,000\nHi"):
            with self.assertRaises(ValueError):
                trial(self.p,bad)

    def test_cannot_move_a_note_to_another_cut(self):
        with self.assertRaises(ValueError):
            screening(self.p,{**self.exp,"revision":"other"},"b")
        with self.assertRaises(ValueError):
            screening(self.p,{**self.exp,"media":dict(a="manual",b="manual")},"b")
        self.p["pairs"][0]["a"][1]+=1
        with self.assertRaises(ValueError):
            screening(self.p,self.exp,"a")

    def test_repeat_does_not_make_a_later_line_an_early_answer(self):
        p=self.p
        p["direction"]["probe_terms"]=["room"]
        p["beats"][2]["voice"]="Right room."
        p["beats"][3].update(basis="recorded",source="log",observed=265,
            shows=["room reassigned"],witness="Recap of the same room assignment.")
        self.assertEqual(trial(p)["proof_at"],4.64)
        self.assertEqual(trial(p)["before_evidence"],[])
        p["direction"]["evidence"].append("confirmed delivery")
        self.assertIsNone(trial(p)["proof_at"])
        self.assertEqual(trial(p)["missing_evidence"],["confirmed delivery"])
        p["beats"][3]["shows"].append("confirmed delivery")
        self.assertEqual(trial(p)["proof_at"],10.6)
        self.assertEqual(trial(p)["before_evidence"][0]["text"],"Right room.")

    def test_copy_can_be_a_question_without_deciding_the_verdict(self):
        from studio import inspect
        p=self.p
        p["pairs"]=[]
        p["direction"]["probe_terms"]=["door"]
        p["beats"][0]["voice"]="Which door?"
        self.assertEqual(trial(p)["before_evidence"][0]["terms"],["door"])
        self.assertEqual(inspect(p),[])

    def test_no_false_or_unseen_times(self):
        note=self.exp["notes"][0]
        for changed in (dict(b=106),dict(time=-1),dict(view="a"),dict(mix="unknown"),
                        dict(part=2),dict(text="  "),dict(a=False),dict(time=1e11)):
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                screening(self.p,{**self.exp,"notes":[dict(note,**changed)]},"b")


class LocalTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder=Path(d.name)
        self.paths=[self.folder/"One & two.wav",self.folder/"Three # four.wav"]
        for file,level in zip(self.paths,[.12,.03]):
            with wave.open(str(file),"wb") as w:
                w.setparams((1,2,16000,0,"NONE","NONE"))
                x=np.array(np.sin(np.arange(32000)*math.pi*.055)*level*32767,dtype="<i2")
                x[:8000]=0
                w.writeframes(x.tobytes())

    def test_volume_matching_and_blind_order(self):
        out=self.folder/"Listen.html"
        with contextlib.redirect_stdout(io.StringIO()):
            audition.build(self.paths,[(.55,1.88),(.6,1.7)],out,"Best </script> cue?")
        a,b=out.read_text(encoding="utf-8").split("const data=",1)[1].split(";\n",1)
        self.assertNotIn("</script>",a)
        pair=json.loads(a)["clips"]
        self.assertEqual({x["name"] for x in pair},{x.name for x in self.paths})
        self.assertTrue(any("%23" in x["src"] for x in pair))
        self.assertAlmostEqual(min(x["gain"] for x in pair),.25,delta=.01)
        self.assertLessEqual(max(x["gain"] for x in pair),1.)
        levels=[x["lufs"]+20*math.log10(x["gain"]) for x in pair]
        self.assertAlmostEqual(*levels,places=6)
        with self.assertRaises(ValueError):
            audition.build(self.paths,[None,None],out,"Do not overwrite")

    def test_reject_silence_or_bad_time(self):
        for interval in ((0,.45),(-.5,.65),(0,.3),(1,2.8),(1.8,.9)):
            with self.subTest(interval=interval),self.assertRaises(ValueError):
                audition.excerpt(self.paths[0],interval,self.folder)

    def test_library_separates_cases_and_tests_local_provenance(self):
        records=validate(read(BASE))
        self.assertTrue(search(records,["SOUND","silence"],"lesson"))
        with self.assertRaises(ValueError):
            validate(records+[records[0]])
        test=dict(records[0],stage="kept")
        with self.assertRaises(ValueError):
            validate([test])
        sound=dict(test,kind="sound",family="room",file=self.paths[0].name,
                   rights="Synthetic test tone",start=.7,end=1.5)
        audio_check(sound,self.folder,{})
        self.assertEqual(len(sound["digest"]),64)
        for bad in ({"file":"../invalid.wav"},{"end":4},{"digest":"replaced"}):
            with self.assertRaises(ValueError):
                audio_check(dict(sound,**bad),self.folder,{})

    def test_signal_candidates_and_boundaries(self):
        self.assertEqual(ranges(np.array([1,1,0,1,0,1,1,1]),2),[(0,2),(5,8)])
        self.assertEqual(peaks(np.array([0,50,52,20,1,10]),3,3),[2,5])
        self.assertEqual(peaks(np.zeros(5),1,4),[])

    def test_study_measures_cut_and_quiet_on_an_unrelated_test_pattern(self):
        # Tiny two-colour, two-second unit-test fixture. No user media touched.
        clip=self.folder/"signal.mkv"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                        "color=c=black:s=64x80:d=1:r=25[dark];color=c=white:s=64x80:d=1:r=25[light];[dark][light]concat=n=2:v=1:a=0",
                        "-i",str(self.paths[0]),"-c:v","ffv1","-c:a","pcm_s16le",str(clip)],check=True)
        r=report(clip,True,5)
        self.assertEqual(r["decoded_frames"],50)
        self.assertEqual(r["picture_peaks"][0]["frame"],25)
        self.assertEqual(r["quiet_s"][0],[0.,.5])
        self.assertEqual(sheet(clip,[0,24,25,49],True).count("data:image/jpeg"),4)
        for invalid in ([0,50],[4,3],[2,2],[]):
            with self.assertRaises(ValueError):
                sheet(clip,invalid)


if __name__=="__main__":
    unittest.main()
