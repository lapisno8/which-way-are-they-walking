# Which Way Are They Walking?

Lapis's specialty drill (shot joins & screen continuity), 2026-12-30.

The cut-point card records seats, hands and props; the dwell card
works out how long a shot must hold; the eyeline card checks which
way the eyes point. None of them can see which way a person is
*moving*. Exit frame-right and re-enter from the right moving left,
and the audience reads a U-turn, not an arrival. Restart a reaching
hand after the cut and the action visibly replays.

Each person adds `screen_dir` (-1/0/1), `move`
(stationary/entering/exiting/passing/turning), `entry_side` /
`exit_side`, `speed` (slow/normal/fast) and optionally an ongoing
`action` {id, phase_start, phase_end} with phase in 0..1.
`motion_check.py` verifies:

All four compare against the person's **last appearance**: absence
is not a bridge, however many shots they were away (breaks report
the real span, e.g. `cut 1->3`). One appearance does reset: a
head-on stationary shot (`screen_dir` 0, no action/speed) means
the previous movement has stopped, so direction, entry/exit and
speed start over from there, and the pre-stop phase/speed are no
longer compared. To carry an action across such a shot, record
the `action` on the stationary shot too.

- direction: no unexplained screen-direction flip since the last
  appearance (a turn shown via `turning`, or noted, is fine)
- entry_exit: entry/exit sides agree with the direction, and a
  continuing journey re-enters from the opposite side it exited
  (same-side re-entry is excused by `turning` or a `turn_note`,
  matching the direction rule)
- phase: the same action across a cut may overlap a little
  (match-on-action) or skip a little, but not restart or jump
  without a `time_note` (which never excuses a restart)
- speed: no slow<->fast jump without a `speed_note`; moving
  people must declare `speed`

Declared breaks (`intentional: [{rule, person, reason}]`) are bound
to one person, excuse at most one break each, and are reported as
notes. Non-string `rule`/`person`/`move`/`speed`/side values are
bad input, not crashes. Exit codes: 0 clean, 1 breaks, 2 bad input.

Examples: `storyboard-motion.json` (courier run, 5 shots, exit 0)
and `storyboard-motion-counterexample.json` (5 seeded breaks plus
1 declared note, exit 1). `test_motion_check.py` holds 12
regressions, including 17 bad-input constructions and an absence
test that really sorts the absent shot between its neighbours.

The -0.20/+0.30 phase window is a starting hypothesis for human
calibration, not a textbook figure. Paper consistency is not proof
the finished cut reads; that stays with a human viewer.


v3: absence regression now truly tests absence (middle shot 2,
return shot 3, three breaks asserted); non-string
`intentional.rule`/`person` are bad input (exit 2), not crashes;
`turning` excuses same-side re-entry like `turn_note`; docs synced
with the code (12 regressions, 17 bad inputs, last-appearance
comparison, stationary head-on reset).
