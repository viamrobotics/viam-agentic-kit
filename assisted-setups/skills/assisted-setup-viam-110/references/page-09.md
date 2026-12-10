# Page 9: Map part of the office

**Starts with:** `tracer`, `odometry` and `lidar` ready (pages 3 and 7), and the simulation running. No `slam` yet, or this page partly done.

Five steps. Values are in `config.md`. You add SLAM and set up each run: the reset, the new map, the loop closure change. The learner writes `errors()` and runs the route and the check: the route is a script, so you can't drive it for them. Don't move the robot yourself on this page. Each loop takes about 4 minutes.

## Step 1: Add SLAM in mapping mode, loop closure off

- **Do:** add `slam` in mapping mode, map `section-off`, `builtin_loop_closure` `false`, with the `viam-labs:nav-stack` module pinned to 1.5.2, not latest (`config.md`, "SLAM"). Call `read_current_config_errors_and_warnings`.
- **Teach:** `slam` connects by name to the three things it needs: the base it follows, the LIDAR it scans with, and the odometry it takes its first guess from. With loop closure off, SLAM matches each scan only to the map just behind it, so its error builds up. On, it also matches against places it mapped a few metres back.
- **Do:** name what is staged, then `suggest_save`, alone in its response.
- **Check:** `read_machine_status` for `slam` is `ready`. nav-stack's first install can take several minutes: wait as in page 2's step 3.

## Step 2: Reset and start the first map

- **Do:** say that you're putting the robot back at the dock and opening a new map, then send `sim-world` `{"command": "reset"}`, alone in its response. When it answers, send `slam` `{"command": "start_mapping", "map": "section-off"}`, alone in its response. It opens the map; the drive builds it.
- **Teach:** keep nav-stack-ui closed while the robot drives: it stops the robot's moves when its tab loses focus.

## Step 3: Drive the loop, loop closure off

- **User:** in the course's editor, open `section_route.py` and write `errors()`: print how far SLAM's pose and odometry's are from the true pose at the end, in metres. The course page shows the calls. Then, in the course's terminal:

```sh
python section_route.py
```

  If they're stuck, `solutions/section_route.py` has one way. It drives east along the south aisle, north past the end of the desks, west along the north aisle, and south to (1.5, 0), then prints both errors. Watch in the `overview-cam` card. Then, with the robot stopped and SLAM's error in place of `<metres>`:

```sh
course-tools check-exercise map-loop --off <metres>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, write errors() in section_route.py, run python section_route.py, then course-tools check-exercise map-loop --off with SLAM's error, in its terminal. Then come back here." One field: "Paste the errors it printed and what the check printed".
- **Check:** both `map-loop` lines PASS: loop closure is off, and their number is within 0.05 m of SLAM's error. The course's runs ended 0.22 to 0.30 m off, odometry about 0.27 m.
- **Fix:** `troubleshooting.md`, "Mapping".

## Step 4: Loop closure on, and the second run

- **Do:** on `slam`, remove `builtin_loop_closure` (loop closure is then on, its default) and set `active_map` to `section-on`, with `update_config_item`. Name the change, then `suggest_save`, alone in its response. Wait until `slam` is `ready`.
- **Do:** then, as in step 2, send `sim-world` `{"command": "reset"}`, and when it answers, `slam` `{"command": "start_mapping", "map": "section-on"}`, each alone in its response.
- **User:** in the course's terminal:

```sh
python section_route.py
```

  And, with SLAM's new error:

```sh
course-tools check-exercise map-loop --on <metres>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python section_route.py, then course-tools check-exercise map-loop --on with SLAM's error, in its terminal. Then come back here." One field: "Paste the errors it printed and what the check printed".
- **Check:** both lines PASS. The course's runs ended 0.03 to 0.04 m off. Compare the two runs in one sentence: the same drive, odometry the same distance off, and loop closure cut SLAM's error, closing loops all the way round, not only at the end.
- **Fix:** a run that went wrong (`context canceled`, a blocked move, meters off): do this step's reset and `start_mapping` again, and the learner runs the route again. `troubleshooting.md`, "Mapping".

## Step 5: Drive home and check

- **User:** in the course's terminal:

```sh
python section_route.py home
course-tools check-exercise 4
```

  The first puts the robot back on the dock, facing east.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python section_route.py home, then course-tools check-exercise 4, in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the true pose (the course's runs: 0.06 m).
- Don't stop the simulation if they're going on to page 10: the map is in `/tmp` and goes with it.

Then follow "End the page" in the skill.
