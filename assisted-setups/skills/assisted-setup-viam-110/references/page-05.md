# Page 5: Predict the drift

**Starts with:** `tracer` and `odometry` ready (page 3), and the simulation running. The learner's `show()` written in `drift.py` (page 3).

Four steps. Values are in `config.md`. You reset the world and, after the check, drive the rest of the way. The learner makes the prediction, drives the 3 m and runs the check: the prediction is the point of the exercise.

## Step 1: Reset the world

- **Teach:** the reset puts the robot back at the dock and restarts odometry, so page 3's error doesn't carry into the prediction.
- **Do:** say that you're resetting the world, then send `sim-world` `{"command": "reset"}` (`config.md`), alone in its response. Tell the learner when it answers. Don't move the robot.

## Step 2: Predict

- **Teach:** odometry's distance error is the drive's length times the error per meter, which they measured on page 3. Predict the distance along the aisle only: how far odometry's x will be from the true x.
- **User:** on the course page, under **Predict the distance error**, they type their prediction in meters in the box and click **Save**. The course keeps it there.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and save your prediction for a 3 m drive east, in meters, in the box there. Then come back here." Action: "I saved my prediction on the course page". Don't ask for the number here, and don't correct it if they tell you (rule 9); the check does.

## Step 3: Drive 3 m and check

- **User:** to watch, the `overview-cam` card on this machine's **CONTROL** tab. In the course's terminal:

```sh
cd ~/exercises/course-files
python drift.py 3000
```

  Then, with the robot stopped at the far end and the prediction they saved in place of `<meters>`:

```sh
course-tools check-exercise drift --predict <meters>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python drift.py 3000, then course-tools check-exercise drift with --predict and the prediction you saved, in its terminal. Then come back here." One field: "Paste what both printed".
- **Check:** `drift.py` shows odometry about 0.03 m ahead of the true position (the course's runs: 0.029 to 0.030 m). The check's `your prediction` line PASSes within 0.01 m of odometry's error along the drive.
- **Fix:** `your prediction` fails:
  - By about a third: the robot wasn't reset, so it drove from page 3's far end while odometry counted from the dock: 4 m, not 3. Do step 1 again, then the learner drives and checks again.
  - More than 0.01 m too high: they may have added the sideways error the heading makes, about 1 cm on this drive. Predict the distance along the aisle only.
  - Too short a drive, or `the robot on the south aisle, facing east` fails: the robot isn't at the far end of the 3 m drive.
  - `NotImplementedError: write show()`: `show()` isn't written yet: page 3's step 3. The robot has already driven, so do step 1 again before the next drive.

## Step 4: Drive back to the dock

- **Do:** only after the check in step 3 has run. Say that you're driving the robot back: Spin 180° at 30°/s, MoveStraight 3000 mm at 300 mm/s, then Spin 180° at 30°/s (`config.md`, "DoCommands and moves"), one call per response, each after the last has finished.
- **User:** then, in the course's terminal, `course-tools status`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste the robot: and odometry: lines".
- **Check:** back at the dock, odometry and the truth are a couple of centimeters and about half a degree apart (the course's run: 16 mm and 0.5°).
- **Teach:** out and back, the distance error almost cancels: odometry read 1% long both ways. The heading error doesn't: each straight turned odometry's heading about 0.3° the same way, and the two turns changed it by almost nothing. On a real robot, random error (a wheel slips, the floor is uneven) comes on top, so a real prediction is a range, not a single number.
- Don't run the drift check here: back at the dock the distance error has canceled.

Then follow "End the page" in the skill.
