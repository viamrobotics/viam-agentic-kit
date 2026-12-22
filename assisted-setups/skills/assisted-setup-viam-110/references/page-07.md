# Page 7: Read a LIDAR scan

**Starts with:** `tracer` and `odometry` ready (page 3), and the simulation running. No `lidar` yet, or this page partly done.

Three steps. Values are in `config.md`. You add the LIDAR and move the robot to the spot. The learner plots the scan and finds the leg: reading the scan is the exercise.

## Step 1: Add the LIDAR

- **Do:** add `lidar`, then set its frame (`config.md`, "LIDAR"). Call `read_draft_config_errors_and_warnings`.
- **Teach:** a 2D LIDAR measures distances all around, in one flat plane. Here the plane is 300 mm up, so a desk shows as four legs; the desktop is above it. `range_noise_m` makes each distance a little too long or too short, by a different random amount each time, as with a real LIDAR: most are within a centimeter. A LIDAR in Viam is a camera that answers with a point cloud.
- **Do:** name what you saved (the LIDAR and its frame).
- **Check:** `read_machine_status` for `lidar` is `ready`.

## Step 2: Move the robot near the desks

- **Do:** say what you're doing, then send `sim-world` `{"command": "reset"}`, alone in its response. When it answers, drive `tracer` MoveStraight 2000 mm at 300 mm/s (`config.md`, "DoCommands and moves"), alone in its response. The robot stops 2 m east of the dock, about 1 m short of the first desks, which are ahead of it on both sides. The learner can watch in the `overview-cam` card.

## Step 3: Plot the scan and find a leg

- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python scan_plot.py
```

  It prints the number of points (about 350) and saves `scan.png`; they open it in the course's editor. The robot is at the origin, facing right along +x; the axes are meters forward and left. The walls and meeting rooms are lines. Each desk is four small clusters, its legs, at the corners of a rectangle 1.5 m by 0.7 m. The desks on the robot's right also have a chair tucked under them, which shows as a fifth dot inside the rectangle: the chair's post, not a leg. They find a desk ahead of the robot, pick one of its legs, read its position off the plot, forward first and then left, and with the robot still where it scanned:

```sh
course-tools check-exercise scan --leg <forward> <left>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page, run python scan_plot.py, open scan.png in the editor, and run course-tools check-exercise scan with --leg and one leg's forward and left position. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS: the nearest real desk leg is within 0.15 m.
- **Fix:** FAIL with the nearest leg far away: the position is in the floor plan's axes, not the plot's (left is positive, right negative), or it's a chair's post, not a leg. "The robot is still moving": wait, and run it again. Nothing close to the robot: a LIDAR can't measure inside its minimum range.
- **Ask** with `ask_user_question`: "Compare the plot with the overview-cam card on this machine's CONTROL tab. What in the office doesn't the scan show?" One field: "Your answer". Any reasoned answer passes: the desktops, which are above the LIDAR's plane, or anything hidden behind a wall or a desk leg, which no beam reached.

Then follow "End the page" in the skill.
