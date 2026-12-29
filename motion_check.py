#!/usr/bin/env python3
"""Motion-continuity check across cuts (Lapis drill, 2026-12-30).

Each shot lists people with screen_dir (-1/0/1), move, entry/exit side,
speed, and optionally an ongoing action with phase_start/phase_end.
Rules: direction, entry_exit, phase, speed. Each person is
compared with their last appearance (absence is not a bridge);
a head-on stationary appearance resets direction/entry/speed.
Declared breaks: intentional [{rule, person, reason}] bound to one
person, each excusing at most one break, reported as notes.
Exit codes: 0 clean, 1 breaks, 2 bad input.
"""
import json
import sys

RULES = {"direction", "entry_exit", "phase", "speed"}
MOVES = {"stationary", "entering", "exiting", "passing", "turning"}
SIDES = {"left", "right"}
SPEEDS = {"slow": 0, "normal": 1, "fast": 2}
NOTES = ("turn_note", "time_note", "speed_note")
# Match-on-action window: a little overlap is normal, a small ellipsis
# is invisible. Outside this, the action restarts or jumps.
PHASE_MIN, PHASE_MAX = -0.20, 0.30


class BadInput(Exception):
    pass


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_person(shot_no, name, p):
    where = f"shot {shot_no} {name}"
    if not isinstance(p, dict):
        raise BadInput(f"{where}: person must be an object")
    d = p.get("screen_dir")
    if not isinstance(d, int) or isinstance(d, bool) or d not in (-1, 0, 1):
        raise BadInput(f"{where}: screen_dir must be integer -1/0/1")
    move = p.get("move")
    if not isinstance(move, str) or move not in MOVES:
        raise BadInput(f"{where}: move must be one of {sorted(MOVES)}")
    for key in ("entry_side", "exit_side"):
        if p.get(key) is not None and (not isinstance(p.get(key), str) or p.get(key) not in SIDES):
            raise BadInput(f"{where}: {key} must be left/right/null")
    if move == "entering" and p.get("entry_side") is None:
        raise BadInput(f"{where}: entering needs entry_side")
    if move == "exiting" and p.get("exit_side") is None:
        raise BadInput(f"{where}: exiting needs exit_side")
    speed = p.get("speed")
    if speed is not None and (not isinstance(speed, str) or speed not in SPEEDS):
        raise BadInput(f"{where}: speed must be slow/normal/fast/null")
    if move == "stationary" and (d != 0 or speed is not None):
        raise BadInput(f"{where}: stationary means screen_dir 0 and no speed")
    if move in ("entering", "exiting", "passing") and d == 0:
        raise BadInput(f"{where}: {move} needs a nonzero screen_dir")
    if move in ("entering", "exiting", "passing", "turning") and speed is None:
        raise BadInput(f"{where}: moving person needs speed")
    for note in NOTES:
        if note in p and p[note] is not None:
            if not isinstance(p[note], str) or not p[note].strip():
                raise BadInput(f"{where}: {note} must be a non-empty string")
    action = p.get("action")
    if action is not None:
        if not isinstance(action, dict):
            raise BadInput(f"{where}: action must be an object or null")
        if not isinstance(action.get("id"), str) or not action["id"].strip():
            raise BadInput(f"{where}: action.id must be a non-empty string")
        for key in ("phase_start", "phase_end"):
            v = action.get(key)
            if not is_num(v) or not (0 <= v <= 1):
                raise BadInput(f"{where}: action.{key} must be a number in 0..1")
        if action["phase_end"] < action["phase_start"]:
            raise BadInput(f"{where}: phase_end before phase_start")


def load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise BadInput(str(exc))
    if not isinstance(data, dict) or not isinstance(data.get("shots"), list) \
            or not data["shots"]:
        raise BadInput("top level needs a non-empty shots list")
    seen = set()
    for shot in data["shots"]:
        if not isinstance(shot, dict):
            raise BadInput("each shot must be an object")
        no = shot.get("shot")
        if not isinstance(no, int) or isinstance(no, bool) or no in seen:
            raise BadInput("shot numbers must be unique integers")
        seen.add(no)
        people = shot.get("people")
        if not isinstance(people, dict) or not people:
            raise BadInput(f"shot {no}: people must be a non-empty object")
        for name, p in people.items():
            if not isinstance(name, str) or not name.strip():
                raise BadInput(f"shot {no}: person names must be non-empty")
            check_person(no, name, p)
        intentional = shot.get("intentional", [])
        if not isinstance(intentional, list):
            raise BadInput(f"shot {no}: intentional must be a list")
        for item in intentional:
            if not isinstance(item, dict) \
                    or not isinstance(item.get("rule"), str) \
                    or item["rule"] not in RULES:
                raise BadInput(f"shot {no}: intentional.rule must be one of {sorted(RULES)}")
            if not isinstance(item.get("person"), str) \
                    or item["person"] not in people:
                raise BadInput(f"shot {no}: intentional.person must be in this shot")
            if not isinstance(item.get("reason"), str) or not item["reason"].strip():
                raise BadInput(f"shot {no}: intentional.reason must be a non-empty string")
    data["shots"].sort(key=lambda s: s["shot"])
    return data


def side_dir(side):
    return -1 if side == "left" else 1


def collect(data):
    """Return list of (shot_no, rule, person, message)."""
    breaks = []
    shots = data["shots"]
    for shot in shots:
        for name, p in shot["people"].items():
            # Entry/exit side must agree with the declared direction:
            # entering from the left means moving right, and so on.
            if p.get("entry_side") and p["screen_dir"] != -side_dir(p["entry_side"]):
                breaks.append((shot["shot"], "entry_exit", name,
                               f"enters from {p['entry_side']} but screen_dir "
                               f"is {p['screen_dir']}"))
            if p.get("exit_side") and p["screen_dir"] != side_dir(p["exit_side"]):
                breaks.append((shot["shot"], "entry_exit", name,
                               f"exits {p['exit_side']} but screen_dir "
                               f"is {p['screen_dir']}"))
    last = {}
    for cur in shots:
        for name in sorted(cur["people"]):
            if name not in last:
                continue
            prev_shot, a = last[name]
            b = cur["people"][name]
            cut = f"cut {prev_shot}->{cur['shot']}"
            if a["screen_dir"] and b["screen_dir"] \
                    and a["screen_dir"] == -b["screen_dir"] \
                    and b["move"] != "turning" and not b.get("turn_note"):
                breaks.append((cur["shot"], "direction", name,
                               f"{cut}: moving {'right' if a['screen_dir'] > 0 else 'left'} "
                               f"then {'right' if b['screen_dir'] > 0 else 'left'} "
                               "with no turn shown or noted"))
            if a.get("exit_side") and b.get("entry_side") \
                    and a["exit_side"] == b["entry_side"] \
                    and b["move"] != "turning" and not b.get("turn_note"):
                breaks.append((cur["shot"], "entry_exit", name,
                               f"{cut}: exits {a['exit_side']} and re-enters "
                               f"from the same side; continuing the same "
                               "journey means entering from the opposite side"))
            act_a, act_b = a.get("action"), b.get("action")
            if act_a and act_b and act_a["id"] == act_b["id"]:
                delta = act_b["phase_start"] - act_a["phase_end"]
                if delta < PHASE_MIN:
                    breaks.append((cur["shot"], "phase", name,
                                   f"{cut}: action '{act_a['id']}' restarts "
                                   f"(phase {act_a['phase_end']} -> "
                                   f"{act_b['phase_start']})"))
                elif delta > PHASE_MAX and not b.get("time_note"):
                    breaks.append((cur["shot"], "phase", name,
                                   f"{cut}: action '{act_a['id']}' jumps ahead "
                                   f"(phase {act_a['phase_end']} -> "
                                   f"{act_b['phase_start']}) with no time_note"))
            if a.get("speed") and b.get("speed") \
                    and abs(SPEEDS[a["speed"]] - SPEEDS[b["speed"]]) >= 2 \
                    and not b.get("speed_note"):
                breaks.append((cur["shot"], "speed", name,
                               f"{cut}: speed {a['speed']} -> {b['speed']} "
                               "with no speed_note"))
        for name, p in cur["people"].items():
            last[name] = (cur["shot"], p)
    return breaks


def main(argv):
    if len(argv) != 2:
        print("usage: motion_check.py <storyboard.json>", file=sys.stderr)
        return 2
    try:
        data = load(argv[1])
    except BadInput as exc:
        print(f"BAD INPUT: {exc}")
        return 2
    breaks = collect(data)
    excuses = []
    for shot in data["shots"]:
        for item in shot.get("intentional", []):
            excuses.append([shot["shot"], item["rule"], item["person"],
                            item["reason"], False])
    notes, real = [], []
    for shot_no, rule, person, msg in breaks:
        hit = next((e for e in excuses
                    if not e[4] and e[0] == shot_no and e[1] == rule
                    and e[2] == person), None)
        if hit:
            hit[4] = True
            notes.append(f"NOTE shot {shot_no} [{rule}] {person}: {msg} "
                         f"-- declared: {hit[3]}")
        else:
            real.append(f"BREAK shot {shot_no} [{rule}] {person}: {msg}")
    for line in real + notes:
        print(line)
    print(f"{len(real)} break(s), {len(notes)} declared note(s)")
    return 1 if real else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
