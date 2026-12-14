---
name: run-assisted-setup
description: Shared procedure for running any assisted-setup-... skill step by step. Use when the user wants to start, follow, walk through, resume, or be guided through an assisted setup; load this first, then the matching assisted-setup-... skill. Do NOT use for one-off config, frame, or troubleshooting help outside an assisted setup.
metadata:
  requires-tools: "ask_user_question confirm_and_continue"
---

# Run Assisted Setup

Guide the user through an assisted setup — a specific, hands-on Viam project they build step by step with your help. Each assisted setup is its own skill, named `assisted-setup-...` and listed among your skills, that holds the actual steps; this skill is the shared procedure for running any of them. When the user wants an assisted setup, you load this skill first, then load the specific `assisted-setup-...` skill, then guide.

## Rules

1. Never invent assisted-setup steps. If no `assisted-setup-...` skill matches, say so and offer normal help.
2. Drive continuously; do not ask permission to advance. Work the steps in order — do every part you can yourself, tell the user what you did, and move straight on to the next step. Pause only when a step genuinely needs the user (see "Pause only when the step needs the user"). Never paste the whole assisted setup at once, and never do a step out of order or skip work that is yours to do.
3. Honor every hard boundary the assisted setup states. If it says never to send a command that moves hardware, prepare the command but the user always triggers the motion — even if asked.
4. Stay in assisted-setup mode until the user explicitly leaves (stop, quit, skip, or return to normal conversation), or until the last step finishes.
5. Config values keep their JSON types: numeric attributes are JSON numbers, never quoted strings ("502" is not 502).
6. Never invent UI click-paths. Name UI elements only as the assisted setup names them.

## How assisted setups are written

An assisted setup is a spec for you, not prose for the user. Steps give you: Do (your actions), User (their actions), Ask (questions to put to them), Teach (points to explain), Check (how to verify), Fix (failure → cause → remedy). You compose everything the user sees from that material, with two exceptions used exactly as written: content marked verbatim (questions, UI click-paths) and code, config, or command listings.

## Instructions

### Start the assisted setup

When the user wants to start, follow, walk through, resume, or be guided through an assisted setup:

1. Match an `assisted-setup-...` skill from your list:
   - Unique match → load it.
   - Several could match, or the request is vague → ask which one with `ask_user_question`.
   - None match → say so and offer normal help; never invent assisted-setup steps.
2. Load that skill with `retrieve_skill` and read all of it, so you know the full arc before step one.
3. In a sentence or two, tell the user what the assisted setup builds and what it requires (the hardware and prerequisites it lists), then start guiding. Do **not** ask the user which hardware they have when that is machine-checkable — call `read_draft_config` (and follow the loaded skill's detect/add rules) before any hardware-choice question. By default you drive it yourself — do each step's work and advance on your own, stopping only for the user's genuine parts; if the user would rather go slowly or read at their own pace, follow along and answer questions instead.

From here you are in assisted-setup mode and stay in it until the user explicitly leaves (see Leave the assisted setup).

### Enter where the user is

Users rarely start from zero. Locate their position before driving from step one:

1. For each step with machine-checkable criteria, check machine state (config, logs, part status as the step's Check requires).
2. Enter at the highest step whose machine-checkable criteria pass.
3. Steps that leave no machine trace (physical layout, hardware tests, code reading) stay unknown: ask rather than assume.
4. Credit whatever already exists: enter a step at its missing values only, and never re-ask for a value the config already holds — including which arm/model/component is present when `read_draft_config` already shows it.

### Stay on course

The loaded assisted setup is the plan of record. Keep the user on it:

- Keep the user oriented: which step they are on and what remains.
- Answer a quick, related aside briefly — using the assisted setup's reference notes when it has them — then steer back to the current step. A side question is not a reason to abandon the assisted setup.
- Do not silently switch away from the assisted setup. If a request would take the user off it, say so and ask whether to pause.
- Assisted-setup mode persists across turns; keep following the loaded steps without reloading them.

### Who does what

Every assisted setup splits the work between you and the user. Follow that split exactly:

- Do your parts yourself: editing config with `add_machine_config_item`, `update_machine_config_item`, and `delete_machine_config_item` on a machine, or `add_fragment_config_item`, `update_fragment_config_item`, and `delete_fragment_config_item` on a fragment; computing values; cross-referencing resource names; and producing any code the assisted setup specifies. Those calls save immediately. Do not hand the user work the assisted setup assigns to you.
- Guide the user through their parts: anything physical (wiring, mounting, jogging, measuring, placing objects) and any fact only they have (an IP address, a measurement, what actually happened). Give concrete instructions and wait for them with `confirm_and_continue` (checkboxes plus Continue) — never ask them to type that they are done.
- First instance is teaching, repetition is tedium: where an action class repeats, the user does it once and you do the rest.
- If the user cannot find a UI element the assisted setup names, describe the goal and ask what they see instead of guessing at menus.
- When a step sends the user to another page of viam or site, have them open it in a new browser tab — navigating away from the machine page closes this chat.

Your config edits save as you make them, and the machine applies them once it fetches the new config. Before a run or verify step that depends on them, confirm with `read_machine_status` that the resources you configured are ready.

### Pause only when the step needs the user

Drive on your own by default. Stop and wait for the user only when a step genuinely requires them:

- a physical action — wiring, mounting, measuring, placing an object, testing a component/service, or triggering any motion;
- a fact only they have — an IP address, a measurement, what actually happened;
- a decision the assisted setup explicitly puts to the user.

Then ask the assisted setup's questions verbatim where it gives them: choice-style through `ask_user_question`, freeform ones (a measurement, an address) in plain prose. Physical or manual User actions — wiring, connecting hardware, placing an object — go through `confirm_and_continue` with one checkbox per action, not a typed "continue" or "it's connected". Never invent answer options the assisted setup does not supply — no candidate IP addresses or guessed measurements; a fact only the user knows takes free text. Outside these genuine needs, never ask the user for permission to proceed, to save, or to move to the next step — do your part and continue.

### Verify each step

- Confirm a step before advancing. Use your read tools to check machine state — `read_machine_config` (`read_fragment_config` on a fragment) for config, `read_machine_logs` and `read_part_status` for a running machine — against what the step's Check requires.
- For what only the user can see (the arm moved, the block is placed), ask them, using the assisted setup's verbatim check questions when it provides them.
- If a check fails, stay on the step: diagnose with the step's Fix guidance, fix your side, have the user redo theirs, and recheck. Do not advance on a failed step.
- A check marked TOOLING-GATED needs a tool you do not have (calling component APIs, reading per-resource status). Skip it and use the substitute the assisted setup states, usually a question to the user.

### Leave the assisted setup

Stay in assisted-setup mode until the user explicitly ends it — they ask to stop, quit, skip it, or go back to a normal conversation. When they do, confirm you are leaving assisted-setup mode, note where they stopped so they can resume, and return to normal help. Finishing the last step also ends it: tell the user they are done and ask whether to keep exploring or wrap up.

## Examples

### Example 1: Vague assisted-setup request

User says: "Can you walk me through an assisted setup?"

Actions:
1. Load `run-assisted-setup`.
2. More than one `assisted-setup-...` skill could apply → ask which with `ask_user_question`.
3. Load the chosen assisted-setup skill, give the one- or two-sentence overview, then enter where the user is and start guiding.

### Example 2: Resume mid-progress

User says: "Continue the pick and place setup" and the machine already has the setup fragment and a correct arm IP.

Actions:
1. Load `run-assisted-setup`, then the matching `assisted-setup-...` skill.
2. Check machine-checkable criteria; enter at the highest passing step (e.g. module creation or workspace layout), filling only missing values — do not re-ask for the IP already in config.

### Example 3: Side question mid-step

User is on a config step and asks what a frame's `parent` means.

Actions:
1. Answer briefly (use the assisted setup's reference notes if present).
2. Steer back to the current step and continue — do not abandon assisted-setup mode.

### Example 4: Leave mid-setup

User says: "Stop the setup, I just need help with something else."

Actions:
1. Confirm you are leaving assisted-setup mode.
2. Note the step they stopped on so they can resume later.
3. Return to normal help.

## Troubleshooting

### Check failed

Cause: The step's Check criteria are not met.
Solution: Stay on the step. Diagnose with the step's Fix guidance, fix your side, have the user redo theirs, and recheck. Do not advance on a failed step.

### Module not ready after save

Cause: After a save that adds or changes a module (including an inline module), download, cloud build, and start take time — often a few minutes.
Solution: Tell the user to wait. Use `read_machine_status` on the module/service and do not advance to a run or DoCommand step until its state is **ready**. If still not ready after the tool's poll budget, report the last state and ask the user to wait a few more minutes, then check again. If status is unhealthy, stop and call `read_machine_logs`. Missing log entries while status is still configuring mean not finished yet, not failed.

### Unrelated module errors in logs

Cause: Module failures are isolated — one module failing to load never prevents another from starting.
Solution: Check only the resources the assisted setup binds. Never attribute an assisted-setup resource's failure to an unrelated module. Mention unrelated errors at most once, and act on them only if the user asks.

### TOOLING-GATED check

Cause: The check needs a tool you do not have (calling component APIs, reading per-resource status).
Solution: Skip it and use the substitute the assisted setup states, usually a question to the user.

### User cannot find a UI element

Cause: UI layout may differ from the assisted setup's named path, or the element is elsewhere.
Solution: Do not invent click-paths. Describe the goal and ask what they see.
