# Page 10: Judge your map

**Starts with:** `slam` in mapping mode with page 9's map, in the same simulation: the map is in `/tmp` and doesn't survive a restart. If the simulation was restarted since page 9, the map is gone: say so, and that page 9 has to be run again.

Four steps. Values are in `config.md`. You optimize the map. The learner looks at it, writes `reading()`, runs the check drive and decides: the judgement is theirs. Don't move the robot yourself on this page.

## Step 1: Optimize, and look at the map

- **Do:** say that you're optimizing the map, then send `slam` `{"command": "optimize"}`, alone in its response, and tell the learner what it answered.
- **Teach:** `optimize` adjusts the whole pose graph at once, using every link SLAM recorded, and redraws the map from it. SLAM ended a few centimetres off beside the dock, which says the map is good there; it doesn't say it's good at the far end of the north aisle. Check the map where the robot will go: in the picture, walls single and straight, nothing unknown where it will drive; in the numbers, SLAM against the truth at several points.
- **User:** open nav-stack-ui in a new browser tab, `https://nav-stack-ui_viam-labs.viamapplications.com/`, and pick this machine. Then close it: an open nav-stack-ui stops the robot's moves when its tab loses focus.
- **Ask** with `ask_user_question`, question: "Open nav-stack-ui in a new tab, pick this machine, and look at the map. Then close nav-stack-ui and come back here." One field: "What do you see: are the walls single and straight?"

## Step 2: The check drive

- **User:** in the course's editor, open `check_drive.py` and write `reading()`: print SLAM's pose next to the true pose, and return how far apart they are. The script waits for each move to end, so the robot is stopped when `reading()` runs. Then, from the dock facing east, in the course's terminal:

```sh
cd ~/exercises/course-files
python check_drive.py
```

  It drives round the section and calls `reading()` at six points. They print the point's name with it: `reading()` is used again on page 14. If they're stuck, `solutions/check_drive.py` has one way.
- **Ask** with `ask_user_question`, question: "Switch to the course page, write reading() in check_drive.py, and run python check_drive.py in its terminal. Then come back here." One field: "Paste what it printed".
- **Check:** a reading at all six points. The course's run: the worst point 0.13 m off after `optimize`.
- **Fix:** the robot isn't at the dock facing east: `python section_route.py home` first. A reading far off at every point: `reading()` compares the wrong values; ask them to print both poses. Far off at one point only, fine at the next: the reading was taken while the robot moved; read only after a move returns. `context canceled`: nav-stack-ui is open; close it, `python section_route.py home`, and run the check drive again.

## Step 3: Decide

- **Teach:** navigation needs SLAM within about 0.25 m of the truth where the robot goes. If a part is worse, optimize again, drive that part again while SLAM is still mapping, or map again from a reset. From page 12 on, the course runs on its reference map, so a weak map here doesn't hold the learner back.
- **Ask** with `ask_user_question`, question: "Is your map good enough to navigate on?" One field: "Your answer, with the reading that decides it". Any reasoned answer passes; say whether their worst reading is inside 0.25 m.
- **User:** the quiz is on the course page: from another map's readings, would they navigate on it, and if not, what would they do?

## Step 4: Keep the map (optional)

- Only if they want to keep it: in the course's terminal,

```sh
python save_map.py
```

  It saves the map and downloads it as `section-on.tar.gz` in the course files' folder. Nothing later needs it.
- **Ask** with `confirm_and_continue`, message: "Optional: switch to the course page and run python save_map.py in its terminal to keep your map. Then come back here." Actions: "I saved it", "I'll skip it".

Then follow "End the page" in the skill.
