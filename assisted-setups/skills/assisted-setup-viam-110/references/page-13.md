# Page 13: Get lost and recover

**Starts with:** `slam` localizing on `tracer-office`, `tracer`'s frame starting the robot at (5000, 0, 0) mm (page 12), and the simulation running. If `course-tools check-exercise localize` doesn't pass at the start, do page 12's step 3 again first.

Four steps. Values are in `config.md`. You drive the robot and, once the learner has seen from the log that it's lost, recover it. The learner runs the log and reads it: telling that the robot is lost is the exercise. Never send `slam` anything before step 4.

## Step 1: Start the log

- **User:** in the course's terminal, leave this running through step 2:

```sh
cd ~/exercises/course-files
python pose_log.py
```

  Each line has `match_score`, `pose_sigma_m`, `state`, SLAM's position, the true one, and `error_m`, how far apart they are.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and start python pose_log.py in its terminal. Leave it running and come back here." Action: "The log is running".

## Step 2: Kidnap the robot

- **Teach:** a kidnapped robot is one that's picked up and set down somewhere else. It's the hardest way to get lost, because the robot stays sure of its old pose. The world's reset does it: the robot jumps back to page 12's start, and SLAM isn't told; as far as it knows, the robot is still 5 m farther east.
- **Do:** say each move before it, one call per response, each after the last has finished: drive `tracer` MoveStraight 5000 mm at 300 mm/s; send `sim-world` `{"command": "reset"}`; drive `tracer` MoveStraight 1000 mm at 300 mm/s (`config.md`, "DoCommands and moves"). The learner can watch in the `overview-cam` card and the log.
- **Fix:** the robot drove into the end of the aisle: the 5 m drive fits only if the robot starts where page 12 put it, 5 m east of the dock. Reset the world. If the localize check doesn't pass then, the learner does page 12's step 3 again. Then start again from step 1.

## Step 3: Read the log

- **User:** in the course's terminal, Ctrl+C to stop the log, then plot it, and open `pose_log.png` in the course's editor:

```sh
cd ~/exercises/course-files
python pose_log.py --plot
```

  The plot shows the match score, `pose_sigma_m`, and SLAM's real error against time. The quiz is on the course page: how can they tell when the robot was lost?
- **Ask** with `ask_user_question`, question: "Switch to the course page, stop the log with Ctrl+C, run python pose_log.py --plot, open pose_log.png, and answer the quiz. Then come back here." One field: "How can you tell from the log when the robot was lost?"
- **Check:** don't correct them (rule 9); the quiz does. If they ask: in the course's run, the score fell from about 0.87 to 0.33 to 0.40 and stayed down while SLAM's error jumped to about 5 m. `pose_sigma_m` may rise late, or hardly. The state can still say tracking.

## Step 4: Recover, and check

- **User:** start the log again, `python pose_log.py`, and leave it running. This replaces the first log, so they keep `pose_log.png`: it's their record of the kidnap.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and start python pose_log.py again. Then come back here." Action: "The log is running".
- **Do:** say that you're asking SLAM to find the robot, then send `slam` `{"command": "global_localize"}`, alone in its response, and tell the learner what it answered. It searches around SLAM's current pose for a place where the scan fits, and should answer `localized`. If it answers `matched_rejected`, send `{"command": "global_localize", "full_map": true, "max_apply_ray_mae_m": 1.0}`: the whole map, with a looser match. Then drive `tracer` MoveStraight 1000 mm at 300 mm/s, so SLAM matches a few scans.
- **User:** watch the log: `match_score` should climb back to about 0.8, and `error_m` should fall to a few centimeters. Then Ctrl+C and:

```sh
course-tools check-exercise localize
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, watch the match score climb, stop the log with Ctrl+C, and run course-tools check-exercise localize in its terminal. Then come back here." One field: "Paste the last log line and what the check printed".
- **Check:** `match_score` is back at about 0.8, and the check PASSes: SLAM within 0.10 m and 5°. The course's run: 0.025 m and 0.36° after 1 m.
- **Fix:** just over the limit: drive another 1000 mm, and the learner checks again. Still `matched_rejected` after the full-map search: the learner gives the pose themselves with `set_initial_pose`, as on page 12.
- The reset moved more than the robot: it restores the whole office. That's expected.

Then follow "End the page" in the skill.
