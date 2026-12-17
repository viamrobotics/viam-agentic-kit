# Troubleshooting

Match what the learner sees or what `read_machine_logs` says. If nothing matches, report what you see and point to the course page's "What can go wrong". Don't guess a cause.

## A fragment can't be found

**See:** an error about a fragment, or `resolvedFragments` has no contents for one of the two ids.
**Cause:** this account can't read the fragment, or it is on a different Viam environment.
**Fix:** nothing to change on the machine. Say which id failed and that the course team has to make it available. Don't add another fragment or build the office by hand.

## The simulation doesn't start

- **The learner chose Not now, or said no in the chat:** don't propose it again unless they ask.
- **Simulations aren't enabled for this organization:** tell the learner; don't retry.
- **It is still starting after a few minutes:** it can take up to an hour when many start at once, and Viam emails the person who started it once it is up. Offer to check again when they come back.
- **It ended:** it stops after about an hour idle, and has stopped after about two hours in use. Don't promise the learner that it stops by itself. Config, fragments and packages survive. Files in `/tmp` on the simulated machine don't. Ask before starting it again: it's billed.

## The machine is online but resources aren't ready

**Cause:** modules are still installing. A fresh simulation can take about 10 minutes.
**Fix:** wait, then read `read_machine_status` again. Only if a resource is `unhealthy`, read its logs. nav-stack's first install, on page 9, also takes several minutes. If `tray-tag-tracker` or `slots-detector` fails with "Failed to create virtualenv", check that the AprilTag module is 0.3.1 or newer.

## course-tools

| It prints | Meaning | Fix |
| --- | --- | --- |
| `set SLAM_NAV_ADDRESS, ...` | The connection details aren't saved | Page 2, step 4 |
| `can't reach the machine` | The simulation isn't running, or the address or key is wrong | `read_part_status`; start the simulation (ask first), then check the address and key against the CONNECT tab |
| `the machine has no 'tracer' yet` (or another name) | Right on page 2. Later, that resource isn't configured or ready | `read_machine_status` for it |
| `the robot is still moving` | A check read a moving robot | Wait until the move ends, and run it again |
| `NotImplementedError` | The mujoco-sim module is older than 0.22.1 | `read_fragment_config` for the office fragment, and report the module's version. Don't override it |
| `command not found` | The course's terminal isn't set up | Tell the learner to report it to the course team. On page 3, offer `get_true_pose` (`config.md`) |

## get_tracer.sh

| It prints | Fix |
| --- | --- |
| `isn't empty; give a new folder` | Run it again with a new folder |
| `install git first` or `install uv first` | It's missing from the terminal; on the course's terminal, report it to the course team |
| `Nothing cloned.` | The learner answered no. It's their decision |

## The upload

- **Not logged in:** run `viam login`, then upload again.
- **A permission error, or the wrong organization:** compare the command's `--org-id` with the id you gave.
- **That version already exists:** ask whether they built it with this course's script. If yes, use it. If no, or they aren't sure, they upload again with a higher `--version`, and the package block uses that version.

## `tracer` isn't ready

Read `read_machine_logs` with filter `tracer`, then with filter `package`.

- **The package can't be found or read:** the machine is in a different organization from the package, or the version differs. Compare `packages` in the config with `organization.id` and the version they uploaded.
- **A file not found for `tracer.xml`:** `mjcf` must be exactly `${packages.archive.agilex-tracer}/tracer.xml`, and the package's `name` must be `agilex-tracer`. The `archive` in the placeholder is required.
- **The robot isn't at (0, 0) facing east:** check the frame against `config.md`. If the frame is right, the robot was driven: have them reset the world from the `sim-world` card. From page 12 on, the frame's translation starts it at (5, 0) on purpose.

## The robot doesn't stop at 1 m

Keyboard driving doesn't stop at a set distance. Use **MoveStraight**.

## Odometry

- **`odometry` isn't ready, or reports an unknown attribute:** the mujoco-sim module is older than 0.25.0, which the three error settings need. `read_fragment_config` for the office fragment, and report the module's version. Don't change it; tell the learner to report it to the course team.
- **`drift.py` shows odometry and the truth exactly equal:** the same cause: the settings had no effect.
- **The gap is far bigger than 1 cm after 1 m:** the robot wasn't reset, or `heading_drift_dps` was added. Compare `odometry`'s attributes with `config.md`.

## The course's scripts

| It prints | Fix |
| --- | --- |
| `No such file or directory` | They're not in the course files' folder. The course page says where it is |
| `can't reach the machine`, or a connection error | As for `course-tools`: the same connection details |
| `context canceled` partway through a move | nav-stack-ui was open. Close it, and run the step again (on page 9, reset and start a new map first) |
| An error naming `errors`, `reading` or `go_to` | The learner's part of the starter. Read the traceback with them; give one hint at a time (rule 9) |

## Mapping

- **A move is blocked, or the route stops partway:** reset the world, start a new map with `start_mapping`, and run the route again.
- **With loop closure off, SLAM ends metres off:** SLAM wrongly turned its heading partway round. Reset the world, start a new map, and run the route again.
- **`map-loop.1` fails:** `slam`'s loop closure isn't as the flag says. `--off` needs `builtin_loop_closure` `false`; `--on` needs it removed. Or `slam` isn't in mapping mode.
- **`map-loop` says the robot isn't at the loop's end:** the route didn't start at the dock facing east. Reset and run it again.
- **`map-loop.2` fails, just over:** SLAM's pose still moves a little after the robot stops. Run the check again with the number the script printed; if it's still over, the number is from the wrong line.

## SLAM's heading is 90° off

**See:** after `tracer`'s frame changed (page 12), check 4 fails with the position right and the heading about 90° off. `read_machine_logs` with filter `mount` may show "framesystem mount resolve failed; using config mounts".
**Cause:** `slam` read the LIDAR's mount while `tracer` was rebuilding, and fell back to 0°.
**Fix:** rebuild `slam` alone: a saved change to its own attributes does it. The course's walk set `map_when_still` to `false` with `update_machine_config_item`. Name the change, wait until `read_machine_status` shows `slam` is ready, then have the learner send their estimate again and spin 10° and back.

## Localizing

- **The pose hasn't changed after `set_initial_pose`:** SLAM matches no scans while the robot is still. Spin 10° and back.
- **"global_localize requires SLAM mode localizing":** `slam` is still reconfiguring after the switch to localizing. Wait until it's ready.
- **`global_localize` answers `matched_rejected`:** run it with `full_map` true and `max_apply_ray_mae_m` 1.0 (`config.md`).
- **After a simulation restart:** the robot is back at its start, while SLAM may keep an old estimate. Send an estimate again before checking.
