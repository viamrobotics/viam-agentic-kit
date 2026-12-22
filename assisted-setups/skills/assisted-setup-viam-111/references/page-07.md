# Page 7: An obstacle that isn't on the map

**Starts with:** `nav` and `nav-view` ready, `course-tools check-exercise localize` passing, both keep-out zones on the map, and the learner's `go_to()` working (pages 5 and 6).

Five steps. Values are in `config.md`. You give the learner the commands that move the chair. The learner sends them, predicts what the robot will do, sends the robot and runs the check.

## Step 1: Start at the dock

- **Teach:** the map shows what was in the office when it was made; the LIDAR shows what's there now. While the robot drives, `nav` adds what the scan sees near the robot to a small costmap of its own, the local costmap.
- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python go_to.py charging-dock
```

- **Ask** with `confirm_and_continue`, message: "Switch to the course page and run python go_to.py charging-dock in its terminal. When the robot has arrived, come back here." Action: "The robot is at the charging dock".

## Step 2: Move the chair

- **User:** on this machine's **CONTROL** tab, on the `sim-world` card, send:

```json
{"command": "set_prop_pose", "prop": "office/room1_chair00", "position": [2.0, 0, 0], "orientation_wxyz": [1, 0, 0, 0]}
```

  It moves a chair from the first meeting room to (2.0, 0), where the robot drives out of the dock. They find it in the `overview-cam` card. Don't reset the world after this: a reset puts the chair back.
- **Ask** with `confirm_and_continue`, message: "On this machine's CONTROL tab, send the set_prop_pose command from the sim-world card, and find the chair in the overview-cam card." Action: "The chair is in the aisle".
- **User:** then the prediction. The next goal is desk-3, along the south aisle past the chair. On the course page, under **Put a chair in the way**, they type what the robot will do when it meets the chair, and save it.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and save your prediction: what will the robot do when it meets the chair? Then come back here." Action: "I saved my prediction on the course page". Don't ask for it here, and don't judge it if they tell you (rule 9).

## Step 3: Send the robot

- **User:** keep nav-stack-ui closed. On the **CONTROL** tab, open the `overview-cam` and `nav-view` cards. In the course's terminal, the check once the robot has stopped:

```sh
cd ~/exercises/course-files
python go_to.py desk-3
course-tools check-exercise obstacle
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, open nav-view and overview-cam. Then switch to the course page, run python go_to.py desk-3, then course-tools check-exercise obstacle, in its terminal, and come back here." Fields: "Paste what the check printed", "What did the robot do?"
- **Check:** both lines PASS: `obstacle.1 the chair in the robot's way, not moved` and `obstacle.2 the robot at desk-3, past the chair`. The robot may steer around the chair and carry on along the south aisle, or plan a new route by the north aisle. Which one can change from run to run; either passes.
- **Teach:** `nav-view` doesn't draw the chair, because it shows the map's costmap, not the local one. Tell them to compare what the robot did with the prediction they saved.
- **Fix:** `troubleshooting.md`, "The obstacle".

## Step 4: What if the way is closed?

- **User:** the question on the course page, under **What if the way is closed?**, is part of the exercise: two chairs side by side close the south aisle. What will `nav` do? They answer it there.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and answer the question under What if the way is closed? Then come back here." Action: "I answered the question".

## Step 5: Put the chair back

- **User:** only after step 3's check has passed. On the `sim-world` card, send the chair back to its meeting room:

```json
{"command": "set_prop_pose", "prop": "office/room1_chair00", "position": [0.5, 6.35, 0], "orientation_wxyz": [1, 0, 0, 0]}
```

  Not with `reset`: that would also move the robot, and SLAM would lose track of it.
- **Ask** with `confirm_and_continue`, message: "On this machine's CONTROL tab, send the set_prop_pose command that puts the chair back in its meeting room, from the sim-world card. Then check in the overview-cam card that the aisle is clear." Action: "The chair is out of the aisle".

Then follow "End the page" in the skill.
