# Course config

The exact values, from the course's technical steps. Never change a name: `course-tools` and the course's scripts look for `tracer`, `odometry`, `lidar`, `slam`, `nav` and `sim-world`.

## The course

The course's page on learn.viam.com isn't published yet. Until a link is here, leave out the sentence that says where to find the course.

## Fragments (page 2)

| Fragment | `fragment_id` | Brings |
| --- | --- | --- |
| `slam-nav-office` | `ebc4f50a-2e64-42e9-a1bb-f40bff3ad6b5` | `sim-world` (with the cup), the `office` scene and its package `slam-nav-office` (with the reference map), `overview-cam`, `top-cam`, `world-state` |
| `slam-nav-station` | `3102fcda-334c-48e2-9773-93b1766fbc16` | `station-cabinet`, `station-arm`, `station-gripper`, `station-cam`, `tray-tag-tracker`, `slots-detector`, and the `coffee-station` service |

Add each with `add_machine_config_item`, `item_type: "fragment"`, and only `fragment_id`. No prefix: a prefix renames every resource.

For "every resource is ready", use the components and services listed in `read_draft_config`'s `resolvedFragments` for these two ids. If that list differs from the table, the list is right.

## File item `agilex-tracer` (page 3)

The robot's files, which the learner built and uploaded to their organization. The course and the app call it a file item; the tools and the config call it a package. Say "file item" to the learner.

`add_machine_config_item`: `item_type: "package"`, `name: "agilex-tracer"`, `package: "<ORG_ID>/agilex-tracer"`, `package_type: "archive"`, `version: "0.1.0"`.

- `<ORG_ID>`: `organization.id` from `read_machine_metadata`. Don't make the learner look it up.
- The name must be `agilex-tracer`: the base's `mjcf` uses it.
- If the config already has an `agilex-tracer` package, change nothing.
- `update_machine_config_item` can correct the version, but not `package` or `type`.
- If the tool can't add it, the learner runs `course-tools add-file` in the course's terminal. It adds the same entry.

## Base `tracer` (page 3)

`add_machine_config_item`: `item_type: "component"`, `name: "tracer"`, `api: "rdk:component:base"`, `model: "viam-labs:mujoco-sim:base"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:mujoco-sim"`. Don't pass `version`; the office fragment already imports the module. Attributes, all numbers as JSON numbers:

```json
{
  "world": "sim-world",
  "mjcf": "${packages.archive.agilex-tracer}/tracer.xml",
  "max_linear_mps": 1.8,
  "max_angular_dps": 57.3
}
```

Then call `read_machine_config`, and set the frame with `update_machine_config_item` (`name: "tracer"`, `item_type: "component"`). `add_machine_config_item` can't set a frame:

```json
{
  "frame": {
    "parent": "world",
    "orientation": {
      "type": "ov_degrees",
      "value": { "x": 0, "y": 0, "z": 1, "th": -90 }
    }
  }
}
```

Don't add a frame `geometry`. Page 12 adds a `translation` to this frame; you do that there.

## Odometry `odometry` (page 3)

`add_machine_config_item`: `item_type: "component"`, `name: "odometry"`, `api: "rdk:component:movement_sensor"`, `model: "viam-labs:mujoco-sim:movement_sensor"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:mujoco-sim"`, no `version`. Attributes:

```json
{
  "world": "sim-world",
  "base": "tracer",
  "linear_scale_error": 0.01,
  "wheel_mismatch": 0.001,
  "track_scale_error": -0.01
}
```

No frame, and no `heading_drift_dps`. The three error settings need mujoco-sim 0.25.0 or newer; the office fragment imports the module at `latest`.

## LIDAR `lidar` (page 7)

`add_machine_config_item`: `item_type: "component"`, `name: "lidar"`, `api: "rdk:component:camera"`, `model: "viam-labs:mujoco-sim:lidar"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:mujoco-sim"`, no `version`. Attributes:

```json
{ "world": "sim-world", "range_noise_m": 0.01 }
```

Then the frame, with `update_machine_config_item`: 300 mm up on the robot.

```json
{ "frame": { "parent": "tracer", "translation": { "x": 0, "y": 0, "z": 300 } } }
```

## SLAM `slam` (pages 9 and 12)

`add_machine_config_item`: `item_type: "service"`, `name: "slam"`, `api: "rdk:service:slam"`, `model: "viam-labs:nav-stack:slam"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:nav-stack"`, `version: "1.5.2"`. The course pins 1.5.2; if the module is already in the config, add `slam` without `version`, and if it's at another version, say so and leave it. Its first install can take several minutes.

**Mapping, page 9,** first run (map `section-off`):

```json
{
  "base": "tracer",
  "lidar": "lidar",
  "movement_sensor": "odometry",
  "movement_sensor_yaw_deg": 0,
  "mode": "mapping",
  "maps_dir": "/tmp/nav-maps",
  "active_map": "section-off",
  "builtin_loop_closure": false
}
```

For the second run, remove `builtin_loop_closure` (loop closure is on by default) and set `active_map` to `section-on`.

**Localizing on the reference map, page 12:** set these three, keep `base`, `lidar`, `movement_sensor` and `movement_sensor_yaw_deg`, and remove `builtin_loop_closure` if it's there:

```json
{
  "mode": "localizing",
  "maps_dir": "${packages.archive.slam-nav-office}/maps",
  "active_map": "tracer-office"
}
```

## Navigation `nav` (page 14)

`add_machine_config_item`: `item_type: "service"`, `name: "nav"`, `api: "rdk:service:navigation"`, `model: "viam-labs:nav-stack:navigation"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:nav-stack"`, no `version` (`slam` already imports the module). Attributes:

```json
{
  "base": "tracer",
  "slam_service": "slam",
  "footprint_length_m": 0.702,
  "footprint_width_m": 0.61,
  "clearance_m": 0.2,
  "xy_goal_tolerance": 0.1,
  "yaw_goal_tolerance": 0.17,
  "max_vel_theta": 0.5
}
```

## DoCommands and moves

You send these where a page says **Do**; the learner sends them from the resource's card on the **CONTROL** tab where it says **User**. To send one, use `call_machine_api` with `method: "DoCommand"`, the `resource_name` and `api` below, and `request: {"command": <the JSON>}`.

| What | Resource | `api` | Command |
| --- | --- | --- | --- |
| Reset the world: the robot back to its start pose, props back, odometry restarted | `sim-world` | `rdk:component:generic` | `{"command": "reset"}` |
| Start a new map (moves nothing) | `slam` | `rdk:service:slam` | `{"command": "start_mapping", "map": "section-off"}` (`section-on` for the second run) |
| SLAM's status, with the LIDAR's mount in `lidars[].mount` (changes nothing) | `slam` | `rdk:service:slam` | `{"command": "get_status"}` |
| Optimize the map | `slam` | `rdk:service:slam` | `{"command": "optimize"}` |
| Tell SLAM where the robot is (meters, `theta` in radians) | `slam` | `rdk:service:slam` | `{"command": "set_initial_pose", "pose": {"x": 0, "y": 0, "theta": 0}, "refine": true}` |
| Find a lost robot | `slam` | `rdk:service:slam` | `{"command": "global_localize"}` |
| The same, the whole map | `slam` | `rdk:service:slam` | `{"command": "global_localize", "full_map": true, "max_apply_ray_mae_m": 1.0}` |
| Ground truth (`x`, `y` in mm; map heading is `theta` plus 90°) | `tracer` | `rdk:component:base` | `{"command": "get_true_pose"}` |

Moves on `tracer`: `call_machine_api`, `resource_name: "tracer"`, `api: "rdk:component:base"`, `method: "MoveStraight"`, `request: {"distanceMm": "1000", "mmPerSec": 300}` (the course's speed: 300 mm/s), or `method: "Spin"`, `request: {"angleDeg": 180, "degsPerSec": 30}` (30°/s). On the `tracer` card the learner uses **MoveStraight** with a distance in mm, or **Spin** with an angle in degrees; not the keyboard, which doesn't stop at a set distance.

## nav-stack-ui

`https://nav-stack-ui_viam-labs.viamapplications.com/`, then pick the machine. It signs in on its own. Keep it closed while a script or the card drives the robot: an open UI stops the base when its window loses focus, and the move ends with `context canceled`.
