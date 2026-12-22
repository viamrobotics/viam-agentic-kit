# Page 14: Send the robot to a point

**Starts with:** `slam` localizing on `tracer-office`, and `course-tools check-exercise localize` passing (page 13). The learner's `reading()` written in `check_drive.py` (page 10). No `nav` yet, or this page partly done.

Three steps. Values are in `config.md`. You add navigation. The learner sends the robot to the point with `go_to_point.py` and checks it, in the course's terminal. Don't move the robot yourself on this page.

## Step 1: Add navigation

- **Do:** add `nav` (`config.md`, "Navigation"). Call `read_draft_config_errors_and_warnings`.
- **Teach:** `nav` finds the robot's pose from `slam`, plans a path around the obstacles and keep-out zones on the map, and drives the robot along it. Its footprint is the Tracer's, 0.702 by 0.61 m, with 0.2 m of clearance. Within 0.1 m of the point counts as arrived.
- **Do:** name what you saved.
- **Check:** `read_machine_status` for `nav` is `ready`.

## Step 2: Send the robot to a point

- **Teach:** `navigate_to_point` takes a point in the map frame and returns as soon as the goal is accepted, before the robot arrives; the script then polls `get_navigation_status` until the goal ends. Arriving is judged from SLAM's estimate.
- **User:** keep nav-stack-ui closed. In the course's terminal, to a point across the desks:

```sh
cd ~/exercises/course-files
python go_to_point.py 3.0 3.2
```

  The point is in meters on the map. Watch it in the `overview-cam` card. Another point of their own comes at the end of the page.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to_point.py 3.0 3.2 in its terminal. Then come back here." One field: "Paste the last lines it printed".
- **Check:** `goal: GOAL_STATE_SUCCEEDED`, then where nav thinks the robot is and where it really is.
- **Teach:** the straight line runs under the desks, where the robot doesn't fit. The LIDAR sees only their legs, so the map seems to have room between them. The reference map has keep-out zones over the desks, so `nav` plans around them.
- **Fix:** `ResourceNotFoundError` for `nav` right after it was added: it isn't up yet; run it again in a few seconds. A goal that never ends: Ctrl+C, cancel the goal on `nav`'s card on the CONTROL tab, and pick another point. The robot stops far from the point: SLAM was lost; `pose_log.py`'s match score shows it; recover as on page 13, then send the point again.

## Step 3: Where did it really stop?

- **User:** in the course's terminal, in the same place:

```sh
cd ~/exercises/course-files
python check_drive.py here
course-tools check-exercise point 3.0 3.2
```

  The first is page 10's comparison, SLAM's pose next to the true one, where the robot is now.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python check_drive.py here, then course-tools check-exercise point 3.0 3.2, in its terminal. Then come back here." One field: "Paste what both printed".
- **Check:** PASS: the robot stopped within 0.25 m of the point. The course's run: within 0.10 m.
- **Fix:** `NotImplementedError: write reading()`: it isn't written yet; they do page 10's part first, or use `solutions/check_drive.py` as a guide. The robot hasn't moved.
- **Teach:** `nav` decides the robot has arrived from SLAM's pose, not the ground truth. So the robot stops in the right place only when SLAM is right about where it is. That's why they practiced judging a map and localizing first.
- If they want, they try another point from the floor plan and check it the same way. Not one close to a wall: `nav` can keep trying for a long time.

Then follow "End the page" in the skill.
