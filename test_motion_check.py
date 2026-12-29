import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.join(HERE, "motion_check.py")

BASE = {"shots": [
    {"shot": 1, "people": {"a": {"screen_dir": 1, "move": "exiting",
                                  "exit_side": "right", "speed": "slow",
                                  "action": {"id": "reach", "phase_start": 0.0,
                                             "phase_end": 0.6}}}},
    {"shot": 2, "people": {"a": {"screen_dir": 1, "move": "entering",
                                  "entry_side": "left", "speed": "normal",
                                  "action": {"id": "reach", "phase_start": 0.55,
                                             "phase_end": 1.0}}}},
]}


def run(data):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(data, fh)
        path = fh.name
    try:
        proc = subprocess.run([sys.executable, CHECK, path],
                              capture_output=True, text=True)
        return proc.returncode, proc.stdout
    finally:
        os.unlink(path)


class MotionCheck(unittest.TestCase):
    def variant(self, mutate):
        data = copy.deepcopy(BASE)
        mutate(data)
        return run(data)

    def test_positive_example_file(self):
        proc = subprocess.run(
            [sys.executable, CHECK, os.path.join(HERE, "storyboard-motion.json")],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_counterexample_file(self):
        proc = subprocess.run(
            [sys.executable, CHECK,
             os.path.join(HERE, "storyboard-motion-counterexample.json")],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("5 break(s), 1 declared note(s)", proc.stdout)

    def test_clean_base(self):
        code, out = run(BASE)
        self.assertEqual(code, 0, out)

    def test_direction_flip(self):
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"].update(
                screen_dir=-1, entry_side="right"))
        self.assertEqual(code, 1, out)
        self.assertIn("[direction]", out)

    def test_turn_note_excuses_flip(self):
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"].update(
                screen_dir=-1, entry_side="right",
                turn_note="turns back for a forgotten parcel"))
        self.assertEqual(code, 0, out)
        # A shown turn (move=turning, no note) excuses the same-side
        # re-entry too, matching the direction rule.
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"].update(
                screen_dir=-1, entry_side="right", move="turning"))
        self.assertEqual(code, 0, out)

    def test_same_side_reentry(self):
        # Direction stays right but entry side contradicts it and repeats
        # the exit side: both entry_exit breaks must fire.
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"].update(entry_side="right"))
        self.assertEqual(code, 1, out)
        self.assertIn("re-enters", out)

    def test_phase_restart_and_jump(self):
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"]["action"].update(
                phase_start=0.1, phase_end=0.4))
        self.assertIn("restarts", out)
        code, out = self.variant(
            lambda d: d["shots"][0]["people"]["a"]["action"].update(
                phase_end=0.2))
        self.assertIn("jumps ahead", out)

    def test_time_note_excuses_jump_not_restart(self):
        def jump(d):
            d["shots"][0]["people"]["a"]["action"]["phase_end"] = 0.2
            d["shots"][1]["people"]["a"]["time_note"] = "next morning"
        code, out = self.variant(jump)
        self.assertEqual(code, 0, out)

    def test_speed_jump(self):
        code, out = self.variant(
            lambda d: d["shots"][1]["people"]["a"].update(speed="fast"))
        self.assertIn("[speed]", out)

    def test_intentional_bound_to_person_and_single_use(self):
        def two_people(d):
            d["shots"][0]["people"]["b"] = {"screen_dir": 1, "move": "passing",
                                            "speed": "slow"}
            d["shots"][1]["people"]["a"].update(screen_dir=-1,
                                                entry_side="right")
            d["shots"][1]["people"]["b"] = {"screen_dir": -1, "move": "passing",
                                            "speed": "slow"}
            d["shots"][1]["intentional"] = [
                {"rule": "direction", "person": "a", "reason": "gag"}]
        code, out = self.variant(two_people)
        self.assertEqual(code, 1, out)
        # a's direction break is excused; b's is not, and a's same-side
        # re-entry still counts: the excuse covers one rule, one person.
        self.assertIn("2 break(s), 1 declared note(s)", out)

    def test_bad_inputs_exit_2(self):
        cases = [
            lambda d: d["shots"][0]["people"]["a"].update(screen_dir=True),
            lambda d: d["shots"][0]["people"]["a"].update(screen_dir=1.0),
            lambda d: d["shots"][0]["people"]["a"].update(move="floating"),
            lambda d: d["shots"][1]["people"]["a"].update(turn_note="  "),
            lambda d: d["shots"][1]["people"]["a"].update(time_note=123),
            lambda d: d["shots"][0]["people"]["a"]["action"].update(
                phase_start="0"),
            lambda d: d["shots"][0]["people"]["a"]["action"].update(
                phase_start=0.8, phase_end=0.2),
            lambda d: d["shots"][1].update(intentional=[
                {"rule": "luck", "person": "a", "reason": "x"}]),
            lambda d: d["shots"][1].update(intentional=[
                {"rule": "direction", "person": "ghost", "reason": "x"}]),
            lambda d: d["shots"][1].update(intentional=[
                {"rule": "direction", "person": "a", "reason": None}]),
            lambda d: d["shots"][0]["people"]["a"].update(
                move="stationary", screen_dir=0),  # speed still set
            lambda d: d["shots"].append(copy.deepcopy(d["shots"][0])),
            lambda d: d["shots"][0]["people"]["a"].update(move=["passing"]),
            lambda d: d["shots"][0]["people"]["a"].update(speed=["slow"]),
            lambda d: d["shots"][0]["people"]["a"].pop("speed"),
            lambda d: d["shots"][1].update(intentional=[
                {"rule": ["direction"], "person": "a", "reason": "x"}]),
            lambda d: d["shots"][1].update(intentional=[
                {"rule": "direction", "person": ["a"], "reason": "x"}]),
        ]
        for i, mutate in enumerate(cases):
            code, out = self.variant(mutate)
            self.assertEqual(code, 2, f"case {i}: {out}")

    def test_absent_shot_is_not_a_bridge(self):
        # Shot 2 holds only b; a is absent there and returns in shot 3.
        # (The middle shot must really sort between 1 and 3: numbering
        # it 15 would sort it last and 1/3 would stay adjacent.)
        def mutate(d):
            d["shots"].insert(1, {"shot": 2, "people": {"b": {
                "screen_dir": 0, "move": "stationary"}}})
            d["shots"][2]["shot"] = 3
            d["shots"][2]["people"]["a"].update(
                screen_dir=-1, entry_side="right",
                action={"id": "reach", "phase_start": 0.0, "phase_end": 0.5})
        code, out = self.variant(mutate)
        self.assertEqual(code, 1, out)
        self.assertIn("cut 1->3", out)
        # Direction flip, same-side re-entry and phase restart all
        # compare across the absence, not just adjacent shots.
        self.assertIn("3 break(s), 0 declared note(s)", out)


if __name__ == "__main__":
    unittest.main()
