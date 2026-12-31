# Page 2: Start the office and the robot

**Starts with:** nothing (a new machine), a machine from Viam 110, or this page partly done.

Five steps. Values are in `config.md`. You add the office and the robot, start the simulation once the learner says so, and add the robot's file item. The learner connects their code, signs in to the Viam CLI, builds and uploads the robot's files, and runs the check.

## Step 1: Get the machine ready

Look at the config, and say which of these the machine is:

- **New, or partly set up** (no `tracer` of its own): the learner may not have taken Viam 110. Go on with "A new machine".
- **From Viam 110** (`tracer`, `odometry`, `lidar`, `slam` and `nav` are the machine's own): go on with "A machine from Viam 110". Never add the fragment `slam-nav-robot` to it: it would bring a second robot with the same names.
- **Some of those five are the machine's own, but not all:** Viam 110 wasn't finished on it. Say which are missing. Ask with `ask_user_question`: "This machine doesn't have everything from Viam 110. How do you want to go on?" Options exactly: **I'll use a new machine**, **I'll finish Viam 110 first**. For the first, tell them to open this page's link on the course page again and create a new machine there. Stop either way.

**A new machine:**

- **Do:** add each of the three fragments that isn't imported yet (`config.md`, "What the machine already has"), with `add_machine_config_item`. Then `read_draft_config_errors_and_warnings`.
- **Teach:** a fragment is a ready-made piece of config that many machines can share. One brings the office, one the coffee station, and one the robot, with SLAM and navigation configured.
- **Check:** `read_machine_config` shows the three ids, and `read_draft_config`'s `resolvedFragments` has contents for each.
- An error about `agilex-tracer` is expected until step 4: the robot is missing its 3D models. Say so.
- **Fix:** no contents, or an error about a fragment → `troubleshooting.md`, "A fragment can't be found".

**A machine from Viam 110:**

- **Do:** if `tracer`'s frame has a translation other than 0, say that Viam 110 moved the robot's start 5 m along the aisle, and that this course starts at the charging dock. Set the translation to `{"x": 0, "y": 0, "z": 0}`, keeping the orientation (`config.md`, "Changing a resource"). Name the change.
- **Check:** `slam`'s `mode`, `maps_dir` and `active_map` match `config.md`. If they don't, Viam 110's last pages weren't done: say so, set them, and name the change.
- They already have the robot's 3D models: skip step 4 if `agilex-tracer` is in the config's `packages`.

## Step 2: Start the simulation

- **Do:** call `read_simulation` and `read_part_status`.
- **It's running or starting, or the part is online** (then it runs on the learner's own computer): go to the wait. On a machine from Viam 110 whose start you just moved, once every resource is ready, the learner also resets the world, so the robot moves to its new start: on this machine's **CONTROL** tab, on the `sim-world` card, `{"command": "reset"}`. Ask with `confirm_and_continue`, message: "On this machine's CONTROL tab, send reset from the sim-world card." Action: "I reset the world".
- **It isn't running, Ask** with `ask_user_question`: "Where do you want to run the simulation? In Viam's cloud, it's billed to your organization while it runs. Make sure to claim the course's promo code from page 1." Options exactly: **Start it in Viam's cloud**, **On my own computer**, **Not now**.
  - **Start it in Viam's cloud:** call `start_simulation`, alone in its response. If you have no such tool, or it says simulations aren't enabled: `troubleshooting.md`, "The simulation doesn't start".
  - **On my own computer:** it has to be a Mac with Apple silicon, or Linux. On a new machine, they follow the setup instructions on this machine's page to install and start `viam-server`; on a machine that already ran there, they start `viam-server` again. They keep that terminal open while they work. Ask with `confirm_and_continue`, message: "Start viam-server on your computer with the setup instructions on this machine's page, and keep that terminal open. Then come back here." Action: "viam-server is running".
  - **Not now:** stop here, and say that this page's link on the course page brings them back to this point.
- **Wait:** the machine is online within a minute or so, and takes 2 to 10 minutes to install everything. On a new machine, `tracer` shows an error for now, and `odometry`, `lidar`, `slam` and `nav` may wait for it. Don't wait for all of it: go on with step 3 meanwhile. Step 5 does the real check.
- **User**, on a new machine, while it installs: say once that this chat is saved and can be reopened from the conversation history on this machine's page. Then: if they haven't taken Viam 110, they open **What you need to know about SLAM** on the course page. It explains odometry, a LIDAR scan, the map, localizing and a pose, which the rest of the course uses. Ask with `confirm_and_continue`, message: "While the simulation installs, switch to the course page and read What you need to know about SLAM. If you took Viam 110, you can skip it. Then come back here." Action: "I'm ready to go on".

## Step 3: Connect the course's terminal to the machine

- **User:** if you haven't yet, say once that this chat is saved and can be reopened from the conversation history here. Then: the course's terminal needs the machine's address and its default API key, both on this machine's **CONNECT** tab. The default key already exists; there's no need to create one. A learner from Viam 110 does this again, because each course has its own terminal and files. On the course page, under **Connect your code to the machine**, they click the block that opens `~/.slam-nav/env` in the course's editor, paste each value right after its `=`, and save the file:
  - `SLAM_NAV_ADDRESS`: the machine's address.
  - `SLAM_NAV_API_KEY_ID`: the default key's ID.
  - `SLAM_NAV_API_KEY`: the default key itself.

  Tell the learner not to paste the key in this chat.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, open ~/.slam-nav/env in its editor, paste the address and API key from this machine's CONNECT tab, and save the file. Then come back here." Action: "I saved the address and the API key in the file". Step 5 shows whether the file is right.

## Step 4: Add the robot's 3D models

Skip this step if `agilex-tracer` is already in the config's `packages`.

- **Do:** call `read_machine_metadata`, and take `organization.id` and the organization's name.
- **Teach:** the robot is a model of AgileX's Tracer, a mobile base with two driven wheels, with a mast and a tray added for this course. AgileX publishes its 3D models in a repository with no license file, so the learner fetches them and uploads them to their own organization as a private file item: a versioned set of files that the organization's machines can load.
- **User**, in the course's terminal. First sign in to the Viam CLI: open the link it prints, and sign in.

```sh
viam login
```

  Then build the files and upload them:

```sh
cd ~/exercises
get_tracer.sh --upload ~/tracer
```

  If they have more than one organization, the script asks which one the machine is in: give them its name. It shows what license each source has, if any, and asks before it clones them. The answer is the learner's to give; don't recommend one. If they answer no, nothing is cloned, and the robot can't load: say so and stop.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run viam login, then get_tracer.sh --upload ~/tracer, in its terminal. Then come back here." One field: "Paste the last line it printed".
- **Check:** `Uploaded agilex-tracer 0.1.0 to` this machine's organization.
- **Fix:** `troubleshooting.md`, "get_tracer.sh and the upload".
- **Do:** add the file item `agilex-tracer` (`config.md`, "File item"). Name it.
- **If your tool can't add it:** the learner does, in the course's terminal, with `course-tools add-file`. Ask with `ask_user_question`, question: "Switch to the course page and run course-tools add-file in its terminal. Then come back here." One field: "Paste what it printed". It prints `Added the file item agilex-tracer 0.1.0`, or that the machine already has it.
- **Check:** `read_machine_config` shows `agilex-tracer` in `packages`, with this machine's organization id, `type` `archive` and version `0.1.0`.

## Step 5: Check the robot

- **Do:** wait until every component and service is `ready`: `read_part_status`, and once it's online, `read_machine_status`. Don't poll in a loop: read at most four times in a turn, then ask the learner with `confirm_and_continue`, message: "Wait about two minutes, then continue." Action: "I waited".
- **Fix:** a resource is `unhealthy` → `read_machine_logs` with its name, then `troubleshooting.md`. For `tracer`, "`tracer` isn't ready".
- **User:** then, in the course's terminal:

```sh
course-tools status
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste what it printed".
- **Check:** the `robot:` line is within a few millimeters of (0, 0) m, heading 0°: at the charging dock, facing east.
- **Teach:** that line is the **ground truth**, where the robot really is. A real robot only has an estimate of it; a simulation knows. `course-tools` also checks each exercise, and plays the people in the office.
- **Fix:** it can't connect → `troubleshooting.md`, "course-tools". The robot is at (5, 0): a machine from Viam 110 whose world wasn't reset after its start moved: do the reset in step 2, and run it again.
- **User:** on this machine's **CONTROL** tab, open the `overview-cam` card: the office from above, with the Tracer at the charging dock. Ask with `confirm_and_continue`, message: "On this machine's CONTROL tab, open the overview-cam card." Action: "I see the office and the robot at its dock".

Then follow "End the page" in the skill.
