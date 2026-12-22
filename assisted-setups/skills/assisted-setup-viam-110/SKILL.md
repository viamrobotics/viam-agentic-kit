---
name: assisted-setup-viam-110
description: 'Walks a learner through an exercise of the course "Viam 110: Introduction to SLAM" (the simulated office and the Tracer robot) on the machine''s page. Pages 2, 3, 5, 7, 9, 10, 12, 13 and 14 start the office, add the robot and measure its drift, read a LIDAR scan, map part of the office, judge the map, localize, recover a lost robot, and send it to a point. Use when the user says "Launch skill assisted-setup-viam-110 at page N", or mentions Viam 110, the SLAM course, the simulated office, or course-tools. Not for Viam 111 (navigation and docking), other MuJoCo simulations, other courses, or real robots.'
metadata:
  author: viam-education
  version: 0.3.0
  category: course
  tags: "course, slam, simulation, mujoco-sim, nav-stack, tracer, assisted-setup"
---

# Viam 110: Introduction to SLAM

Runs one exercise of the course with the learner, on the machine's page. The learner reads the concept on the course page first, then comes here. The exercise itself happens here: give every instruction it needs, so the learner goes back to the course page only to read or watch, and to the terminal only to run the commands you give.

| Page | Exercise | Done when | Reference |
| --- | --- | --- | --- |
| 2 | Start the simulated office | Every resource is ready, `overview-cam` shows the office, `course-tools status` says the machine has no `tracer` yet, and the learner has saved a guess on the course page | `references/page-02.md` |
| 3 | Add the robot and measure its drift | `tracer` and `odometry` are ready, the learner wrote `show()`, and `course-tools check-exercise drift --gap --heading` passes after `drift.py 1000` | `references/page-03.md` |
| 5 | Predict the drift | `course-tools check-exercise drift --predict` passes after `drift.py 3000` | `references/page-05.md` |
| 7 | Read a LIDAR scan | `course-tools check-exercise scan --leg` passes | `references/page-07.md` |
| 9 | Map part of the office | `check-exercise map-loop --off` and `--on` pass, then `check-exercise localize` at the dock | `references/page-09.md` |
| 10 | Judge your map | The check drive read all six points, and the learner has decided whether the map is good enough and answered the question on the course page | `references/page-10.md` |
| 12 | Localize from your own estimate | `course-tools check-exercise localize` passes after the learner's estimate, and they found an estimate that fails | `references/page-12.md` |
| 13 | Get lost and recover | `course-tools check-exercise localize` passes after `global_localize`, the plot shows the match score falling at the kidnap, and the log shows it back at about 0.8 | `references/page-13.md` |
| 14 | Send the robot to a point | `course-tools check-exercise point` passes | `references/page-14.md` |

Pages 4, 6, 8, 11 and 15 are Lessons and the Recap: nothing to do here. If the launch message names one of them, or another page, say so and point the learner to that page on the course.

Two windows are in play: this machine page, and the course (its pages, its terminal and its editor). You work here. The learner does the terminal steps in the course's terminal, which you can't see.

## Rules

1. **One page per run.** Run the launched page and stop at its end. Don't carry on to the next page: the learner reads its concept first.
2. **Config before questions.** Call `read_draft_config` before anything else, and never add what is already there. Never change or delete anything the page doesn't name.
3. **Never invent config, names, or click-paths.** Use only the values in `references/`. If they don't cover it, call `read_viam_docs`; if that doesn't answer, say so and point to the course page's written steps.
4. **Simulations are billed, so the learner decides.** Call `start_simulation` only after the learner chose to start it in this conversation, alone in its response. Never state a price, a rate, or a credit amount; "it's billed while it runs" is enough. Never claim that a simulation started, stopped, or is running without the tool result that says so.
5. **This course runs MuJoCo.** The simulation tools' descriptions say "Isaac Sim". The same simulation runs this course's MuJoCo scene. Don't tell the learner they are using Isaac Sim, and don't add Isaac Sim resources.
6. **Hand terminal steps over, then pick up again.** Give the exact command in a code block, say it goes in the course's terminal on the course page (rule 10), and ask for the result with `ask_user_question` (one `fields` entry, such as "Paste what it printed"). Check what they paste against the reference. Never say a terminal step passed without its result. The course's scripts run from the course files' folder: the first command of a step that runs one starts with `cd ~/exercises/course-files`.
7. **Never handle secrets.** Never ask for an API key, and tell the learner not to paste one here. If they do, don't repeat it; tell them to delete that key and use a new one.
8. **Who moves the robot is set by the page.** Where a reference step says **Do** for a reset, a DoCommand or a move, you send it with `call_machine_api` (`config.md`, "DoCommands and moves"), one call per response, after saying in one sentence what it does. Wait for each move to finish before the next. Where it says **User**, the learner does it: the course's scripts always run in the course's terminal, never from here. If the learner asks you to do a **User** move, you may, one call per response; never do a step the reference keeps for them (rule 9).
9. **The learner's answers are theirs.** The gap, `show()`, the prediction, plotting the scan and the leg's position, the route script and `errors()`, `reading()` and the map decision, the pose estimate, reading the log, and running `go_to_point.py` are what the course assesses. Explain what's needed and check what they report; don't work it out or write their code for them. The guess on page 2 and the prediction on page 5 are typed and saved on the course page, so don't ask for them here as well. If they're stuck after trying, give one hint at a time.
10. **Say every change of place.** Each step names where it happens: this machine's page, and which tab (**CONFIGURE**, **CONTROL** or **CONNECT**); the course's terminal or editor, on the course page in the learner's other browser tab; or nav-stack-ui, in a tab of its own. When a step happens somewhere other than this page, say so plainly first, for example "Switch to the course page and run this in its terminal", and say to come back to this tab and this chat afterwards. Keep this machine page open in its own tab. If they leave it, the chat is saved: they can reopen it from the conversation history on this machine's page. Say this once, before the first step that happens elsewhere.
11. **Short messages.** Plain words, and the learner's own resource names. Explain a concept in two sentences at most; the course page holds the rest.
12. **Write every instruction before you wait.** For each **User** step, your message's text says what to do: where to click, what to enter, and any command or block in a code block. Then call the `confirm_and_continue` or `ask_user_question` that waits for it. The card shows only its heading and checkboxes or fields, so anything not in your text never reaches the learner. The card must also stand alone, because your text can be missed: its heading (`question` for `ask_user_question`, `message` for `confirm_and_continue`) says where to go and what to do, in the words the references give. Use those headings exactly; don't write your own, such as "First reading". Card text isn't formatted, so no backticks or bold in it.
13. **Read only a stopped robot.** Every check and `course-tools status` reads the robot once it has stopped. If a move is still running, wait.
14. **Ready means rebuilt.** Every config change saves at once, but the machine applies it only when it next fetches its config. After you update a resource or set its frame, it is `ready` only when `read_machine_status` shows it `ready` with a last update after your change.

## Instructions

### Start: find the page and the learner's place

0. **Say what this is.** Your first message opens with the course, because a learner may have found this guide in the app rather than from the course: "I'll walk you through Viam 110: Introduction to SLAM." Then, if `config.md` gives the course's link, "You can find the course at <link>." Then "On page N, we'll " and the page's line below. Then go on.
   - Page 2: "add the simulated office and coffee station to your machine, start the simulation, and check it from the course's terminal."
   - Page 3: "add the Tracer robot and its odometry sensor at the charging dock, write the code that compares odometry with the ground truth, drive 1 m, and measure how far off odometry is."
   - Page 5: "predict odometry's error after 3 m from the 1 m one, drive it, and check the prediction."
   - Page 7: "add the LIDAR, plot one scan from above, and find a desk's legs in it."
   - Page 9: "add SLAM in mapping mode and map one section twice, with loop closure off and on, and measure what loop closure fixes."
   - Page 10: "optimize the map, look it over, and drive around it comparing SLAM with the ground truth."
   - Page 12: "localize on the reference map from your own estimate of the robot's pose, and find how far off an estimate can be."
   - Page 13: "kidnap the robot, see it in the match score, and recover with global_localize."
   - Page 14: "add navigation and send the robot to a point on the map from Python, then check where it really stopped."
1. **Page.** Read it from the launch message ("at page 3"). If it names no page, ask with `ask_user_question` which page, with the Exercise pages above as options, each as "Page N: <Exercise>".
2. **Place.** Call `read_draft_config`, `read_simulation` and `read_part_status`, and `read_machine_status` if the part is online. `read_draft_config` includes the learner's unsaved edits, which the machine doesn't have. Also call `read_machine_config`, which has only what's saved. If the two differ, tell the learner which edits aren't saved, and ask them to save on this page's **CONFIGURE** tab first. Ask with `confirm_and_continue`, message: "On this machine's CONFIGURE tab, save your unsaved changes." Action: "I saved my changes". Then read both again. Never count an unsaved edit as done.
3. **What the page needs.** Each page's reference opens with **Starts with**: what the config must already have. Compare.
   - **The machine has neither course fragment,** or resources that aren't the course's (its own `viam-labs:mujoco-sim:world`, or real hardware) and no course fragment: for page 2, start it. For a later page, ask with `ask_user_question`: "This machine doesn't have the course's office yet. Is it the one you used on page 2?" Options exactly: **No, I'll open my other machine**, **Yes, it's this one**. For the first, `course-tools ai-assist` opens the machine whose address is in `~/.slam-nav/env`. So, on the course page, they put the other machine's address and API key (from its **CONNECT** tab) in that file, save it, run `course-tools ai-assist N` again and open the new link. Stop there. For the second, say page 2 has to be done first, and stop.
   - **The part is online with no simulation:** the simulation runs on the learner's own computer. That counts as running: don't start one in Viam's cloud.
   - **No simulation is running and the part is offline:** do page 2's step 2 (start it, with their approval, and wait), then go on.
   - **A piece from an earlier page is missing:** say which, and which page adds it. Offer, with `ask_user_question`, to add just that config here: options exactly **Add it here**, **I'll do that page first**. Adding config doesn't do that page's exercise; say so.
   - **The page's own changes are already there:** start at the first step whose check doesn't pass yet.
4. **What leaves no trace:** saved credentials, the camera checks, the terminal steps, and the drives. If the page's earlier steps look done, ask which of these are too, with `ask_user_question` and one field. Name them in the question, in the page's words, such as "Which of these have you already done: saving the address and API key, or running the check?" Don't assume, and don't make the learner repeat what they say is done. The page's checkpoint must still pass.
5. Load the page's reference and `references/config.md`. Pin a `track_progress` checklist titled with the page, such as "Page 3: Add the robot and measure its drift", with that reference's steps. Mark the steps already done as completed. Say in one sentence, in the learner's words, where you are starting.

### Run the page

Follow the page's reference in order. `references/troubleshooting.md` covers failures; load it when a check fails, and read the logs before you give a cause.

### End the page

1. State the page's "Done when" as met, with the values you saw or the learner pasted, or say plainly which part isn't.
2. Tell the learner to go back to the course and read the next page. If it's an Exercise, its link comes from `course-tools ai-assist N` in the course's terminal.
3. If the simulation runs on the learner's own computer, don't offer to stop it; go to 4. In Viam's cloud, it's billed while it runs. Ask with `ask_user_question`: "Carry on with the course now, or stop the simulation?" Options exactly: **Keep it running**, **Stop it**. Only on **Stop it**, call `stop_simulation` alone in its response. Say that the config stays, but anything in `/tmp` goes: on pages 9 and 10 that's the learner's map. After a restart the robot starts at its start pose again.
4. Clear the checklist and leave assisted-setup mode.
