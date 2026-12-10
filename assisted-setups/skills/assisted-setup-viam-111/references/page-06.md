# Page 6: Shape the robot's paths

**Starts with:** `nav` ready, `slam` localized, and `go_to.py` working (page 5).

Four steps. Values are in `config.md`. The learner predicts how keep-out zones and clearance change a path, and checks each prediction with a preview that doesn't move the robot. Write each prediction in the chat before its preview, so the two sit side by side.

## Step 1: Preview with the zones

- **Teach:** the LIDAR sees only the desks' legs, and the desktops are lower than the Tracer's tray, so under a desk isn't safe. A keep-out zone is knowledge the sensors don't have. `plan_to_point` previews a path without driving it, and its answer's `length_m` is the path's length.
- **User:** on this machine's **CONTROL** tab, on the `nav` card, send this preview, from desk-2 to desk-5:

```json
{"command": "plan_to_point", "x": 8.5, "y": 3.2, "start": {"x": 6.9, "y": 0, "theta": 0}}
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send the plan_to_point preview above from the nav card." One field: "Paste length_m from the answer".
- **Check:** about 14.5 m: round the west end of the desks. The course's run: 14.497 m.

## Step 2: Without the zones

- **User:** on the `nav` card, send `{"command": "list_zones"}` and note the two zones' names. Before removing them, predict the new length.
- **Ask** with `ask_user_question`, question: "On the nav card, send list_zones. Then predict the path's length without the zones." Fields: "The two zones' names", "Your prediction, in metres".
- **User:** on the `nav` card, send, once for each name:

```json
{"command": "delete_zone", "name": "<zone>"}
```

  Then the preview from step 1 again.
- **Ask** with `ask_user_question`, question: "On the nav card, delete both zones, then send the same plan_to_point preview again." One field: "Paste length_m from the answer".
- **Check:** much shorter, straight under the desks (the course's run: 4.757 m). Write their prediction and the preview's length side by side in one sentence. If the preview still goes round, that's what this map does: say so, and that it's why a prediction is worth writing down.
- **User:** add both zones back: on the `nav` card, send the two `add_zone` commands in `config.md` (write both out in your text, rule 12). Then the preview once more.
- **Ask** with `ask_user_question`, question: "On the nav card, send both add_zone commands above, then the preview again." One field: "Paste length_m from the answer".
- **Check:** about 14.5 m again. Then, in the course's terminal, `course-tools check-exercise zones`: both lines PASS (every desk in a keep-out zone, the aisles open). Ask with `ask_user_question`, question: "Switch to the course page and run course-tools check-exercise zones in its terminal. Then come back here." One field: "Paste what the check printed".
- **Fix:** `troubleshooting.md`, "Zones".

## Step 3: A larger clearance

- **Teach:** clearance is the margin nav keeps round the robot. More of it closes narrow gaps and can lengthen a path.
- **Ask** with `ask_user_question`: "With clearance 0.6 m instead of 0.2 m, what will the same preview's length be?" One field: "Your prediction, in metres".
- **Do:** set `nav`'s `clearance_m` to 0.6 with `update_config_item`. Name the change, `suggest_save`, alone in its response, and wait until `nav` is `ready`: a goal sent while it restarts is dropped.
- **User:** the preview from step 1 again. Ask with `ask_user_question`, question: "On the nav card, send the same plan_to_point preview again." One field: "Paste length_m from the answer".
- **Check:** a little longer, farther from the desks (the course's run: 15.275 m). Their prediction and the length side by side, in one sentence.
- **Do:** set `clearance_m` back to 0.2, name it, `suggest_save`, alone in its response, and wait until `nav` is `ready`.

## Step 4: Drive it

- **User:** with the zones in place, in the course's terminal:

```sh
python go_to.py desk-5
course-tools check-exercise 5 desk-5
```

  Watch the path in the `nav-view` card.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to.py desk-5, then course-tools check-exercise 5 desk-5, in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS, within 0.25 m.

Then follow "End the page" in the skill.
