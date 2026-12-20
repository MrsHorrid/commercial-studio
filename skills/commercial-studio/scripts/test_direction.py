"""Behavior checks, including the removable-product failure. Fixtures are synthetic."""
import json
from pathlib import Path
import tempfile
import unittest

from direction import PHASES, PROMPTS
from studio import inspect, build, read


def example():
    return read(Path(__file__).resolve().parents[1]/"assets"/"pitch.json")


def finished():
    # Test data only. These statements do not report audience research.
    p = example()
    p.update(phase="finish")
    for b in p["beats"]:
        b.update(decision="keep")
    d = p["direction"]
    d.update(rough_test="Timed boards compared in a vertical player.",
             hardest_join="Hold the room letter through the camera change.",
             control="Clean cut to the same letter.",
             look=dict(type="One cut of grotesk",color="Red on cool gray",
                       light="Light from stage left",material="Vinyl label",
                       camera="Locked at label height",rhythm="Short bursts with long holds",
                       frames=[2,108,276]),
             musical_turn="The rehearsal stops on the route change.",
             recall="The band made the right room.",attribution="The updated room in the schedule.",
             next_step="Check the change log.",delivery="Phone, master and package reopened.",
             revision_test="The second crop held the letter through the turn.")
    for lens in PROMPTS:
        d["reviews"][lens]=dict(by="model",status="keep",frame=120,version=p["version"],
                                 observation="Simulated observed state for "+lens,
                                 alternative="Locked close shot",result="The letter stayed in view.")
    return p


class DirectionTests(unittest.TestCase):
    def kinds(self,p,phase=None):
        return {f["kind"] for f in inspect(p,phase)}

    def test_real_counterexample_as_a_legacy_timing_sheet(self):
        p = dict(title="Clip",version="old",frames=1080,fps=30,promise="Find an idea",
                 viewer="Buyer",a={"name":"A"},b={"name":"B"},
                 beats=[dict(start=0,end=1080,name="Jump",role="payoff",sound="Splash",
                             picture="Dog jumps into pool",basis="illustration",
                             decision="revise",test="What did we learn?")])
        self.assertEqual(self.kinds(p),{"revision","link"})
        self.assertIn("direction",self.kinds(p,"concept"))

    def test_concept_is_not_finished(self):
        p=example()
        self.assertEqual(inspect(p),[])
        self.assertTrue(self.kinds(p,"design") >= {"review","look"})
        self.assertTrue(self.kinds(p,"finish") >= {"first","decision"})
        self.assertFalse(inspect(finished()))

    def test_asserted_fact_must_be_linked_and_observable(self):
        p=example()
        d=p["direction"]
        d["evidence"]=[]
        self.assertIn("proof",self.kinds(p))
        d["evidence"]=["unobserved claim"]
        self.assertIn("proof",self.kinds(p))
        p=example()
        p["beats"][2]["needs"]=[]
        self.assertIn("link",self.kinds(p))
        p=example()
        p["beats"][1].pop("witness")
        self.assertIn("proof",self.kinds(p))
        p=example()
        p["beats"][1]["observed"]=p["beats"][1]["end"]
        with self.assertRaises(ValueError):
            inspect(p)

    def test_product_cannot_be_removed_even_if_proof_is_present(self):
        p=example()
        p["direction"].update(removal="survives",solved_at=5)
        self.assertTrue({"spoiler","removal"} <= self.kinds(p))

    def test_cannot_hide_an_unexplained_hero_shot_behind_a_valid_payoff(self):
        p=example()
        p["beats"][-1]["role"]="payoff"
        p["direction"]["action_in_picture"]="The invitation is visible over the last shot."
        self.assertIn("link",self.kinds(p))
        p["beats"][-1]["needs"]=p["direction"]["evidence"]
        self.assertFalse(inspect(p))

    def test_uninterrupted_use_can_itself_be_the_payoff(self):
        p=example()
        p["beats"][1]["role"]="payoff"
        p["beats"][2]["role"]="hold"
        d=p["direction"]
        d["effect"]=p["beats"][1]["observed"]
        self.assertEqual(inspect(p),[])
        d["effect"]-=1
        self.assertIn("order",self.kinds(p))

    def test_an_extra_claim_needs_its_own_inspected_observation(self):
        p=example()
        p["beats"][0].update(basis="recorded",source="log",shows=["case number visible"])
        p["beats"][-1].update(role="payoff",needs=["case number visible"])
        p["direction"]["action_in_picture"]="Call to action on case label."
        self.assertIn("proof",self.kinds(p))
        p["beats"][0].update(witness="Synthetic sample, printed number in the first second.",observed=15)
        self.assertEqual(inspect(p),[])
        p["beats"][0]["witness"]=None
        with self.assertRaises(ValueError):
            inspect(p)

    def test_a_source_without_an_observation_cannot_move_discovery_earlier(self):
        p=example()
        p["beats"][0].update(basis="recorded",source="log",shows=["room reassigned"])
        p["direction"]["solved_at"]=85
        self.assertIn("spoiler",self.kinds(p))
        p["beats"][0].update(witness="Synthetic early view of room assignment.",observed=20)
        self.assertNotIn("spoiler",self.kinds(p))

    def test_early_solution_still_matters_on_paper(self):
        p=example()
        p["beats"][1].pop("observed")
        p["beats"][1]["basis"]="pending"
        p["direction"]["solved_at"]=15
        self.assertTrue({"proof","premature"}<=self.kinds(p))
        p["direction"]["solved_at"]=None
        self.assertIn("solution",self.kinds(p))
        p["direction"]["solved_at"]=185
        self.assertIn("order",self.kinds(p))

    def test_brand_can_sell_an_association_without_an_interface(self):
        p=example()
        d=p["direction"]
        d.update(goal="brand",evidence=[])
        p["beats"][2].pop("needs")
        p["beats"][1]=dict(p["beats"][0],start=p["beats"][1]["start"],end=p["beats"][1]["end"])
        self.assertIn("recognition",self.kinds(p))
        d.update(signature="Red gaffer tape on the cases", return_meaning="The stripe becomes the venue name.")
        self.assertEqual(inspect(p),[])

    def test_different_mechanisms_and_locked_briefs(self):
        p=example()
        d=p["direction"]
        d["routes"][1]["mechanism"]=d["routes"][0]["mechanism"].upper()
        self.assertIn("routes",self.kinds(p))
        d["fixed_by_brief"]="User supplied the finished script."
        self.assertEqual(inspect(p),[])

    def test_reviews_cannot_be_reused_as_independent_or_current(self):
        p=finished()
        p["direction"]["reviews"]["first"]["by"]="self"
        self.assertIn("first",self.kinds(p))
        p["version"]="new"
        self.assertIn("stale",self.kinds(p))
        p=finished()
        p["direction"]["reviews"]["motion"]["status"]="revise"
        self.assertIn("review",self.kinds(p))
        p["direction"]["reviews"]["motion"]["status"]="keep"
        del p["direction"]["reviews"]["motion"]["alternative"]
        self.assertIn("motion comparison",self.kinds(p))

    def test_production_disciplines_follow_the_job(self):
        p=finished()
        for lens in ["voice","plate","reference"]:
            del p["direction"]["reviews"][lens]
        self.assertEqual(inspect(p),[])
        p["direction"].update(voice=True,generated=True,reference=True)
        self.assertTrue({"review","plate","reference"} <= self.kinds(p))
        self.assertNotIn("plate",self.kinds(p,"design"))
        p["direction"]["reviews"]["typo"]={}
        with self.assertRaises(ValueError):
            inspect(p)

    def test_different_clocks_and_rebasing(self):
        p=finished()
        p["a"].update(frames=1725,fps=30,crop="top")
        p["pairs"]=[dict(name="Climax",a=[1190,1350],b=[132,210],observation="The camera opens up.",
                         transfer="Change the field of view on the reveal.",test="What became visible?")]
        self.assertIn("comparison",self.kinds(p))
        p["pairs"][0].update(finding="The room address stays on screen.",decision="keep")
        self.assertEqual(inspect(p),[])
        with tempfile.TemporaryDirectory() as temp:
            f=Path(temp)/"deck.html"
            with self.assertRaises(ValueError):
                build(p,[],f,f.parent)
            p["title"]="Sample </script><script>oops()</script>"
            build(p,[],f,f.parent,True)
            template=(Path(__file__).resolve().parents[1]/"assets"/"screen.html").read_text(encoding="utf-8-sig")
            start,end=template.split("/*PROJECT*/null")
            payload=f.read_text(encoding="utf-8-sig")[len(start):-len(end)]
            self.assertNotIn("</script>",payload)
            data=json.loads(payload)
            self.assertEqual(data["clocks"]["a"],dict(frames=1725,fps=30))
            self.assertEqual(data["clocks"]["b"],dict(frames=300,fps=25))
        for invalid in ([-1,2],[0,1726],[2,2],[1.5,9],[True,10],None):
            p["pairs"][0]["a"]=invalid
            with self.assertRaises(ValueError):
                inspect(p)


if __name__=="__main__":
    unittest.main()
