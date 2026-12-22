# Page 9: Map part of the office

**Starts with:** `tracer`, `odometry` and `lidar` ready (pages 3 and 7), and the simulation running. No `slam` yet, or this page partly done.

Five steps. Values are in `config.md`. You add SLAM and set up each run: the reset, the new map, the loop closure change. The learner writes `errors()` and runs the route and the check: the route is a script, so you can't drive it for them. Don't move the robot yourself on this page. Each run takes about 2 minutes.

## Step 1: Add SLAM in mapping mode, loop closure off

- **Do:** add `slam` in mapping mode, map `section-off`, `builtin_loop_closure` `false`, with the `viam-labs:nav-stack` module pinned to the course's version, not latest (`config.md`, "SLAM"). Call `read_draft_config_errors_and_warnings`.
- **Teach:** `slam` connects by name to the three things it needs: the base it follows, the LIDAR it scans with, and the odometry it takes its first guess from. With loop closure off, SLAM matches each scan only to the map just behind it, so its error builds up. On, it also matches against places it mapped a few meters back. nav-stack is pinned to one version so a new release can't change it partway through the course.
- **Do:** name what you saved.
- **Check:** `read_machine_status` for `slam` is `ready`. nav-stack's first install can take several minutes: wait as in page 2's step 2.

## Step 2: Reset and start the first map

- **Do:** say that you're putting the robot back at the dock and opening a new map, then send `sim-world` `{"command": "reset"}`, alone in its response. When it answers, send `slam` `{"command": "start_mapping", "map": "section-off"}`, alone in its response. It opens the map; the drive builds it.
- **Teach:** keep nav-stack-ui closed while the robot drives: it stops the robot's moves when its tab loses focus.

## Step 3: Drive the loop, loop closure off

- **User:** in the course's editor, open `section_route.py` and write `errors()`, which the script calls at the end of the route. It prints how far SLAM's position and odometry's position are from the ground truth, in meters. It needs three readings:

```python
x, y, _ = await true_pose(robot)                                    # meters
slam_pose = await SLAMClient.from_robot(robot, "slam").get_position()  # millimeters
point, _ = await MovementSensor.from_robot(robot, "odometry").get_position(
    extra={"return_relative_pos_m": True})                          # meters
```

  SLAM's `x` and `y` are in millimeters, so they divide them by 1000. Odometry's x is `point.latitude`, and its y is `-point.longitude`. The distance between two positions is `math.hypot(x1 - x2, y1 - y2)`, with `import math` at the top. The code is theirs to write (rule 9). If they're stuck, `solutions/section_route.py` has one way.

  Write it before the drive: the script drives the whole route first, and only then calls `errors()`. Then, in the course's terminal:

```sh
cd ~/exercises/course-files
python section_route.py
```

  It drives east along the south aisle, north past the end of the desks, west along the north aisle, and south to (1.5, 0), then prints both errors. Watch in the `overview-cam` card. Then, with the robot stopped and SLAM's error in place of `<meters>`:

```sh
course-tools check-exercise map-loop --off <meters>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, write errors() in section_route.py, run python section_route.py, then course-tools check-exercise map-loop --off with SLAM's error, in its terminal. Then come back here." One field: "Paste the errors it printed and what the check printed".
- **Check:** both `map-loop` lines PASS: loop closure is off, and their number is within 0.05 m of SLAM's error. SLAM is about 0.2 to 0.3 m off, and odometry about 0.3 m.
- **Fix:** `NotImplementedError: write errors()` → the learner writes it, you do step 2 again, and they drive the route again. Anything else: `troubleshooting.md`, "Mapping".

## Step 4: Loop closure on, and the second run

- **Do:** on `slam`, remove `builtin_loop_closure` (loop closure is then on, its default) and set `active_map` to `section-on`, with `update_machine_config_item`. Name the change. Wait until `read_machine_status` shows `slam` is `ready`.
- **Do:** then, as in step 2, send `sim-world` `{"command": "reset"}`, and when it answers, `slam` `{"command": "start_mapping", "map": "section-on"}`, each alone in its response.
- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python section_route.py
```

  And, with SLAM's new error:

```sh
course-tools check-exercise map-loop --on <meters>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python section_route.py, then course-tools check-exercise map-loop --on with SLAM's error, in its terminal. Then come back here." One field: "Paste the errors it printed and what the check printed".
- **Check:** both lines PASS. SLAM is only a few centimeters off (the course's runs: 0.03 to 0.04 m). Compare the two runs in two sentences: odometry ended the same distance off both times. With loop closure off, SLAM's small errors added up and it ended about as far off as odometry; with it on, SLAM kept correcting them along the way. If they ask why odometry does so well: the simulated wheels never slip.
- **Fix:** a run that went wrong (`context canceled`, a blocked move, meters off): do this step's reset and `start_mapping` again, and the learner runs the route again. `troubleshooting.md`, "Mapping".

## Step 5: Drive home and check

- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python section_route.py home
course-tools check-exercise localize
```

  The first puts the robot back on the dock, facing east.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python section_route.py home, then course-tools check-exercise localize, in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the true pose (the course's runs: 0.06 m).
- Don't stop the simulation if they're going on to page 10: the map is in `/tmp` and goes with it.

Then follow "End the page" in the skill.
