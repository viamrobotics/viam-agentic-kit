# Page 12: Localize from your own estimate

**Starts with:** `tracer`, `odometry`, `lidar` and `slam` ready (pages 3, 7 and 9), and the simulation running. `slam` in mapping mode, or already localizing on `tracer-office`.

Five steps. Values are in `config.md`. From here on the course runs on its reference map, `tracer-office`, so it behaves the same for everyone. The robot starts away from the dock, and SLAM finds it from the learner's estimate. You switch SLAM to the reference map and move the robot's start. The learner estimates the pose, sends it and spins, and runs the log and the check: the estimate is the exercise. Never send `slam` a pose yourself.

## Step 1: Point SLAM at the reference map

- **Do:** on `slam`, set `mode`, `maps_dir` and `active_map` for localizing (`config.md`, "SLAM"), with `update_machine_config_item`. Keep its other attributes. Name the change.
- **Teach:** the reference map ships with the office. In localizing mode SLAM doesn't change the map; it finds the robot on it.
- **Check:** `read_machine_status` for `slam` is `ready` again. A command sent while it reconfigures fails with "global_localize requires SLAM mode localizing": wait.

## Step 2: Start the robot away from the dock

- **Do:** on `tracer`, set the frame's translation to `{"x": 5000, "y": 0, "z": 0}`, keeping its orientation (`config.md`, "Base"), with `update_machine_config_item`. Name the change (5 m east, down the south aisle). When `read_machine_status` shows `tracer` and `slam` are `ready`, say that you're resetting the world, then send `sim-world` `{"command": "reset"}`, alone in its response: changing the frame alone doesn't move the robot.
- **Check:** `read_machine_config` shows `tracer`'s frame with translation (5000, 0, 0) and its orientation unchanged.
- **Check SLAM's LIDAR mount:** changing `tracer`'s frame often makes `slam` lose how the LIDAR is mounted. Send `slam` `{"command": "get_status"}` and read `lidars[].mount`. Right: `theta` about -1.571 and `z` 0.3. Lost: `theta` 0 and `z` 0. If it's lost, follow `troubleshooting.md`, "SLAM's heading is 90° off", until the mount is right. Don't start step 3 before that. The learner has nothing to do here: tell them in one sentence that you're checking SLAM's LIDAR setup.
- **Teach:** the world's reset puts the robot where its frame says it starts. From now on every reset returns the robot here, not to the dock.

## Step 3: Send your estimate

- **Teach:** `set_initial_pose` gives SLAM a guess; `refine` lets it match a scan from there. `x` and `y` are meters on the map, with the dock at (0, 0) and +x east. `theta` is the heading in radians, counter-clockwise from east: 0 faces east, and 3° is about 0.05.
- **User:** estimate the robot's pose from the floor plan on the course page and the `overview-cam` card, as they'd estimate a real robot's pose by looking at it; not from `course-tools status`. On the **CONTROL** tab, on the `slam` card, send, with their estimate:

```json
{"command": "set_initial_pose", "pose": {"x": <x>, "y": <y>, "theta": <radians>}, "refine": true}
```

  Then, on the `tracer` card, **Spin** 10° and then -10°: the pose SLAM reports may not change until the robot moves.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send set_initial_pose with your estimate from the slam card, then spin the tracer 10 degrees and back." One field: "Paste the estimate you sent and what slam answered".
- **Check:** in the answer, the `status` inside `refine` is `localized`. Don't judge their estimate (rule 9); step 4's check does.

## Step 4: Read SLAM's pose and check it

- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python pose_log.py
```

  It prints two lines a second. In each: `match_score`, how well the last scan fits the map (closer to 1 is better); `pose_sigma_m`, the pose's uncertainty in meters; `error_m`, how far SLAM's position is from the ground truth in meters; and `state`, whether SLAM says it's tracking the robot or has lost it. After a few seconds, Ctrl+C. Then:

```sh
course-tools check-exercise localize
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, run python pose_log.py for a few seconds, stop it with Ctrl+C, then run course-tools check-exercise localize in its terminal. Then come back here." One field: "Paste the last log line and what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the true pose. The course's run: 0.02 m, match score about 0.8, `pose_sigma_m` about 0.01.
- **Fix:** fails by about 90° of heading → `troubleshooting.md`, "SLAM's heading is 90° off"; then they send the estimate again. `set_initial_pose` fails with `requires SLAM mode localizing`: `slam` was still switching; wait until it's ready and send it again. The heading is far off some other way: `theta` is in radians, and 3 is 172°, not 3°. The robot hasn't moved; they send the estimate again, in radians. The pose hasn't changed since the estimate: spin 10° and back again.

## Step 5: Find where an estimate fails

- **User:** send a guess that's wrong on purpose, 1 m east and 45° off: `x` 6.0, `y` 0, `theta` 0.79. Spin 10° and back, then run `python pose_log.py` for a few seconds and `course-tools check-exercise localize`. SLAM should still find the right pose, because `refine` searches around the guess. Then try bigger errors, a meter and a few degrees at a time, until it doesn't, and read the log when it fails.
- **Ask** with `ask_user_question`, question: "On the slam card, send a guess 1 m and 45 degrees off, spin 10 degrees and back, and run course-tools check-exercise localize in the course page's terminal. Then try bigger errors until it fails, and come back here." One field: "The biggest error that worked, the first that failed, and its match score".
- **Check:** in the course's runs, 1 m and 45° recovered; 2.2 m and 90° answered `localized` 1.6 m wrong, with `pose_sigma_m` still 0.01 and the match score down to 0.50.
- **Teach:** `pose_sigma_m` alone doesn't show a wrong match; a low match score does. Don't trust a pose with a poor match score, however small `pose_sigma_m` is.
- **Then, User:** send the good estimate again, spin 10° and back, and run `course-tools check-exercise localize`, so page 13 starts localized. **Ask** with `ask_user_question`, question: "On the slam card, send your good estimate again and spin 10 degrees and back. Then run course-tools check-exercise localize in the course page's terminal, and come back here." One field: "Paste what the check printed". **Check:** PASS. If not, they send the estimate and spin again.

Then follow "End the page" in the skill.
