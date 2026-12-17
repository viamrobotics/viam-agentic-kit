# Isaac Sim troubleshooting

Checked against `viam-labs:isaac-sim` v0.0.5 and https://docs.viam.com/simulate/isaac-sim/. Each entry: what the user sees, the cause, and the fix. Read the logs with `read_machine_logs` (`filter: "isaac"`) or check `read_simulation` to match an entry; don't guess.

## The simulation tools say simulation environments aren't available or enabled

**Cause:** cloud simulation isn't turned on for the machine's organization.

**Fix:** tell the user; don't retry. They can run Isaac Sim on their own RTX computer instead, or MuJoCo on any Mac or Linux computer for free.

## The cloud simulation fails to start

**Cause:** `read_simulation` reports `failed`. Common reasons: no GPU capacity right now, no GPU machine found within an hour, or the organization has reached its limit of active simulations.

**Fix:** for capacity, the user tries again in a few minutes. For the limit, the user stops a simulation on another machine first. Start again only when the user asks (Rule 3).

## The cloud simulation stopped on its own

**Cause:** it sat an hour with no component moving, or its cloud host shut it down, for example after a maximum run time. The machine page's status menu says which.

**Fix:** start it again only when the user asks, with `start_simulation` or the **Restart sim** button.

## The arm and camera show errors right after a save or start

**Cause:** Isaac Sim is still booting. The arm and camera wait for the world, and the first boot takes minutes while Isaac Sim builds its caches.

**Fix:** wait for `isaac sim world ready` in the logs, after `booting isaac sim`.

## Logs say `isaac sim did not boot within`

**Cause:** Isaac Sim installed but took longer to boot than the world allows (`boot_timeout_sec`, default 300 seconds).

**Fix:** raise `boot_timeout_sec` on the world, for example to 600, and once `read_machine_status` shows the world with a last update after the change, have the user restart the module.

## On the user's own GPU, the module times out on its first run

**Cause:** the Isaac Sim download is over 10 GB and took longer than the first-run timeout.

**Fix:** set `"first_run_timeout": "2h0m0s"` on the module entry with `update_machine_config_item`.

## On the user's own GPU, Isaac Sim crashes on startup with a `librtx` error

**Cause:** an NVIDIA driver from the 590 branch or newer crashes Isaac Sim's RTX renderer (an error from `librtx.scenedb.plugin.so`, or `cuDeviceGetUuid` errors).

**Fix:** the user installs the 580 driver and reboots:

```sh
sudo apt-get install -y nvidia-driver-580 && sudo reboot
```

## The Lite6 arm or gripper fails to load

**Cause:** the Lite6 assets need Isaac Sim 5.0 or newer. On the user's own GPU, the module installs 4.5 on Ubuntu 22.04.

**Fix:** use the UR20 instead, or run on Ubuntu 24.04.

## A config change doesn't show in the scene

**Cause:** Isaac Sim can't rebuild its scene while it runs. Changes to the world, its props, or how a component spawns (frame, `asset`, camera resolution) wait for a module restart.

**Fix:** the user restarts the module from its **...** menu on the CONFIGURE tab. In the cloud, the minutes it takes to boot again are billed; say so first.

## The block doesn't show in the camera image

**Cause:** props spawn only when the world starts, and `pick_block` spawns parked 2.5 m away.

**Fix:** make sure the user restarted the module after `read_machine_status` showed the world ready with a last update after the props change, then place the block with `set_prop_pose` (see `docommands.md`).

## The block doesn't show in the 3D SCENE tab

**Cause:** props reach the 3D scene only through a world state store.

**Fix:** add the `world_state_store` service (see `models-and-config.md`, "World state store").

## The arm moves straight through the block

**Cause:** props are invisible to the motion planner.

**Fix:** that's expected. Code that moves near the block must pass it to the motion service as an obstacle (read its pose with the world's `get_prop_pose`).
