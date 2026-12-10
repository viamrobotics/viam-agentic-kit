# Page 5: Send the robot to locations

**Starts with:** `slam` localizing and check 4 passing (page 3), and `nav` ready. No `nav-view` yet, or this page partly done.

Five steps. Values are in `config.md`. The learner's own `go_to` drives the robot to places by name and checks where it really stopped.

## Step 1: nav's values, and the costmap camera

- **Do:** read `nav`'s attributes from the config, and say what they mean in two sentences: the footprint is the Tracer's, 0.702 by 0.61 m, with 0.2 m of clearance; a goal counts as reached within 0.1 m and 0.17 rad. If any differs from `config.md`, say which; don't change it unless the learner agrees.
- **Do:** add `nav-view` (`config.md`). Name it, then `suggest_save`, alone in its response.
- **Check:** `read_machine_status` for `nav-view` is `ready`.
- **Teach:** `nav-view` draws `nav`'s costmap, its path and its goal, once a goal has been sent. Keep nav-stack-ui closed while the robot drives.

## Step 2: List the locations

- **Teach:** a location is a named pose on the map, in metres and radians. The Navigation API takes millimetres and degrees, so the course's script converts.
- **User:** in the course's terminal:

```sh
python go_to.py list
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to.py list in its terminal. Then come back here." One field: "Paste what it printed".
- **Check:** six locations, and no desk-4.

## Step 3: Add desk-4

- **User:** read desk-4's coordinates off the floor plan on the course page (rule 9: don't give them), and in the course's terminal:

```sh
python go_to.py add desk-4 <x> <y>
```

- **Ask** with `ask_user_question`, question: "Read desk-4's position off the floor plan on the course page, then run python go_to.py add desk-4 with it in the course page's terminal. Then come back here." One field: "Paste what it printed".
- **Check:** it was added. Step 5's check at desk-4 also checks where it is, within 0.05 m.

## Step 4: Write go_to

- **User:** in the course's editor, open `go_to.py` and write `go_to(name)`: send the robot to the location, wait while the goal is active, and print the true pose next to the location. The course page shows the calls: `navigate_to_location` and `get_navigation_status`. Pages 9 and 10 import it, so keep its name and what it returns.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and write go_to(name) in go_to.py, in its editor. Then come back here." Action: "I wrote go_to".

## Step 5: Go, and check

- **User:** in the course's terminal, one at a time, each followed by its check, with the robot stopped. Watch each in the `nav-view` and `overview-cam` cards on the CONTROL tab.

```sh
python go_to.py desk-1
course-tools check-exercise 5 desk-1
python go_to.py desk-4
course-tools check-exercise 5 desk-4
python go_to.py charging-dock
course-tools check-exercise 5 charging-dock
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run go_to.py and course-tools check-exercise 5 for desk-1, desk-4 and the charging dock, in its terminal. Then come back here." One field: "Paste what the three checks printed".
- **Check:** each PASSes, within 0.25 m. The course's runs: within 0.15 m.
- **Fix:** `5.0` fails at desk-4: it's added at the wrong place; it says how far. Remove it and add it again (`troubleshooting.md`, "Locations"). A check reads a moving robot: wait for `go_to` to finish. A goal that never ends: Ctrl+C; the location is too close to a wall.
- **Teach:** `succeeded` comes from SLAM's estimate of where the robot is; the check reads where it really is.
- **User:** the quiz is on the course page: a robot reported success 0.4 m from its desk. Why, and what would they check?

Then follow "End the page" in the skill.
