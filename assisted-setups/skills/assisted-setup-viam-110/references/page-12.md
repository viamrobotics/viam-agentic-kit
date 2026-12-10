# Page 12: Localize from your own estimate

**Starts with:** `tracer`, `odometry`, `lidar` and `slam` ready (pages 3, 7 and 9), and the simulation running. `slam` in mapping mode, or already localizing on `tracer-office`.

Five steps. Values are in `config.md`. From here on the course runs on its reference map, `tracer-office`, so it behaves the same for everyone. The robot starts away from the dock, and SLAM finds it from the learner's estimate. You switch SLAM to the reference map and move the robot's start. The learner estimates the pose, sends it and spins, and runs the log and the check: the estimate is the exercise. Never send `slam` a pose yourself.

## Step 1: Point SLAM at the reference map

- **Do:** on `slam`, set `mode`, `maps_dir` and `active_map` for localizing (`config.md`, "SLAM"), with `update_config_item`. Keep its other attributes. Name the change, then `suggest_save`, alone in its response.
- **Teach:** the reference map ships with the office. In localizing mode SLAM doesn't change the map; it finds the robot on it.
- **Check:** `read_machine_status` for `slam` is `ready` again. A command sent while it reconfigures fails with "global_localize requires SLAM mode localizing": wait.

## Step 2: Start the robot away from the dock

- **Do:** on `tracer`, set the frame's translation to `{"x": 5000, "y": 0, "z": 0}`, keeping its orientation (`config.md`, "Base"), with `update_config_item`. Name the change (5 m east, down the south aisle), then `suggest_save`, alone in its response. When `tracer` and `slam` are `ready`, say that you're resetting the world, then send `sim-world` `{"command": "reset"}`, alone in its response: changing the frame alone doesn't move the robot.
- **Check:** `read_current_config` shows `tracer`'s frame with translation (5000, 0, 0) and its orientation unchanged. Then `read_machine_logs` for `slam` over the last minute: if one says `framesystem mount resolve failed`, save `slam`'s configuration again unchanged (`suggest_save`) so it rebuilds alone, and wait until it's `ready` (`troubleshooting.md`, "SLAM's heading is 90° off").
- **Teach:** the world's reset puts the robot where its frame says it starts. From now on every reset returns the robot here, not to the dock.

## Step 3: Send your estimate

- **Teach:** `set_initial_pose` gives SLAM a guess; `refine` lets it match a scan from there. `x` and `y` are metres on the map, with the dock at (0, 0) and +x east. `theta` is in radians, counter-clockwise from east: 3° is 0.052.
- **User:** estimate the robot's pose from the floor plan on the course page and the `overview-cam` card, as they'd estimate a real robot's pose by looking at it; not from `course-tools status`. On the **CONTROL** tab, on the `slam` card, send, with their estimate:

```json
{"command": "set_initial_pose", "pose": {"x": <x>, "y": <y>, "theta": <radians>}, "refine": true}
```

  Then, on the `tracer` card, **Spin** 10° and then -10°: SLAM matches no scans while the robot is still.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send set_initial_pose with your estimate from the slam card, then spin the tracer 10 degrees and back." One field: "Paste the estimate you sent and what slam answered".
- **Check:** the answer says `localized`. Don't judge their estimate (rule 9); step 4's check does.

## Step 4: Read SLAM's pose and check it

- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python pose_log.py
```

  It prints, twice a second, the match score, `pose_sigma_m` (the pose's uncertainty, in metres), SLAM's pose and the true one. After a few lines, Ctrl+C. Then:

```sh
course-tools check-exercise 4
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, run python pose_log.py for a few seconds, stop it with Ctrl+C, then run course-tools check-exercise 4 in its terminal. Then come back here." One field: "Paste the last log line and what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the true pose. The course's run: 0.02 m, match score about 0.8, `pose_sigma_m` about 0.01.
- **Fix:** fails by about 90° of heading → `troubleshooting.md`, "SLAM's heading is 90° off"; then they send the estimate again. `set_initial_pose` fails with `requires SLAM mode localizing`: `slam` was still switching; wait until it's ready and send it again. The robot turned round: `theta` is in radians; 3 is 172°. The pose hasn't changed since the estimate: spin 10° and back again.

## Step 5: Find where an estimate fails

- **User:** send a deliberately bad guess, 1 m and 45° off (45° is 0.785), spin 10° and back, and run `course-tools check-exercise 4`. Then bigger errors, until the check fails. Each time, a few lines of `pose_log.py` show the match score.
- **Ask** with `ask_user_question`, question: "On the slam card, send a guess 1 m and 45 degrees off, spin 10 degrees and back, and run course-tools check-exercise 4 in the course page's terminal. Then try bigger errors until it fails, and come back here." One field: "The biggest error that worked, the first that failed, and its match score".
- **Check:** in the course's runs, 1 m and 45° recovered; 2.2 m and 90° answered `localized` 1.6 m wrong, with `pose_sigma_m` still 0.01 and the match score down to 0.50.
- **Teach:** `pose_sigma_m` alone doesn't show a wrong match; a low match score does. Below about 0.8, the pose may be wrong.
- **Then:** send a good estimate again, spin 10° and back, and run check 4 until it passes, so page 13 starts localized.

Then follow "End the page" in the skill.
