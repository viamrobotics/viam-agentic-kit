# Page 2: Start the simulated office

**Starts with:** nothing. A new machine, or one with only some of this page done.

Six steps. Values are in `config.md`. The simulation can run in Viam's cloud or on the learner's own computer; step 2 asks which.

## Step 1: Add the two fragments

- **Do:** `add_machine_config_item` for each fragment that isn't imported yet. Then `read_draft_config_errors_and_warnings`.
- **Teach:** one fragment brings the office, the other the coffee station. A fragment is a ready-made piece of config that many machines can share.
- **Check:** `read_machine_config` shows both ids, so they're saved, and `read_draft_config`'s `resolvedFragments` has contents for both.
- **Fix:** no contents, or an error about a fragment → `troubleshooting.md`, "A fragment can't be found".

## Step 2: Start the simulation and wait

- **Do:** call `read_simulation` and `read_part_status`. If a simulation is starting or running, or the part is online (then it runs on the learner's own computer), go to the wait.
- **Ask** with `ask_user_question`: "Where do you want to run the simulation? In Viam's cloud, it's billed to your organization while it runs. Make sure to claim the course's promo code from page 1." Options exactly: **Start it in Viam's cloud**, **On my own computer**, **Not now**.
- **Start it in Viam's cloud:** call `start_simulation`, alone in its response. **On my own computer:** it has to be a Mac with Apple silicon, or Linux. They follow the setup instructions on this machine's page to install and start `viam-server`, and keep that terminal open while they work. Ask with `confirm_and_continue`, message: "Start viam-server on your computer with the setup instructions on this machine's page, and keep that terminal open. Then come back here." Action: "viam-server is running". **Not now:** stop here and say the launch link brings them back to this point.
- **If you have no `start_simulation` tool, or it says simulations aren't enabled:** the learner can look for **Simulate** on the machine's "Set up your machine" banner, then **Start simulation**. That banner is there only before the first start; afterwards the button is **Restart sim** on the machine's page. If they see neither, simulations aren't enabled for their organization: say so and stop.
- **Wait:** it usually takes 2 to 10 minutes until every resource is ready. The machine can show online within a minute, while modules are still installing. Check `read_part_status`; once it is online, `read_machine_status`. Don't poll in a loop: read at most four times in a turn, then ask the learner with `confirm_and_continue` to wait two minutes: message: "Wait about two minutes, then continue." Action: "I waited".
- **Teach**, while waiting, in one sentence: ground truth is where the robot really is. A real robot only has an estimate of it; in a simulation it can be read. Then step 3.
- **Check:** every component and service from the two fragments is `ready`.
- **Fix:** a resource is `unhealthy` → `read_machine_logs` with its name, then `troubleshooting.md`.

## Step 3: Make a guess, while it starts

- **User:** while the simulation starts, the learner switches to the course page and reads its **Odometry** section: how wheel turns add up to a position. Under it, the page asks how far off odometry will be after the robot drives 1 m straight ahead. They type their guess in centimeters in the box there and click **Save**. The course keeps it, and shows it on page 3 next to what they measure.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, read its Odometry section, and save your guess in the box under it. Then come back here." Action: "I saved my guess on the course page".
- **Check:** nothing to check; it's a guess. Don't ask for it here. If they tell you, don't say whether it's close.
- Then go back to the wait in step 2 until every resource is ready.

## Step 4: Connect the course's terminal to the machine

- **User:** say once that the chat is saved and can be reopened from the conversation history here. Then: the course's terminal needs the machine's address and its default API key. Both are on this machine's **CONNECT** tab. The default key already exists; there's no need to create one. On the course page, under **Connect your code to the machine**, they click the block that opens `~/.slam-nav/env` in the course's editor. The file has three names, each followed by `=`. They paste each value right after its `=`, and save the file:
  - `SLAM_NAV_ADDRESS`: the machine's address.
  - `SLAM_NAV_API_KEY_ID`: the default key's ID.
  - `SLAM_NAV_API_KEY`: the default key itself.

  Tell the learner not to paste the key in this chat.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, open ~/.slam-nav/env in its editor, paste the address and API key from this machine's CONNECT tab, and save the file. Then come back here." Action: "I saved the address and the API key in the file". Step 6 shows whether the file is right.

## Step 5: Look at the office

- **User:** tell them to open the machine's **CONTROL** tab and open the `overview-cam` card: it shows the whole office from above the south wall. Then `confirm_and_continue`, message: "On this machine's CONTROL tab, open the overview-cam card." Action: "I see the office in overview-cam".
- **Fix:** no image → `read_machine_status` for `overview-cam`, then `read_machine_logs` with its name.
- If they ask about the cup on the floor: a fresh simulation can start that way. Nothing in this course needs it.

## Step 6: Run the check

- **User**, in the course's terminal:

```sh
course-tools status
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste what course-tools status printed".
- **Check:** it says `the machine has no 'tracer' yet`. That is the right answer on this page: it connected, and the robot comes on page 3. It exits with an error for the same reason; that's fine. If the config already has `tracer`, it prints a `robot:` line instead, which also passes. Then they open the `overview-cam` card again if they closed it: the checkpoint is both.
- **Fix:** anything else → `troubleshooting.md`, "course-tools".

Then follow "End the page" in the skill.
