# Page 2: Start the simulated office

**Starts with:** nothing. A new machine, or one with only some of this page done.

Seven steps. Values are in `config.md`. The simulation can run in Viam's cloud (Simulate) or on the learner's own computer; this guide covers Simulate. If the learner chose their own computer, add the fragments, then point them to the course page to start viam-server, and pick up again at step 4.

## Step 1: Add the two fragments

- **Do:** `add_config_item` for each fragment that isn't imported yet. Then `read_current_config_errors_and_warnings`.
- **Teach:** one fragment brings the office, the other the coffee station. A fragment is a ready-made piece of config that many machines can share.
- **Check:** `read_current_config` shows both ids, and `resolvedFragments` has contents for both.
- **Fix:** no contents, or an error about a fragment → `troubleshooting.md`, "A fragment can't be found".

## Step 2: Save

- **Do:** name the two fragments, then `suggest_save`, alone in its response. The part isn't online yet, so the result may say it isn't connected. That's expected; go by whether the save landed.

## Step 3: Start the simulation and wait

- **Do:** call `read_simulation`. If one is starting or running, go to the wait.
- **Ask** with `ask_user_question`: "Start the simulation now? It's billed to your organization while it runs. Make sure to claim the course's promo code from page 1." Options exactly: **Start it**, **Not now**.
- **Start it:** call `start_simulation`, alone in its response. The learner approves it in the chat. **Not now:** stop here and say the launch link brings them back to this point.
- **If you have no `start_simulation` tool, or it says simulations aren't enabled:** the learner can look for **Simulate** on the machine's "Set up your machine" banner, then **Start simulation**. That banner is there only before the first start; afterwards the button is **Restart sim** on the machine's page. If they see neither, simulations aren't enabled for their organization: say so and stop.
- **Wait:** it usually takes 2 to 10 minutes until every resource is ready. The machine can show online within a minute, while modules are still installing. Check `read_part_status`; once it is online, `read_machine_status`. Don't poll in a loop: read at most four times in a turn, then ask the learner with `confirm_and_continue` to wait two minutes: "Wait about two minutes, then continue".
- **Teach**, while waiting, in one sentence: ground truth is where the robot really is. A real robot only has an estimate of it; in a simulation it can be read. Then step 4.
- **Check:** every component and service from the two fragments is `ready`.
- **Fix:** a resource is `unhealthy` → `read_machine_logs` with its name, then `troubleshooting.md`.

## Step 4: Write down a guess, while it starts

- **User:** while the simulation starts, the learner reads the course page's section on odometry (how wheel turns add up to a position), then writes down a guess: after the robot drives 1 m, how far off will odometry be? Tell them to keep the guess somewhere of their own as well: page 3 compares it with what they measure, in a new chat.
- **Ask** with `ask_user_question`, question: "Switch to the course page and read about odometry while the simulation starts. Then come back here with your guess." One field: "After a 1 m drive, how far off will odometry be?"
- **Check:** any answer passes; it's a guess. Don't say whether it's close.
- Then go back to the wait in step 3 until every resource is ready.

## Step 5: Save the connection details for course-tools

- **User:** say once that the chat is saved and can be reopened from the conversation history here. Then: `course-tools` needs the machine's address and its default API key. Both are on this machine's **CONNECT** tab. The default key already exists; there's no need to create one. The course's terminal reads them from `~/.slam-nav/env`. Give them this to run there, with the three values from the CONNECT tab in place of the `<…>` parts. It creates the folder and writes the file in one go:

```sh
mkdir -p ~/.slam-nav
cat > ~/.slam-nav/env <<'EOF'
SLAM_NAV_ADDRESS=<the machine's address>
SLAM_NAV_API_KEY_ID=<the key's ID>
SLAM_NAV_API_KEY=<the key>
EOF
```

  Tell the learner not to paste the key in this chat. Step 7 shows whether the file is right.
- **Check:** `confirm_and_continue`, message: "Switch to the course page and run the command above in its terminal, with the address and API key from this machine's CONNECT tab. Then come back here." Action: "I saved the address and the API key in the course's terminal". Step 7 proves it.

## Step 6: Look at the office

- **User:** tell them to open the machine's **CONTROL** tab and open the `overview-cam` card: it shows the whole office from above the south wall. Then `confirm_and_continue`, message: "On this machine's CONTROL tab, open the overview-cam card." Action: "I see the office in overview-cam".
- **Fix:** no image → `read_machine_status` for `overview-cam`, then `read_machine_logs` with its name.
- If they ask about the cup on the floor: a fresh simulation can start that way. Nothing in this course needs it.

## Step 7: Run the check

- **User**, in the course's terminal:

```sh
course-tools status
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run course-tools status in its terminal. Then come back here." One field: "Paste what course-tools status printed".
- **Check:** it says `the machine has no 'tracer' yet`. That is the right answer on this page: it connected, and the robot comes on page 3. It exits with an error for the same reason; that's fine. If the config already has `tracer`, it prints a `robot:` line instead, which also passes. Then they open the `overview-cam` card again if they closed it: the checkpoint is both.
- **Fix:** anything else → `troubleshooting.md`, "course-tools".

Then follow "End the page" in the skill.
