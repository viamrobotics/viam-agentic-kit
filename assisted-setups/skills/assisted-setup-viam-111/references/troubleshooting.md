# Troubleshooting

Match what the learner sees or what `read_machine_logs` says. If nothing matches, report what you see and point to the course page's "What can go wrong". Don't guess a cause.

## A fragment can't be found

**See:** an error about a fragment, or `resolvedFragments` has no contents for one of the three ids.
**Cause:** this account can't read the fragment, or it is on a different Viam environment.
**Fix:** nothing to change on the machine. Say which id failed and that the course team has to make it available. Don't add another fragment or build the office by hand.

## The simulation doesn't start

- **There's no `start_simulation` tool, or it says simulations aren't enabled:** the learner can look for **Simulate** on the machine's **Set up your machine** banner, then **Start simulation**. The banner is there only before the first start; afterwards the button is **Restart sim** on the machine's page. If they see neither, simulations aren't enabled for their organization: say so. They can run it on their own computer instead.
- **The learner chose Not now, or said no in the chat:** don't propose it again unless they ask.
- **It is still starting after a few minutes:** it can take up to an hour when many start at once, and Viam emails the person who started it once it is up. Offer to check again when they come back.
- **On their own computer, a module has no build for it:** the simulation modules build for a Mac with Apple silicon and for Linux. On another computer, they run it in Viam's cloud.

## The machine is online but resources aren't ready

**Cause:** modules are still installing. A fresh simulation can take about 10 minutes.
**Fix:** wait, then read `read_machine_status` again. Only if a resource is `unhealthy`, read its logs. If `tray-tag-tracker` or `slots-detector` fails with "Failed to create virtualenv", check that the AprilTag module is 0.3.1 or newer.

## The simulation isn't running

Config, fragments and packages survive a stop; desk-4 and other changes to the map may not. Ask before starting it: it's billed. Call `start_simulation` alone in its response, then wait until every resource is ready: `read_part_status`, then `read_machine_status`, at most four reads in a turn. If there's no `start_simulation` tool, or simulations aren't enabled: **Restart sim** on the machine's page. Afterwards the robot is at the charging dock: page 3's steps localize it again.

## course-tools

| It prints | Meaning | Fix |
| --- | --- | --- |
| `set SLAM_NAV_ADDRESS, ...` | A value is missing from `~/.slam-nav/env`, or the file isn't saved | Page 2, step 3. Each course has its own terminal, so a Viam 110 learner does this again |
| `can't reach the machine` | The simulation isn't running, or the address or key is wrong | `read_part_status`; start the simulation (ask first), then have the learner check `~/.slam-nav/env` against the CONNECT tab: the address, the key's ID and the key, each on its own line |
| `the machine has no 'tracer' yet` (or another name) | That resource isn't configured or ready | `read_machine_status` for it. For `tracer`, see "`tracer` isn't ready" |
| `the robot is still moving` | A check read a moving robot | Wait until the move ends, and run it again |
| `command not found` | The course's terminal isn't set up | Tell the learner to report it to the course team |

## The course's scripts

| It prints | Fix |
| --- | --- |
| `No such file or directory` | They're not in the course files' folder: `cd ~/exercises/course-files` |
| `NotImplementedError: write go_to`, `write dock` or `write mission` | The learner's part of the script isn't written yet, or the file isn't saved. It isn't a fault in the machine, and the robot hasn't moved |
| A warning that a coroutine was never awaited | An `await` is missing in front of a call, so that step was skipped |
| `can't reach the machine`, or a connection error | As for `course-tools`: the same connection details |
| `context canceled` partway through a move | nav-stack-ui was open. Close it, and run the step again |
| Another error naming `go_to`, `dock` or `mission` | The learner's part of the starter. Read the traceback with them; give one hint at a time (rule 9) |

## get_tracer.sh and the upload

| It prints | Fix |
| --- | --- |
| `the Viam CLI isn't signed in` | Run `viam login`, open the link it prints, and run the script again |
| `isn't empty; give a new folder` | Run it again with a new folder in place of `~/tracer` |
| `give a number from 1 to ...` | Run it again, and answer with the number of the machine's organization |
| `install git first`, `install uv first` or `install the Viam CLI first` | It's missing from the terminal; on the course's terminal, report it to the course team |
| `Nothing cloned.` | The learner answered no. It's their decision |

- **A permission error, or the wrong organization:** the script's last line names the organization it went to. It has to be this machine's. Run the script again with a new folder, and pick that organization.
- **That version already exists:** ask whether they built it with this course's script. If yes, use it: the files are already uploaded. If no, or they aren't sure, stop and tell them to report it to the course team: the script always uploads `0.1.0`.

## `tracer` isn't ready

**The config has no `agilex-tracer` in `packages`:** the robot's files aren't on the machine. Call `read_machine_metadata` for the machine's organization, and ask with `ask_user_question`: "Have you built and uploaded the robot's files, from page 2 of the course?" Options exactly: **Yes, they're uploaded**, **Not yet**.

- **Not yet:** on page 2, do step 4. On a later page, they do page 2 first: stop there.
- **Yes:** add the file item (`config.md`, "File item"). Name it.

**It's there, but can't be found or read:** the machine has to be in the organization the files were uploaded to. Compare the package's organization id with `organization.id`.

## Localizing

- **The pose hasn't changed after `set_initial_pose`:** the pose SLAM reports may not change until the robot moves. Drive 500 mm and back.
- **"global_localize requires SLAM mode localizing":** `slam` is still reconfiguring after the switch to localizing. Wait until it's ready.
- **`global_localize` answers `matched_rejected`:** run it with `full_map` true and `max_apply_ray_mae_m` 1.0 (`config.md`).
- **After a simulation restart:** the robot is back at its start, while SLAM may keep an old estimate. Localize again as on page 3 before checking. desk-4 may be gone too: `python go_to.py list` shows it. If it isn't there and they've done page 5, `python go_to.py add desk-4 5.3 3.2`.

## Locations

- **desk-4 at the wrong place:** on the `nav` card, `{"command": "remove_location", "name": "desk-4"}`, then `python go_to.py add desk-4 <x> <y>` again with the floor plan's coordinates.
- **The robot never arrives:** a location too close to a wall or a desk can't be reached, and `nav` can keep trying for several minutes. Ctrl+C in the terminal, then on the `nav` card send `{"command": "cancel"}`. `{"command": "list_locations"}` shows where the location is.
- **`go_to()` ends at once and the robot hasn't moved:** the state is `GOAL_STATE_UNSPECIFIED`: `nav` was still starting, and dropped the goal. Wait until it's ready, and send the robot again.
- **The goal succeeded, but the navigate check fails:** run `course-tools check-exercise localize`. If it fails, SLAM's estimate is off. `course-tools status` prints where the robot really is: the learner sends that pose to `slam` with `set_initial_pose`, with the heading in radians, drives 500 mm and back, and checks again.

## Zones

- **No path at all:** `clearance_m` is too large for the aisle, or a zone covers one. Check that the clearance is 0.2 or 0.4. `list_zones`, and compare with `config.md`'s two zones.
- **The zones check fails after adding them back:** a corner is wrong. The check prints a point over a desk that no zone covers, or a point in an aisle that a zone covers. `delete_zone` that zone, and send its `add_zone` from `config.md` again.
- **A preview right after a clearance change fails or is dropped:** `nav` was restarting. Wait until it's ready.

## The obstacle

- **`obstacle.1` says the chair is still in the meeting room:** `set_prop_pose` didn't land, so the robot drove with nothing in its way. `python go_to.py charging-dock`, send `set_prop_pose` again (the prop's name needs the `office/` prefix), check in the `overview-cam` card that the chair is in the aisle, and send the robot to desk-3 again. Moving the chair and only repeating the check would pass without the exercise.
- **`obstacle.1` says the chair moved:** the robot pushed it, or the world was reset. `python go_to.py charging-dock`, put the chair at (2.0, 0) again with `set_prop_pose`, and send the robot to desk-3 again.
- **The robot turns back and forth and doesn't get past:** Ctrl+C, then `{"command": "cancel"}` on the `nav` card. Check that the chair is at (2.0, 0), not between the rows of desks, where there's less room. Then `python go_to.py charging-dock`, and try again.

## Docking

- **`get_poses` fails in the learner's code:** in Python it needs `body_names=[]`.
- **A move is refused:** MoveStraight takes whole millimeters; round the distance. A refused move doesn't stop the next one.
- **The dock line fails:** run `python dock.py read`. On the `tracer` card, **Spin** by minus the angle, so the robot faces the station squarely. Run `python dock.py read` again. If the tag is within 30 mm of straight ahead, **MoveStraight** the distance ahead in millimeters, less 111. If it's more than 30 mm to one side, **MoveStraight** -500 mm, then run `python dock.py` again.
- **The robot turns the wrong way, or ends up beside the tag:** check the signs in `dock()`, and that a is in radians inside `math.cos` and `math.sin`. To try again, **MoveStraight** -500 mm, and run `python dock.py`.
- **The robot stalls near the kitchen:** it came in from too far off; `python go_to.py coffee-station` again.

## The mission

- **A stage fails, and the mission carries on:** its result isn't checked. Every stage needs its own `if not ...: return False`.
- **`to the desk` fails on a normal order:** `nav` can't plan while the robot is docked. Undocking has to come after loading and before the drive. For desk-4, the location may be gone after a restart: see "Localizing".
- **`dock` fails:** the robot was more than 30 mm off after their `dock()`. **MoveStraight** -700 mm on the `tracer` card, and run the mission again.
- **`hand off` fails:** the robot is moving, more than 0.25 m from the desk, or the cup isn't on the tray. It says which.
- **The robot is lost partway:** they reset the world with `{"command": "reset"}` on the `sim-world` card, which puts the robot at the charging dock, localize again as on page 3, then run the mission again.
- **`load_order` fails:** the robot isn't docked within its limits, or the cup isn't on the counter. `course-tools order` puts it back.
