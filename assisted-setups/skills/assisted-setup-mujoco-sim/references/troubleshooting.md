# MuJoCo troubleshooting

Checked against `viam-labs:mujoco-sim` 0.22.0 and https://docs.viam.com/simulate/mujoco/. Each entry: what the user sees, the cause, and the fix. Read the logs with `read_machine_logs` to match an entry; don't guess.

## Logs show warnings that say `got stderr` when the module first starts

**Cause:** the module's first-run script writes its Python install progress to stderr, and `viam-server` logs each line of a first-run script's stderr as a warning. This is normal.

**Fix:** none. Wait for the log line `first run script succeeded`; the world and the other components start after it.

## On Linux, the camera shows no image

**Cause:** the first-run script couldn't install `libegl1`, which cameras need to render. It installs it only when `viam-server` runs as root or the user has passwordless `sudo`. The logs show `libEGL.so.1 missing and no root or passwordless sudo; cameras will not render` or `libegl1 install failed; cameras will not render`.

**Fix:** the user installs it on the computer, then restarts `viam-server`:

```sh
sudo apt-get install -y libegl1
```

If the machine has a shell service, you can offer to run this with `run_shell_command` instead; it runs as soon as you call it, so ask first with `ask_user_question`.

## The camera returns an error saying it is not in the scene

**Cause:** a camera mounted on an arm (a wrist camera) waits for the arm. Until the arm is configured, the camera's methods fail.

**Fix:** check the arm for errors with `read_draft_config_errors_and_warnings` and `read_machine_logs` (filter on the arm's name). Fix the arm; the camera follows.

## A move fails with `arm '<name>' was closed (removed or reconfigured)`

**Cause:** a config edit rebuilt the arm mid-move. Any edit to an arm attribute sends the arm home; any edit to the world rebuilds every component that names it.

**Fix:** let the reconfigure finish (`read_machine_status` shows the arm ready with a last update after the change), then check with `confirm_and_continue` and send the move again. Don't make config edits while the user is running moves.

## A move fails with `did not converge on final waypoint`, or the arm stops short of a goal

**Cause:** the path grazes an obstacle. MuJoCo collides with shapes that differ slightly from the planner's, so a plan that just clears an obstacle can still touch it in the sim.

**Fix:** move the goal away from the obstacle, or give the motion service a collision buffer (`extra: {"collision_buffer_mm": 20}`). Leave the buffer off for the final approach onto a surface, such as placing into the bin.

## The arm moves straight through the block

**Cause:** props are invisible to the motion planner. Only obstacles are planned around.

**Fix:** that's expected for a prop. Code that moves near it must pass it to the motion service as an obstacle (read its pose with the world's `get_prop_pose`).

## A table or bin doesn't block the arm, or isn't in the camera image

**Cause:** it was added as `rdk:builtin:obstacle` (or another non-sim model). The planner sees it, but MuJoCo doesn't simulate it.

**Fix:** replace it with a `viam-labs:mujoco-sim:obstacle` with the same frame (see `models-and-config.md`, "Pick workspace").

## The block doesn't show in the 3D SCENE tab

**Cause:** props reach the 3D scene only through the world state service.

**Fix:** add the `world-state` service (see `models-and-config.md`, "World state service").

## The block didn't move after its `position` changed in config

**Cause:** non-fixed props keep their live pose across config edits.

**Fix:** run the world's `reset` DoCommand (see `docommands.md`).

## The module fails to start on this computer

**Cause:** the module is built only for macOS on Apple Silicon (darwin/arm64) and Linux on x86_64 (linux/amd64). Other platforms, including Raspberry Pi and Jetson (linux/arm64) and Windows, aren't supported.

**Fix:** run `viam-server` on a supported computer. For a GPU-backed cloud simulation instead, Isaac Sim is a separate option; it is billed while it runs.
