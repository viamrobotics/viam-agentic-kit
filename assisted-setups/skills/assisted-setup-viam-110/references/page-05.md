# Page 5: Predict the drift

**Starts with:** `tracer` and `odometry` ready (page 3), and the simulation running.

Four steps. Values are in `config.md`. You reset the world and, after the check, drive the rest of the way. The learner makes the prediction, drives the 3 m and runs the check: the prediction is the point of the exercise.

## Step 1: Reset the world

- **Teach:** the reset puts the robot back at the dock and restarts odometry, so page 3's error doesn't carry into the prediction.
- **Do:** say that you're resetting the world, then send `sim-world` `{"command": "reset"}` (`config.md`), alone in its response. Tell the learner when it answers. Don't move the robot.

## Step 2: Predict

- **Teach:** odometry's distance error is the drive's length times the error per metre they measured on page 3. Predict the distance only, along the aisle; the heading error is a separate thing.
- **Ask** with `ask_user_question`: "From your page 3 gap, how far off will odometry be along the aisle after a 3 m drive east?" One field: "Your prediction, in metres". Don't correct it (rule 9); the check does.

## Step 3: Drive 3 m and check

- **User:** to watch, the `overview-cam` card on this machine's **CONTROL** tab. In the course's terminal:

```sh
cd ~/exercises/course-files
python drift.py 3000
```

  Then, with the robot stopped at the far end and their prediction in place of `<meters>`:

```sh
course-tools check-exercise 2 --predict <meters>
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python drift.py 3000, then course-tools check-exercise 2 with your prediction, in its terminal. Then come back here." One field: "Paste what both printed".
- **Check:** `drift.py` shows odometry about 0.03 m ahead of the true position (the course's runs: 0.029 to 0.030 m). The check's `2.3` PASSes within 0.01 m of odometry's error along the drive.
- **Fix:** `2.3` fails:
  - By about a third: the robot wasn't reset, so it drove from page 3's far end while odometry counted from the dock: 4 m, not 3. Do step 1 again, then the learner drives and checks again.
  - The prediction counts the heading error, or a way back: predict the distance along the aisle, one way.
  - `2.1` fails: the robot isn't on the south aisle facing east, or isn't 2 m out yet.

## Step 4: Drive back to the dock

- **Do:** only after the check in step 3 has run. Say that you're driving the robot back: Spin 180° at 30°/s, MoveStraight 3000 mm at 300 mm/s, then Spin 180° at 30°/s (`config.md`, "DoCommands and moves"), one call per response, each after the last has finished.
- **User:** then, in the course's terminal, `course-tools status`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste the robot: and odometry: lines".
- **Check:** back at the dock, odometry and the truth are a couple of centimetres and about half a degree apart (the course's run: 16 mm and 0.5°).
- **Teach:** out and back, the distance error almost cancels: odometry read 1% long both ways. The heading error doesn't: the straights and the turns each left a little. On a real robot, random error (wheel slip, the floor) comes on top, so a real prediction is a range; the simulator has none.
- Don't run check 2 here: back at the dock the distance error has cancelled.

Then follow "End the page" in the skill.
