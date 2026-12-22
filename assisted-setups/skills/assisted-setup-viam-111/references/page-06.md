# Page 6: Shape the robot's paths

**Starts with:** `nav` ready, `course-tools check-exercise localize` passing, both keep-out zones on the map, and the learner's `go_to()` working (page 5).

Four steps. Values are in `config.md`. The learner predicts how keep-out zones and clearance change a path, and checks each prediction with a preview that doesn't move the robot. You change the clearance. The learner sends the previews and the zone commands, and saves both predictions in the boxes on the course page: don't ask for them here.

## Step 1: Preview with the zones

- **Teach:** the LIDAR sees only a desk's legs, and the robot is too tall to fit under the desktop. A keep-out zone marks an area the robot must not enter, whatever the map says. `plan_to_point` plans a path without driving it.
- **User:** on this machine's **CONTROL** tab, on the `nav` card, send this preview, from desk-2 to desk-5, and find `length_m` in the answer, the path's length in meters:

```json
{"command": "plan_to_point", "x": 8.5, "y": 3.2, "start": {"x": 6.9, "y": 0, "theta": 0}}
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send the plan_to_point preview from the nav card." One field: "Paste length_m from the answer".
- **Check:** about 14.5: the path goes all the way around the end of the desks.

## Step 2: Remove the zones

- **User:** first, the prediction. On the course page, under **Remove the zones**, they type how long the path will be without the zones, and save it. desk-2 and desk-5 are 1.6 m apart from west to east, and 3.2 m from south to north.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and save your prediction for the path without the keep-out zones. Then come back here." Action: "I saved my prediction on the course page". Don't say whether it's close.
- **User:** on the `nav` card, delete both zones, one at a time, then send the preview from step 1 again:

```json
{"command": "delete_zone", "name": "desks-b-c"}
```

```json
{"command": "delete_zone", "name": "desks-a"}
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, delete both zones from the nav card, then send the same plan_to_point preview again." One field: "Paste length_m from the answer".
- **Check:** about 4.8.
- **Teach:** without the zones, `nav` plans under the desks, between their legs. It's longer than the 3.6 m straight line because it keeps clear of the legs, and the robot couldn't drive it. Tell them to compare it with the prediction they saved.
- **User:** put both zones back. On the `nav` card, send each `add_zone` command from `config.md` (write both out in your text, rule 12). Then, in the course's terminal:

```sh
course-tools check-exercise zones
```

- **Ask** with `ask_user_question`, question: "On this machine's CONTROL tab, send both add_zone commands from the nav card. Then run course-tools check-exercise zones in the course page's terminal, and come back here." One field: "Paste what the check printed".
- **Check:** both lines PASS: `zones.1 every desk is in a keep-out zone` and `zones.2 the aisles are open`. Don't go on until they do.
- **Fix:** `troubleshooting.md`, "Zones".

## Step 3: Change the clearance

- **User:** with the zones back, the path is about 14.5 m again, with 0.2 m of clearance. On the course page, under **Change the clearance**, they predict its length with 0.4 m, and save it.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and save your prediction for the path with 0.4 m of clearance. Then come back here." Action: "I saved my prediction on the course page".
- **Do:** set `nav`'s `clearance_m` to 0.4 (`config.md`, "Changing a resource"). Name the change, and wait until `nav` is `ready`.
- **User:** the preview from step 1 again. Ask with `ask_user_question`, question: "On this machine's CONTROL tab, send the same plan_to_point preview from the nav card again." One field: "Paste length_m from the answer".
- **Check:** about 15.3. If it's still about 14.5, `nav` hasn't picked up the new clearance yet: they wait a few seconds and send it again. If it fails, `nav` is still restarting: wait until it's ready.
- **Teach:** the robot keeps farther from the desks and walls, so the path is a little longer. More clearance is safer, but it closes gaps the robot would otherwise fit through: with 0.6 m there's no path at all here. Tell them to compare the length with the prediction they saved.
- **Do:** set `clearance_m` back to 0.2, name the change, and wait until `nav` is `ready`.
- **User:** the preview once more. Ask with `ask_user_question`, question: "The clearance is back at 0.2 m. On this machine's CONTROL tab, send the same plan_to_point preview from the nav card once more." One field: "Paste length_m from the answer".
- **Check:** about 14.5 again. Don't go on while it's longer.

## Step 4: Drive it

- **User:** keep nav-stack-ui closed, and watch the path in the `nav-view` card. In the course's terminal:

```sh
cd ~/exercises/course-files
python go_to.py desk-5
course-tools check-exercise navigate desk-5
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python go_to.py desk-5, then course-tools check-exercise navigate desk-5, in its terminal. Then come back here." One field: "Paste what the check printed".
- **Check:** PASS, within 0.25 m.

Then follow "End the page" in the skill.
