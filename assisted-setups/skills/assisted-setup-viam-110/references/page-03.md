# Page 3: Add the robot and measure its drift

**Starts with:** both course fragments, every resource ready, and the simulation running (page 2). The robot's files built and uploaded, from the course page's **Build and upload the robot's files** section. No `tracer` yet, or this page partly done.

Five steps. Values are in `config.md`. The robot is the Tracer, a differential-drive base with a mast and a tray: two driven wheels, the same speed drives straight, different speeds turn. You add the robot and its odometry sensor. The learner uploads the files, writes `show()`, drives and measures the gap.

With the learner, call the uploaded files a **file item**, as the course and the app do. The config and the tools call it a package.

## Step 1: Make sure the robot's files are uploaded

- **Do:** call `read_machine_metadata` and take `organization.id` and its name.
- **Teach:** the course doesn't ship AgileX's 3D models, so the learner builds the robot's files and uploads them to their organization as a private file item. Only machines in that organization can load it.
- **Ask** with `ask_user_question`: "Have you built and uploaded the robot's files, in the course page's terminal?" Options exactly: **Yes, they're uploaded**, **Not yet**.
- **Yes:** tell them the machine's organization by name, and that the upload has to be in that one. The script's last line named the organization it went to. Go on; step 2 shows whether the machine can load the files.
- **Not yet, User**, in the course's terminal. First sign in to the Viam CLI: open the link it prints.

```sh
viam login
```

  Then build the files and upload them:

```sh
cd ~/exercises
get_tracer.sh --upload ~/tracer
```

  If they belong to more than one organization, the script asks which one the machine is in: give them its name. It shows the license of both sources, if any, and asks before it clones them. One of them, `agilexrobotics/tracer_ros`, states no license. The answer is the learner's to give; don't recommend one. If they answer no, nothing is cloned and this page can't be finished: say so and stop.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run viam login, then get_tracer.sh --upload ~/tracer, in its terminal. Then come back here." One field: "Paste the last line it printed".
- **Check:** `Uploaded agilex-tracer 0.1.0 to` this machine's organization.
- **Fix:** `troubleshooting.md`, "get_tracer.sh" and "The upload".

## Step 2: Add the robot and its odometry sensor

- **Do:** add the file item `agilex-tracer`, then the base `tracer`, then set its frame, then add `odometry` (`config.md`). Call `read_draft_config_errors_and_warnings`.
- **If the file item can't be added with your tool:** the learner adds it, in the course's terminal, with `course-tools add-file`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools add-file in its terminal. Then come back here." One field: "Paste what it printed". It prints `Added the file item agilex-tracer 0.1.0`, or that the machine already has it. Then add the rest.
- **Check:** `read_machine_config` shows `agilex-tracer` in `packages`, with this machine's organization id, `type` `archive` and version `0.1.0`.
- **Teach:** the base's +Y is its forward. The frame turns it -90° about z, so it starts at the charging dock facing east. `odometry` counts wheel turns, with three small errors a rover like the Tracer has: each wheel reads 1% long, the right wheel 0.1% more than the left, and the distance between the wheels is 1% off.
- **Do:** name what you saved (the file item, the base and its frame, odometry).
- **Check:** `read_machine_status` for `tracer` and `odometry` is `ready`. If the simulation isn't running, do page 2's step 2 first.
- **Fix:** `troubleshooting.md`, "`tracer` isn't ready".

## Step 3: Write show()

- **Teach:** `drift.py` drives the robot, and after each move calls `show()`, which prints odometry's pose next to the ground truth. The learner writes `show()`. Positions are in meters from the charging dock: x is east along the south aisle, y is north, and a heading of 0° faces east.
- **User:** on the course page, under **Write show()**, they click the path to open `drift.py` in the course's editor. In `show()`, in place of the line `raise NotImplementedError("write show()")`, they:
  1. Get the odometry sensor by its name: `MovementSensor.from_robot(robot, "odometry")`.
  2. Read its position in meters: `point, _ = await odometry.get_position(extra={"return_relative_pos_m": True})`. Odometry's x is `point.latitude`, and its y is `-point.longitude`.
  3. Read its heading in degrees: `(await odometry.get_orientation()).theta`.
  4. Read the ground truth: `await true_pose(robot)` returns the true `(x, y, heading)`.
  5. Print both poses on one line, with the move: x and y to three decimal places, the heading to one.
- The code is theirs to write (rule 9). If they're stuck after trying, give one hint at a time; `solutions/drift.py`, which the course page opens, has one way.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, write show() in drift.py in its editor, and save the file. Then come back here." Action: "I wrote show() and saved drift.py".

## Step 4: Drive 1 m

First the robot at the dock, then the drive. Each is a terminal step.

1. **User:** `course-tools status`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste the line that starts with robot:". **Check:** (0, 0) m and heading 0°, to within a few millimeters and tenths of a degree. If not, the robot was driven: the learner resets the world from the `sim-world` card on the CONTROL tab, `{"command": "reset"}` (`config.md`), and reads again.
2. **User:** first, to watch it move: on this machine's **CONTROL** tab, open the `overview-cam` card: the whole office from above, with the Tracer at its charging dock. Then, in the course's terminal:

```sh
cd ~/exercises/course-files
python drift.py 1000
```

   The distance is in millimeters, so `1000` is 1 m. It drives east and prints the line their `show()` makes. Ask with `ask_user_question`, question: "On this machine's CONTROL tab, open the overview-cam card. Then switch to the course page, run python drift.py 1000 in its terminal, and come back here." One field: "Paste the line your show() printed".
   **Check:** odometry near (1.011, 0.000) m and 0.1°, true near (1.002, 0.000) m and 0.0°. Their line can be laid out differently. The course's own runs read a gap of 9 to 10 mm and 0.1°.
- **Teach:** odometry reads a little long, and a little turned. `course-tools status` and `drift.py` read ground truth from the simulator; the machine's frame system keeps `tracer` at (0, 0) however far it drives, so don't read its position from there.
- **Fix:** `NotImplementedError: write show()` → step 3 isn't done, or the file isn't saved. The robot has already driven: they finish `show()`, reset the world as above, and drive again. Odometry reads 0.000 after the drive → its position was read in degrees; it needs `extra={"return_relative_pos_m": True}`. Anything else → `troubleshooting.md`, "The course's scripts".

## Step 5: Check the gap, and compare it with the guess

- **Teach:** the gap is the distance between the two positions, √(Δx² + Δy²) in meters, and the heading gap is the difference in degrees. The learner works both out from their line (rule 9).
- **User**, in the course's terminal, with their two numbers, the robot still where `drift.py` stopped it:

```sh
course-tools check-exercise drift --gap <meters> --heading <degrees>
```

- **Ask** with `ask_user_question`, question: "In the course page's terminal, run course-tools check-exercise drift with --gap and --heading and the two numbers you worked out. Then come back here." One field: "Paste what the check printed".
- **Check:** two PASS lines: `the robot on the south aisle, facing east` and `the gap you measured`. The limits are 0.005 m and 0.2° of the true gap.
- **Fix:** the south aisle line fails: reset the world and run `drift.py 1000` again. The gap line fails: the gap is worked out wrong; the check says what it measured. A gap of 0 fails: odometry is never exact. "The robot is still moving": wait, and run it again.
- **Then:** their guess from page 2 is saved on the course page, which shows it below the check. Tell them to look at it there next to the gap they measured. The guess is in centimeters, the gap in meters. Don't ask for the guess here. Page 4, a Lesson, explains the drift.
- Page 3 doesn't drive back. Page 5 resets the world and drives further.

Then follow "End the page" in the skill.
