# Page 5: Send the robot to locations

**Starts with:** `course-tools check-exercise localize` passing (page 3), and `nav` ready. No `nav-view` yet, or this page partly done.

Five steps. Values are in `config.md`. You add the camera that shows the robot's path. The learner adds the missing location, writes `go_to()`, sends the robot and runs the checks.

## Step 1: nav's values, and the camera that draws its path

- **Do:** read `nav`'s attributes from the config, and say what they mean in two sentences: the footprint is the robot's outline, 0.702 by 0.61 m, and it keeps 0.2 m of clearance on each side. Within 0.1 m and 0.17 radians (about 10°) of the goal counts as arrived. If any differs from `config.md`, say which; don't change it unless the learner agrees.
- **Do:** add `nav-view` (`config.md`). Name it.
- **Check:** `read_machine_status` for `nav-view` is `ready`.
- **Teach:** for now `nav-view` shows only the map. Once the robot has a goal, it also shows the costmap, with the clearance in orange, the path in green, and the goal as a magenta ring. Keep nav-stack-ui closed while the robot drives.

## Step 2: List the locations

- **Teach:** a location is a named pose on the map.
- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python go_to.py list
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to.py list in its terminal. Then come back here." One field: "Paste what it printed".
- **Check:** six locations, and no desk-4. If desk-4 is there, it was added earlier: go to step 4.

## Step 3: Add desk-4

- **User:** read desk-4's coordinates off the floor plan on the course page (rule 9: don't give them), and in the course's terminal:

```sh
cd ~/exercises/course-files
python go_to.py add desk-4 <x> <y>
```

- **Ask** with `ask_user_question`, question: "Read desk-4's position off the floor plan on the course page, then run python go_to.py add desk-4 with it in the course page's terminal. Then come back here." One field: "Paste what it printed".
- **Check:** `added desk-4 at`, with their numbers. Don't judge the numbers: step 5's check at desk-4 does, within 0.05 m.

## Step 4: Write go_to()

- **User:** in the course's editor, open `go_to.py`. They complete `go_to()`, which sends the robot to a location, waits until it stops, and compares where it stopped with the ground truth. The rest of the script is written for them. In place of the line `raise NotImplementedError(...)`, they:
  1. Send the goal with `await nav.navigate_to_location(name)`. It returns as soon as `nav` accepts the goal, before the robot arrives.
  2. Wait until the robot is done. Read the goal's state once a second, for as long as it's `GoalState.GOAL_STATE_ACTIVE`, with `await asyncio.sleep(1)` between readings:

```python
status = await nav.get_navigation_status()
state = status.goal.state
```

  3. Print the location's name and the goal's final state. `GoalState.Name(state)` gives the state as text.
  4. Read the location's own position and the ground truth:

```python
goal = (await nav.get_location(name)).position.pose   # millimeters
x, y, heading = await true_pose(robot)                # meters
```

  5. Print both positions in meters, and the distance between them. Divide `goal.x` and `goal.y` by 1000. `math.hypot(dx, dy)` gives the distance.
  6. Return `True` if the state is `GoalState.GOAL_STATE_SUCCEEDED`, and `False` if it isn't.
- The code is theirs to write (rule 9). If they're stuck, `solutions/go_to.py`, which the course page opens, has one way. Page 10's mission uses this function, so keep its name and what it returns.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, write go_to() in go_to.py in its editor, and save the file. Then come back here." Action: "I wrote go_to() and saved go_to.py".

## Step 5: Send the robot, and check

- **User:** in the course's terminal, one at a time, each check with the robot stopped. Watch each drive in the `nav-view` and `overview-cam` cards on the **CONTROL** tab.

```sh
cd ~/exercises/course-files
python go_to.py desk-1
course-tools check-exercise navigate desk-1
python go_to.py desk-4
course-tools check-exercise navigate desk-4
python go_to.py charging-dock
course-tools check-exercise navigate charging-dock
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run go_to.py, then course-tools check-exercise navigate, for desk-1, desk-4 and charging-dock, in its terminal. Then come back here." One field: "Paste what the three checks printed".
- **Check:** each PASSes, within 0.25 m. The course's runs: within 0.15 m. At desk-4 there are two lines: `navigate: desk-4 on the map` and `navigate: the robot at desk-4`.
- **Fix:**
  - `navigate: desk-4 on the map` fails: it's in the wrong place, and the check says how far off. Remove it and add it again (`troubleshooting.md`, "Locations").
  - `NotImplementedError: write go_to`: step 4 isn't done, or the file isn't saved. The robot hasn't moved.
  - The robot never arrives, `go_to()` ends at once, or the goal succeeded but the check fails: `troubleshooting.md`, "Locations".
- **Teach:** `nav` stops within 0.1 m of the goal by SLAM's estimate, and that estimate has its own error. That's why the check allows 0.25 m.
- **User:** the question on the course page, under **When a robot says it arrived**, is part of the exercise: a robot reports success 0.4 m from its desk. What's the likely cause, and what would they check first? They answer it there.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and answer the question under When a robot says it arrived. Then come back here." Action: "I answered the question".

Then follow "End the page" in the skill.
