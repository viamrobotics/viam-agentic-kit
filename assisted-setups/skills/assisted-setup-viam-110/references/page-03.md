# Page 3: Add the robot and measure its drift

**Starts with:** both course fragments, every resource ready, and the simulation running (page 2). No `tracer` yet, or this page partly done.

Five steps. Values are in `config.md`. The robot is the Tracer, a differential-drive base with a mast and a tray: two driven wheels, the same speed drives straight, different speeds turn.

## Step 1: Build the Tracer's files

- **Teach:** the course doesn't ship AgileX's meshes. A script fetches them from AgileX and converts them to a format the simulation loads.
- **User**, in the course's terminal, with a new folder of their choice in place of `<TRACER_DIR>`:

```sh
get_tracer.sh --package <TRACER_DIR>
```

  The script shows the license of both sources and asks before it clones them. One of them, `agilexrobotics/tracer_ros`, states no license. The answer is the learner's to give; don't recommend one. If they answer no, nothing is cloned and this page can't be finished: say so and stop.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run get_tracer.sh --package with a new folder in its terminal. Then come back here." One field: "Paste the last few lines the script printed".
- **Check:** it printed `Built in` and a `viam packages upload` command.
- **Fix:** `troubleshooting.md`, "get_tracer.sh".

## Step 2: Upload the package

- **Do:** call `read_machine_metadata` and take `organization.id` (and its name).
- **Teach:** a package is how files reach a simulated machine. This one is private to the learner's organization, so the machine has to be in that same organization.
- **User:** run the upload command the script printed, with `<ORG_ID>` replaced by the id you give them. It looks like this; the path is the one the script printed:

```sh
viam packages upload --path "<TRACER_DIR>/agilex-tracer.tar.gz" \
    --org-id <ORG_ID> --name agilex-tracer --version 0.1.0 --type archive
```

- **Ask** with `ask_user_question`, question: "In the course page's terminal, run the viam packages upload command above, with your organization id. Then come back here." One field: "Paste what the upload printed".
- **Check:** it reports success, with no error. You can't list packages, so the save in step 3 is the real check.
- **Fix:** `troubleshooting.md`, "The upload".

## Step 3: Add the package, the base and odometry

- **User:** write the package block from `config.md`, with the organization id filled in, in your message's text (rule 12). They choose **JSON** on the CONFIGURE tab and paste it at the top level. Then they save. Ask with `confirm_and_continue`, message: "On this machine's CONFIGURE tab, switch to JSON and paste the package block above at the top level. Then save." Actions: "I pasted the package block in JSON mode", "I saved it". This stays on the machine page, so the chat stays open.
- **Check:** `read_machine_config` shows `agilex-tracer` in `packages`, with the right organization id, `type` `archive`, and the uploaded version. If the version is wrong, fix it yourself with `update_machine_config_item`. If the organization id or `type` is wrong, the learner corrects the block in JSON mode and saves again.
- **Do:** add the base `tracer`, then set its frame, then add `odometry` (`config.md`). Call `read_draft_config_errors_and_warnings`.
- **Teach:** the base's +Y is its forward. The frame turns it -90° about z, so it starts at the charging dock facing east. `odometry` counts wheel turns, with three small errors a rover like the Tracer has: each wheel reads 1% long, the right wheel 0.1% more than the left, and the distance between the wheels is 1% off.
- **Do:** name what you saved (the base and its frame, odometry).
- **Check:** `read_machine_status` for `tracer` and `odometry` is `ready`. If the simulation isn't running, do page 2's step 2 first.
- **Fix:** `troubleshooting.md`, "`tracer` isn't ready".

## Step 4: Drive 1 m and read the gap

First the robot at the dock, then the drive. Each is a terminal step.

1. **User:** `course-tools status`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste the line that starts with robot:". **Check:** (0, 0) m and heading 0°, to within a few millimetres and tenths of a degree. If not, the robot was driven: the learner resets the world from the `sim-world` card on the CONTROL tab, `{"command": "reset"}` (`config.md`), and reads again.
2. **User:** first, to watch it move: on this machine's **CONTROL** tab, open the `overview-cam` card: the whole office from above, with the Tracer at its charging dock. Then, in the course's terminal:

```sh
python drift.py 1000
```

   It drives 1 m east and prints odometry's position and heading next to the true ones. Ask with `ask_user_question`, question: "On this machine's CONTROL tab, open the overview-cam card. Then switch to the course page, run python drift.py 1000 in its terminal, and come back here." One field: "Paste the line that starts with after".
   **Check:** odometry near (1.011, 0.001) m and 0.1°, true near (1.002, 0.000) m and 0.0°. The course's own runs read a gap of 9 to 10 mm and 0.1°.
- **Teach:** odometry reads a little long, and a little turned. `course-tools status` and `drift.py` read ground truth from the simulator; the machine's frame system keeps `tracer` at (0, 0) however far it drives, so don't read its position from there.
- **Fix:** `drift.py` fails → `troubleshooting.md`, "The course's scripts".

## Step 5: Check the gap, and compare it with the guess

- **Teach:** the gap is how far odometry's position is from the true one, √(Δx² + Δy²) in metres, and the heading gap is the difference in degrees. The learner works both out from the line they pasted (rule 9).
- **User**, in the course's terminal, with their two numbers, the robot still where `drift.py` stopped it:

```sh
course-tools check-exercise 2 --gap <metres> --heading <degrees>
```

- **Ask** with `ask_user_question`, question: "In the course page's terminal, run course-tools check-exercise 2 with the gap and the heading you worked out. Then come back here." One field: "Paste what the check printed".
- **Check:** `2.1` and `2.2` both PASS. The limits are 0.005 m and 0.2° of the true gap.
- **Fix:** `2.1` fails: the robot isn't on the south aisle facing east; reset the world and run `drift.py 1000` again. `2.2` fails: the gap is worked out wrong; it says what it measured. A gap of 0 fails: odometry is never exact.
- **Ask** with `ask_user_question`, question: "What was your guess on page 2, and how does it compare?" One field: "Your guess from page 2". Then compare it with their gap in one sentence. Page 4, a Lesson, explains why.
- Page 3 doesn't drive back. Page 5 resets the world and drives further.

Then follow "End the page" in the skill.
