# Page 10: Judge your map

**Starts with:** `slam` in mapping mode with page 9's map, in the same simulation: the map is in the machine's `/tmp`, so it goes when a simulation in Viam's cloud ends. If `slam` has no map, say so, and ask with `ask_user_question`: "Your map from page 9 is gone, because the simulation restarted. What do you want to do?" Options exactly: **Map the section again**, **Continue without it**. For the first, they do page 9 again first. For the second, this page has nothing to judge: the later exercises use the course's reference map, so they go on to the next page. Stop either way.

Four steps. Values are in `config.md`. You optimize the map. The learner looks at it, writes `reading()`, runs the check drive and decides: the judgment is theirs. Don't move the robot yourself on this page.

## Step 1: Optimize, and look at the map

- **Do:** say that you're optimizing the map, then send `slam` `{"command": "optimize"}`, alone in its response, and tell the learner what it answered.
- **Teach:** `optimize` adjusts the whole pose graph at once, using every link SLAM recorded, and redraws the map from it. SLAM ended a few centimeters off beside the dock, which says the map is good there; it doesn't say it's good at the far end of the north aisle. Check the map where the robot will go: in the picture, walls single and straight, nothing unknown where it will drive; in the numbers, SLAM against the ground truth at several points. On a real robot, you'd mark a few points on the floor, measure where they are, and compare SLAM's position at each.
- **User:** open nav-stack-ui in a new browser tab, `https://nav-stack-ui_viam-labs.viamapplications.com/`, and pick this machine. Then close it: left open, it can stop the robot's moves.
- **Ask** with `ask_user_question`, question: "Open nav-stack-ui in a new tab, pick this machine, and look at the map. Then close nav-stack-ui and come back here." One field: "What do you see: are the walls single and straight?"

## Step 2: The check drive

- **User:** in the course's editor, open `check_drive.py` and write `reading()`, which the script calls at each of six points. It prints the point's name and SLAM's position next to the ground truth, and returns the distance between them in meters. It uses the same calls as `errors()` on page 9:

```python
x, y, _ = await true_pose(robot)                                    # meters
slam_pose = await SLAMClient.from_robot(robot, "slam").get_position()  # millimeters
```

  SLAM's `x` and `y` are in millimeters, so they divide them by 1000. The code is theirs to write (rule 9). If they're stuck, `solutions/check_drive.py` has one way. The script waits for each move to end, so the robot is stopped when `reading()` runs. Write it before the drive. Then, with the robot at the dock facing east, in the course's terminal:

```sh
cd ~/exercises/course-files
python check_drive.py
```

  It drives around the section they mapped and prints a line for each point. `slam` is still mapping, so this drive also adds to the map. Page 14 uses `reading()` again.
- **Ask** with `ask_user_question`, question: "Switch to the course page, write reading() in check_drive.py, and run python check_drive.py in its terminal. Then come back here." One field: "Paste what it printed".
- **Check:** a reading at all six points. The course's run: the worst point 0.13 m off after `optimize`.
- **Fix:**
  - The robot isn't at the dock facing east: `python section_route.py home` works only from the end of page 9's route, (1.5, 0) facing south. From anywhere else, the learner drives it back with **MoveStraight** and **Spin** on the `tracer` card, using `course-tools status` to see where it is. Don't reset the world: `slam` is mapping, and wouldn't know the robot moved.
  - `NotImplementedError: write reading()`: the robot has already driven to the first point, (5, 0) facing east. They write `reading()`, then on the `tracer` card **Spin** 180°, **MoveStraight** 5000 mm and **Spin** 180° to go back to the dock, and run the check drive again.
  - A reading far off at every point: `reading()` compares the wrong values; ask them to print both poses.
  - Far off at one point only, fine at the next: the reading was taken while the robot moved; read only after a move returns.
  - `context canceled`: nav-stack-ui is open. Close it, bring the robot back to the dock as above, and run the check drive again.

## Step 3: Decide

- **Teach:** in this office, navigation needs SLAM within about 0.25 m of the ground truth wherever the robot goes. The worst point decides. If a part is worse, optimize again, drive that part again while SLAM is still mapping, or map again from a reset. From page 12 on, the course runs on its reference map, so a weak map here doesn't hold the learner back.
- **Ask** with `ask_user_question`, question: "Is your map good enough to navigate on?" One field: "Your answer, with the reading that decides it". Any reasoned answer passes; say whether their worst reading is inside 0.25 m.
- **User:** the question on the course page is part of the exercise: another learner's map has these errors, so what should that learner do? They answer it there.

## Step 4: Keep the map (optional)

- The map is in the machine's `/tmp`, so it goes when a simulation in Viam's cloud ends. Only if they want to keep it: in the course's terminal,

```sh
cd ~/exercises/course-files
python save_map.py
```

  It saves the map and downloads it as `section-on.tar.gz` in the course files' folder. Nothing later needs it.
- **Ask** with `ask_user_question`: "Optional: to keep your map, switch to the course page and run python save_map.py in its terminal. Then come back here. Did you save it?" Options exactly: **I saved it**, **I'll skip it**. Either answer finishes the step.

Then follow "End the page" in the skill.
