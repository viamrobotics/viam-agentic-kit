# Page 3: Localize on the reference map

**Starts with:** the office, `tracer`, `odometry`, `lidar`, `slam` localizing on `tracer-office`, and `nav`, all ready, with the simulation running (page 2, or Viam 110).

Three steps. Values are in `config.md`. The robot is found on the reference map at the charging dock, ready to navigate.

## Step 1: The robot at the charging dock

- **Do:** `read_current_config`. Check `slam`'s `mode`, `maps_dir` and `active_map` against `config.md`. If they differ, say so, set them with `update_config_item`, name the change and `suggest_save`, alone in its response.
- **Do:** if `tracer`'s frame has a `translation` (Viam 110's page 12 left one), say so: this course starts at the dock. Set the frame back to `config.md`'s, without the translation, with `update_config_item`. Name the change and `suggest_save`, alone in its response. Wait until `tracer` and `slam` are `ready`.
- **User:** on this machine's **CONTROL** tab, reset the world from the `sim-world` card, `{"command": "reset"}`, so the robot is at the dock. Then `course-tools status` in the course's terminal.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, reset the world from the sim-world card. Then switch to the course page, run course-tools status in its terminal, and come back here." One field: "Paste the line that starts with robot:".
- **Check:** (0, 0) m and heading 0°, to within a few millimetres and tenths of a degree.

## Step 2: Tell SLAM where the robot is

- **Teach:** SLAM needs a rough idea of where the robot is, then matches a scan to the map from there. At the dock, that's (0, 0), facing east.
- **User:** on the `slam` card, send:

```json
{"command": "set_initial_pose", "pose": {"x": 0, "y": 0, "theta": 0}, "refine": true}
```

  Then, on the `tracer` card, **MoveStraight** 500 mm and then -500 mm: SLAM matches no scans while the robot is still.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send set_initial_pose from the slam card, then drive the tracer 500 mm and back." One field: "Paste what slam answered".
- **Check:** it says `localized`.

## Step 3: Check it

- **User**, in the course's terminal:

```sh
course-tools check-exercise 4
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools check-exercise 4 in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS: SLAM within 0.10 m and 5° of the true pose. The course's runs: 0.06 m and 0.6°.
- **Fix:** about 90° of heading off, after the frame change in step 1 → `troubleshooting.md`, "SLAM's heading is 90° off". Just over the limit: drive 500 mm and back again, and check again. The heading drifts while the robot is parked: send `set_initial_pose` again.

Then follow "End the page" in the skill.
