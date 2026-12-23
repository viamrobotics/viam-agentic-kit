# Page 3: Localize on the reference map

**Starts with:** the office, `tracer`, `odometry`, `lidar`, `slam` localizing on `tracer-office`, and `nav`, all ready, with the simulation running (page 2). On a machine from Viam 110 these are the machine's own; on a new machine, most come from the fragment `slam-nav-robot`.

Three steps. Values are in `config.md`. You check SLAM's configuration and give the learner the commands. The learner sends them, and runs the check.

## Step 1: The robot at the charging dock

- **Do:** `read_machine_config`. Check `slam`'s `mode`, `maps_dir` and `active_map` against `config.md`. If they differ, say so, set them (`config.md`, "Changing a resource"), name the change, and wait until `slam` is `ready`.
- **Do:** check `tracer`'s frame. If its translation isn't 0 (Viam 110's page 12 moved the start 5 m along the aisle), say so: this course starts at the charging dock. Set the translation to `{"x": 0, "y": 0, "z": 0}`, keeping the orientation, and name the change. Wait until `tracer` and `slam` are `ready`.
- **User:** in the course's terminal, `course-tools status`.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste the line that starts with robot:".
- **Check:** (0, 0) m and heading 0°, to within a few millimeters and tenths of a degree.
- **Fix:** the robot is somewhere else: it was driven, or its start has just moved. On this machine's **CONTROL** tab, on the `sim-world` card, they send `{"command": "reset"}`, then run `course-tools status` again. Ask with `ask_user_question`, question: "On this machine's CONTROL tab, send reset from the sim-world card. Then run course-tools status in the course page's terminal, and come back here." One field: "Paste the line that starts with robot:".

## Step 2: Tell SLAM where the robot is

- **Teach:** SLAM compares each LIDAR scan with the map, and needs a rough starting pose so it knows where on the map to look. The learner knows it: the robot is at the dock, facing east.
- **User:** on this machine's **CONTROL** tab, on the `slam` card, send:

```json
{"command": "set_initial_pose", "pose": {"x": 0, "y": 0, "theta": 0}, "refine": true}
```

  `x` and `y` are in meters, and `theta` is the heading in radians. `refine` tells SLAM to match a scan near that pose and correct it. Then, on the `tracer` card, **MoveStraight** 500 mm and then -500 mm: the pose SLAM reports may not change until the robot moves.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send set_initial_pose from the slam card, then drive the tracer 500 mm and back." One field: "Paste what slam answered".
- **Check:** in the answer, the `status` inside `refine` is `localized`.

## Step 3: Check it

- **User**, once the robot has stopped, in the course's terminal:

```sh
course-tools check-exercise localize
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools check-exercise localize in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the ground truth. The course's runs: 0.06 m and 0.6°.
- **Fix:** the robot is still moving: wait, and run it again. Just over the limit: drive 500 mm and back again, and check again. If the robot has been parked for a while, send `set_initial_pose` again first.

Then follow "End the page" in the skill.
