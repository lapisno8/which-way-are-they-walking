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

- direction: no unexplained screen-direction flip between adjacent
  shots (a turn shown or noted, or a head-on shot between, is fine)
- entry_exit: entry/exit sides agree with the direction, and a
  continuing journey re-enters from the opposite side it exited
- phase: the same action across a cut may overlap a little
  (match-on-action) or skip a little, but not restart or jump
  without a `time_note` (which never excuses a restart)
- speed: no slow<->fast jump without a `speed_note`

Declared breaks (`intentional: [{rule, person, reason}]`) are bound
to one person, excuse at most one break each, and are reported as
notes. Exit codes: 0 clean, 1 breaks, 2 bad input.

Examples: `storyboard-motion.json` (courier run, 5 shots, exit 0)
and `storyboard-motion-counterexample.json` (5 seeded breaks plus
1 declared note, exit 1). `test_motion_check.py` holds 11
regressions, including 12 bad-input constructions.

The -0.20/+0.30 phase window is a starting hypothesis for human
calibration, not a textbook figure. Paper consistency is not proof
the finished cut reads; that stays with a human viewer.


v2 (Boone msg 4006): absence is not a bridge — each person is compared with their last appearance, however many shots they were absent. Moving people must declare speed; non-string move/speed/side values are bad input (exit 2).
