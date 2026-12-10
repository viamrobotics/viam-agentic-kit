# Page 9: Dock and load the cup

**Starts with:** `nav` ready, `slam` localized, and `go_to.py` working (page 5). No `front-cam` or `station-tag` yet, or this page partly done.

Five steps. Values are in `config.md`. The learner's own `dock()` turns the tag's reading into the moves that dock the robot, and the station puts a cup on its tray.

## Step 1: Add the cameras and the tag tracker

- **Do:** add `tray-cam`, `front-cam` and `station-tag`, then set the two cameras' frames (`config.md`, "Cameras and tag tracker"). Call `read_current_config_errors_and_warnings`.
- **Teach:** the Tracer has no camera that looks forward. `front-cam` sits 340 mm ahead of the base's centre, looking forward; `station-tag` finds the station's tag in its image and gives its pose. `tray-cam` looks down at the tray.
- **Do:** name what is staged, then `suggest_save`, alone in its response.
- **Check:** `read_machine_status`: all three `ready`. Ask the learner to open `front-cam` on the **CONTROL** tab: it should look level, forward along the robot. Ask with `confirm_and_continue`, message: "On this machine's CONTROL tab, open the front-cam card. It should look level and forward." Action: "front-cam looks forward".

## Step 2: Place an order, and drive to the station

- **User:** in the course's terminal:

```sh
course-tools order
python go_to.py coffee-station
python dock.py read
```

  The first places an order and puts the cup on the station's counter (on a fresh simulation it starts on the floor). The last prints the tag's reading in `front-cam`'s frame.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools order, python go_to.py coffee-station, then python dock.py read in its terminal. Then come back here." One field: "Paste what dock.py read printed".
- **Check:** a reading of tag 0: forward, right and an angle.
- **Fix:** no tag in view: on the `tracer` card, **Spin** toward the station 5° at a time, and read again. `front-cam` sees about 60° either side.

## Step 3: Write dock()

- **Teach:** the docking pose puts `front-cam` 111 mm in front of the tag, square to it. From one reading: turn, drive straight, turn back. The course page works it once with real numbers.
- **User:** in the course's editor, open `dock.py` and write `dock(robot)`: the three moves from the reading, one at a time, the distance in whole millimetres. Page 10 imports it.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and write dock(robot) in dock.py, in its editor. Then come back here." Action: "I wrote dock()".

## Step 4: Dock

- **User:** keep nav-stack-ui closed. Watch in the `front-cam` card. In the course's terminal:

```sh
python dock.py
course-tools check-exercise 6
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python dock.py, then course-tools check-exercise 6, in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** `6.1` PASS: within 30 mm and 3° of the docking pose. The course's runs docked to 3 to 6 mm. `6.2` (the cup) fails until step 5.
- **Fix:** `troubleshooting.md`, "Docking".

## Step 5: Load the cup

- **User:** on this machine's **CONTROL** tab, open the `tray-cam` card. On the `coffee-station` card, send:

```json
{"command": "load_order"}
```

  It takes about 25 s: the arm finds the tray's tag, picks the cup and puts it in the tray's slot. Then, in the course's terminal, `course-tools check-exercise 6`.
- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, open tray-cam and send load_order from the coffee-station card. When the cup is on the tray, run course-tools check-exercise 6 in the course page's terminal, and come back here." One field: "Paste what the check printed".
- **Check:** `6.1` and `6.2` PASS: docked, and the cup on the tray, upright.
- **Fix:** if they asked you to send `load_order` and the call timed out at about 25 s, check whether the cup moved (`tray-cam`, or `course-tools status`'s `cup:` line) before sending it again.

Then follow "End the page" in the skill.
