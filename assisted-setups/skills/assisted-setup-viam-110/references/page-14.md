# Page 14: Send the robot to a point

**Starts with:** `slam` localizing on `tracer-office`, and check 4 passing (page 13). No `nav` yet, or this page partly done.

Three steps. Values are in `config.md`. You add navigation. The learner sends the robot to the point with `go_to_point.py` and checks it, in the course's terminal. Don't move the robot yourself on this page.

## Step 1: Add navigation

- **Do:** add `nav` (`config.md`, "Navigation"). Call `read_current_config_errors_and_warnings`.
- **Teach:** `nav` plans a path round what's on the map. Its footprint is the Tracer's, 0.702 by 0.61 m, with 0.2 m of clearance. It stops within 0.1 m of a goal.
- **Do:** name what is staged, then `suggest_save`, alone in its response.
- **Check:** `read_machine_status` for `nav` is `ready`.

## Step 2: Send the robot to a point

- **Teach:** `navigate_to_point` takes a point in the map frame and returns as soon as the goal is accepted, before the robot arrives; the script then polls `get_navigation_status` until the goal ends. Arriving is judged from SLAM's estimate.
- **User:** keep nav-stack-ui closed. In the course's terminal, to a point across the desks:

```sh
cd ~/exercises/course-files
python go_to_point.py 3.0 3.2
```

  The point is in metres on the map. Watch it in the `overview-cam` card. They can pick another point from the floor plan, but not one close to a wall: `nav` keeps trying and never fails.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to_point.py 3.0 3.2 in its terminal, or a point of your own. Then come back here." One field: "Paste the last lines it printed".
- **Check:** `goal: GOAL_STATE_SUCCEEDED`, and where nav thinks it is.
- **Fix:** `ResourceNotFoundError` for `nav` right after the save: it isn't up yet; run it again in a few seconds. A goal that never ends: Ctrl+C, cancel the goal on `nav`'s card on the CONTROL tab, and pick another point. The robot stops far from the point: SLAM was lost; `pose_log.py`'s match score shows it; recover as on page 13, then send the point again.

## Step 3: Where did it really stop?

- **User:** in the course's terminal, with the point they sent:

```sh
python check_drive.py here
course-tools check-exercise point 3.0 3.2
```

  The first is page 10's comparison, SLAM's pose next to the true one, where the robot is now.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python check_drive.py here, then course-tools check-exercise point with your point, in its terminal. Then come back here." One field: "Paste what both printed".
- **Check:** PASS: the robot stopped within 0.25 m of the point. The course's run: within 0.10 m.
- **Teach:** nav said succeeded from SLAM's estimate; the check reads where the robot really is.

Then follow "End the page" in the skill.
