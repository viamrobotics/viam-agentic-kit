# Page 7: An obstacle that isn't on the map

**Starts with:** `nav` and `nav-view` ready, `slam` localized, the zones in place, and `go_to.py` working (pages 5 and 6).

Four steps. Values are in `config.md`. The learner puts a meeting-room chair in the robot's way and sees how it copes.

## Step 1: Start at the dock, and predict

- **User:** if the robot isn't at the charging dock, in the course's terminal: `python go_to.py charging-dock`.
- **Teach:** the map is what was there when it was made; the LIDAR sees what's there now. Near the robot, nav adds what the scan shows to the map's costmap.
- **Ask** with `ask_user_question`: "A chair stands in the aisle at the mouth of the south aisle. What will the robot do on its way to desk-3?" One field: "Your prediction". Don't judge it (rule 9).

## Step 2: Move the chair

- **User:** on this machine's **CONTROL** tab, on the `sim-world` card, send:

```json
{"command": "set_prop_pose", "prop": "office/room1_chair00", "position": [2.0, 0, 0], "orientation_wxyz": [1, 0, 0, 0]}
```

  It moves one of the meeting room's chairs to (2.0, 0), on open floor where the robot drives out of the dock. They see it in the `overview-cam` card. Don't reset the world after this: a reset puts the chair back.
- **Ask** with `confirm_and_continue`, message: "On this machine's CONTROL tab, send the set_prop_pose command above from the sim-world card, and find the chair in the overview-cam card." Action: "The chair is in the aisle".

## Step 3: Send the robot

- **User:** keep nav-stack-ui closed. Open the `nav-view` card on the CONTROL tab beside `overview-cam`. In the course's terminal:

```sh
python go_to.py desk-3
course-tools check-exercise obstacle
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, open nav-view and overview-cam. Then switch to the course page, run python go_to.py desk-3, then course-tools check-exercise obstacle, in its terminal, and come back here." Fields: "Paste what the check printed", "What did the robot do?"
- **Check:** both lines PASS: the chair is where it was put and wasn't moved, and the robot reached desk-3. The course's runs went round the chair (about 10 m) or replanned by the north aisle (about 16.6 m); either passes.
- **Teach:** `nav-view` doesn't draw the chair: it draws the map's costmap, and the chair is only in the scan. The map keeps what was there until it is made again.
- **Fix:** `troubleshooting.md`, "The obstacle".

## Step 4: The quiz

- **User:** the quiz is on the course page: what did the robot do, and what would two chairs side by side do?
- Before the next page, the chair can stay or go back: a world reset puts it back, and moves the robot to the dock, where page 3's localizing has to be done again.

Then follow "End the page" in the skill.
