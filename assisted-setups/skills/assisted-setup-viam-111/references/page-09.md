# Page 9: Dock and load the cup

**Starts with:** `nav` ready, `course-tools check-exercise localize` passing, and the learner's `go_to()` working (page 5). No `front-cam`, `tray-cam` or `station-tag` yet, or this page partly done.

Five steps. Values are in `config.md`. You add the cameras and the tag tracker. The learner writes `dock()`, which turns one reading of the station's tag into the moves that dock the robot, then has the station put a cup on its tray.

## Step 1: Add the cameras and the tag tracker

- **Do:** add `front-cam` and `tray-cam`, set their frames, then add `station-tag` (`config.md`, "Cameras and tag tracker"). Call `read_draft_config_errors_and_warnings`.
- **Teach:** `front-cam` looks forward, 340 mm ahead of the base's center, to see the station's tag. `station-tag` finds the tag in its image; the tag's printed width, 160 mm, lets it work out the distance. `tray-cam` looks down at the tray, to watch the cup.
- **Do:** name what you saved.
- **Check:** `read_machine_status`: all three `ready`.
- **User:** open the `front-cam` card on the **CONTROL** tab. Ask with `confirm_and_continue`, message: "On this machine's CONTROL tab, open the front-cam card. It should look level and straight ahead of the robot." Action: "front-cam looks straight ahead".

## Step 2: Drive to the station and read the tag

- **User:** in the course's terminal, one at a time:

```sh
course-tools order
cd ~/exercises/course-files
python go_to.py coffee-station
python dock.py read
```

  The first places an order, and puts a cup on the station's counter. The last prints the tag's place as `front-cam` sees it.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools order, python go_to.py coffee-station, then python dock.py read in its terminal. Then come back here." One field: "Paste what dock.py read printed".
- **Check:** a line like `tag 0: 0.877 m ahead, 0.108 m right, 8.3°`. Their numbers differ.
- **Teach:** the first number is **f**, how far ahead of the camera the tag is. The second is **r**, how far to the right. The third is **a**, how far the robot is turned to the left of facing the station squarely; negative means to the right.
- **Fix:** `no tag in view`: on the `tracer` card, **Spin** toward the station, 5° at a time, and read again after each turn. A positive angle turns left.

## Step 3: Write dock()

- **Teach:** when it's docked, the robot faces the station squarely with the camera 0.111 m from the tag. The camera is 0.340 m ahead of the base's center, and a base turns about its center, so the moves are worked out for the center: a spin, a straight drive, a spin.
- **User:** the course page, under **Work out the moves**, has the drawing and one reading worked through. Write the formulas in your text too:

```text
X = f cos(a) + r sin(a)
Y = f sin(a) - r cos(a)

dx = X + 0.340 cos(a) - 0.451
dy = Y + 0.340 sin(a)

h = atan2(dy, dx)

spin       h - a
straight   sqrt(dx² + dy²)
spin       -h
```

  In the course's editor, open `dock.py` and complete `dock()`, in place of the line `raise NotImplementedError(...)`:
  1. Read the tag with `await read_tag(robot)`. It returns f and r in meters and a in degrees, or `None` if no tag is in view. If it's `None`, stop with a message.
  2. Work out the two spins and the distance. Python's `math.cos`, `math.sin` and `math.atan2` use radians: convert a with `math.radians()`, and h back with `math.degrees()`. The constants `CAMERA_AHEAD_M` and `STANDOFF_M` are the 0.340 and the 0.111.
  3. Make the moves in order, one at a time: `await spin(robot, degrees)`, `await move_straight(robot, mm)`, `await spin(robot, degrees)`. A positive spin turns left. `move_straight` takes whole millimeters: multiply the distance by 1000, and round it with `round()`.
- The code is theirs to write (rule 9), and so are the moves for their own reading. If they're stuck, `solutions/dock.py`, which the course page opens, has one way. Page 10's mission uses `dock()`, so keep its name.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, write dock() in dock.py in its editor, and save the file. Then come back here." Action: "I wrote dock() and saved dock.py".

## Step 4: Dock

- **User:** keep nav-stack-ui closed, and watch the tag in the `front-cam` card. In the course's terminal:

```sh
cd ~/exercises/course-files
python dock.py
course-tools check-exercise dock
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python dock.py, then course-tools check-exercise dock, in its terminal. Then come back here." One field: "Paste what both printed".
- **Check:** `dock: the robot at the docking pose` PASSes: within 30 mm and 3°. The course's run: 4 mm and 0.3°. The `load` line fails for now, because the cup isn't on the tray yet.
- **Fix:** `NotImplementedError: write dock`: step 3 isn't done, or the file isn't saved; the robot hasn't moved. The dock line fails: `troubleshooting.md`, "Docking". Don't go on to step 5 until it passes.

## Step 5: Load the cup

- **User:** on this machine's **CONTROL** tab, open the `tray-cam` card. On the `coffee-station` card, send:

```json
{"command": "load_order"}
```

  It takes about 25 seconds: the arm finds the tag on the robot's tray, picks up the cup, and sets it in the slot on the tray. Then, in the course's terminal, `course-tools check-exercise dock` again.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, open tray-cam and send load_order from the coffee-station card. When the cup is on the tray, run course-tools check-exercise dock in the course page's terminal, and come back here." One field: "Paste what the check printed".
- **Check:** both lines PASS: `dock: the robot at the docking pose` and `load: the cup on the tray`.
- **Fix:** `load_order` fails: the robot isn't close enough, or the cup isn't on the counter. Look at the check's dock line first; `course-tools order` puts the cup back on the counter. If they asked you to send `load_order` and the call timed out at about 25 s, check whether the cup moved (`tray-cam`, or `course-tools status`'s `cup:` line) before sending it again.

Then follow "End the page" in the skill.
