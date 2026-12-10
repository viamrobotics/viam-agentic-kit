# Troubleshooting

Match what the learner sees or what `read_machine_logs` says. If nothing matches, report what you see and point to the course page's "What can go wrong". Don't guess a cause.

## The simulation isn't running

Config, fragments and packages survive a stop; desk-4 and anything else added to the map since doesn't. Ask before starting it: it's billed. Call `start_simulation` alone in its response, then wait until every resource is ready: `read_part_status`, then `read_machine_status`, at most four reads in a turn. If there's no `start_simulation` tool, or simulations aren't enabled: **Restart sim** on the machine's page. Afterwards the robot is at the charging dock: page 3's steps localize it again.

## course-tools

| It prints | Meaning | Fix |
| --- | --- | --- |
| `set SLAM_NAV_ADDRESS, ...` | The connection details aren't saved | Page 2's steps, on the course page |
| `can't reach the machine` | The simulation isn't running, or the address or key is wrong | `read_part_status`; start the simulation (ask first), then check the address and key against the CONNECT tab |
| `the machine has no 'tracer' yet` (or another name) | That resource isn't configured or ready | `read_machine_status` for it |
| `the robot is still moving` | A check read a moving robot | Wait until the move ends, and run it again |
| `command not found` | The course's terminal isn't set up | Tell the learner to report it to the course team |

## The course's scripts

| It prints | Fix |
| --- | --- |
| `No such file or directory` | They're not in the course files' folder. The course page says where it is |
| `can't reach the machine`, or a connection error | As for `course-tools`: the same connection details |
| `context canceled` partway through a move | nav-stack-ui was open. Close it, and run the step again  |
| An error naming `go_to`, `dock` or `mission` | The learner's part of the starter. Read the traceback with them; give one hint at a time (rule 9) |

## SLAM's heading is 90° off

**See:** after `tracer`'s frame changed (page 3, coming from Viam 110), check 4 fails with the position right and the heading about 90° off. `read_machine_logs` with filter `mount` may show "framesystem mount resolve failed; using config mounts".
**Cause:** `slam` read the LIDAR's mount while `tracer` was rebuilding, and fell back to 0°.
**Fix:** rebuild `slam` alone: a saved change to its own attributes does it. The course's walk set `map_when_still` to `false` with `update_config_item`. Name the change, `suggest_save`, wait until `slam` is ready, then have the learner send their estimate again and spin 10° and back.

## Localizing

- **The pose hasn't changed after `set_initial_pose`:** SLAM matches no scans while the robot is still. Spin 10° and back.
- **"global_localize requires SLAM mode localizing":** `slam` is still reconfiguring after the switch to localizing. Wait until it's ready.
- **`global_localize` answers `matched_rejected`:** run it with `full_map` true and `max_apply_ray_mae_m` 1.0 (`config.md`).
- **After a simulation restart:** the robot is back at its start, while SLAM may keep an old estimate. Localize again as on page 3 before checking. desk-4 is gone too: `python go_to.py add desk-4 5.3 3.2`.

## Locations

- **desk-4 at the wrong place:** on the `nav` card, `{"command": "remove_location", "name": "desk-4"}`, then `python go_to.py add desk-4 <x> <y>` again with the floor plan's coordinates.
- **A goal never ends:** the location is too close to a wall, and nav keeps trying. Ctrl+C in the terminal; on the `nav` card, `{"command": "list_locations"}` shows where it is.
- **`go_to` returns succeeded, but check 5 fails:** SLAM's estimate is off. Run check 4; if it fails, localize again as on page 3.

## Zones

- **No path at all:** a zone closes an aisle. `list_zones`, and compare with `config.md`'s two zones.
- **The zones check fails after adding them back:** a point was typed wrong. `delete_zone` that zone, and send its `add_zone` from `config.md` again.
- **A preview right after a clearance change fails or is dropped:** `nav` was restarting. Wait until it's ready.

## The obstacle

- **`obstacle.1` says the chair is still in the meeting room:** `set_prop_pose` didn't land; send it again. The prop's name needs the `office/` prefix.
- **`obstacle.1` says the chair moved:** the robot pushed it, or the world was reset. Put it back with `set_prop_pose`, `python go_to.py charging-dock`, and send the robot again.
- **The robot turns round and round near the desks:** it deadlocked; Ctrl+C, drive it back to the dock, and check the chair is at (2.0, 0), not between the desk rows.

## Docking

- **`get_poses` fails in the learner's code:** in Python it needs `body_names=[]`.
- **A move is refused:** MoveStraight takes whole millimetres; round the distance. A refused move doesn't stop the next one.
- **Over the limit, close in:** don't repeat the three moves. Read the tag again, Spin by minus its angle to square up, and MoveStraight the forward distance less 111 mm. More than about 30 mm to one side: back out 500 mm, read again, and redo the three moves.
- **The robot stalls near the kitchen:** it came in from too far off; `python go_to.py coffee-station` again.

## The mission

- **Navigation from the station never starts:** the robot hasn't undocked. Undock is MoveStraight -700 mm at 150 mm/s, before the drive to the desk.
- **`handoff` refuses:** the robot is moving, more than 0.25 m from the desk, or the cup isn't on the tray. It says which.
- **The robot is lost partway:** localize again as on page 3, then run the order again.
- **`load_order` fails:** the robot isn't docked within its limits, or the cup isn't on the counter. `course-tools order` puts it back.
