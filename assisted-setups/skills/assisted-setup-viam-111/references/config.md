# Course config

The exact values, from the course's technical steps. Never change a name: `course-tools` and the course's scripts look for `tracer`, `odometry`, `lidar`, `slam`, `nav`, `front-cam`, `station-tag`, `coffee-station` and `sim-world`.

## The course

The course's page on learn.viam.com isn't published yet. Until a link is here, leave out the sentence that says where to find the course.

## What the machine already has

From page 2 or Viam 110. Page 2 adds each fragment with `add_machine_config_item`, `item_type: "fragment"`, and only `fragment_id`. No prefix: a prefix renames every resource.

- The office and the coffee station: the fragments `slam-nav-office` (`ebc4f50a-2e64-42e9-a1bb-f40bff3ad6b5`) and `slam-nav-station` (`3102fcda-334c-48e2-9773-93b1766fbc16`).
- The robot: `tracer`, `odometry`, `lidar`, `slam` localizing on `tracer-office`, and `nav`. On a new machine, the fragment `slam-nav-robot` (`01721a2c-3046-447a-9523-1212d0563e8a`) brings these. On a machine from Viam 110, they're the machine's own.
- The file item `agilex-tracer`: the robot's files, which the learner uploaded to their organization. See "File item" below.

After page 2, don't add or change these, except as a page says.

## File item `agilex-tracer`

`add_machine_config_item`: `item_type: "package"`, `name: "agilex-tracer"`, `package: "<ORG_ID>/agilex-tracer"`, `package_type: "archive"`, `version: "0.1.0"`.

- `<ORG_ID>`: `organization.id` from `read_machine_metadata`. Don't make the learner look it up.
- The name must be `agilex-tracer`: the base's `mjcf` uses it.
- The course and the app call it a file item; the tools and the config call it a package. Say "file item" to the learner.
- If the config already has an `agilex-tracer` package, don't add another.
- If the tool can't add it, the learner runs `course-tools add-file` in the course's terminal. It adds the same entry.

## Changing a resource

Where a page has you change `slam`, `tracer` or `nav`, check in `read_machine_config` where it comes from:

- **The machine's own** (it's in the part's `components` or `services`): `update_machine_config_item`.
- **From the fragment `slam-nav-robot`:** `update_machine_config_item` refuses it. Use `set_machine_config_properties`, with `changes` such as `[{"path": "services.nav.attributes.clearance_m", "value": 0.4}]`. It saves an override on this machine at once, and doesn't change the fragment.
- **If neither works:** the learner makes the change on the resource's card on this machine's **CONFIGURE** tab, and clicks **Save**.

## The robot's values

`tracer`'s frame, as the course sets it (a Viam 110 machine may also have a `translation` from its page 12, which page 3 sets to 0):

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

`slam` localizes with `"mode": "localizing"`, `"maps_dir": "${packages.archive.slam-nav-office}/maps"`, `"active_map": "tracer-office"`. `nav`'s attributes:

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

## The map's locations and zones

Meters and radians, on the map (the charging dock at (0, 0), +x east). The reference map ships with six; the learner adds desk-4 on page 5.

| Name | x | y | θ |
| --- | --- | --- | --- |
| `charging-dock` | 0.0 | 0.0 | 0 |
| `desk-1` | 3.7 | 0.0 | 0 |
| `desk-2` | 6.9 | 0.0 | 0 |
| `desk-3` | 10.1 | 0.0 | 0 |
| `desk-4` | 5.3 | 3.2 | 0 (not on the map until page 5) |
| `desk-5` | 8.5 | 3.2 | 0 |
| `coffee-station` | 12.3 | 6.0 | 0 |

The two keep-out zones, as page 6 adds them back:

```json
{"command": "add_zone", "name": "desks-b-c", "type": "keepout", "geometry": {"type": "polygon", "points": [[2.9, 0.8], [10.9, 0.8], [10.9, 2.4], [2.9, 2.4]]}}
```

```json
{"command": "add_zone", "name": "desks-a", "type": "keepout", "geometry": {"type": "polygon", "points": [[2.9, -1.6], [10.9, -1.6], [10.9, -0.8], [2.9, -0.8]]}}
```

Location and zone changes are written into the map's folder in the running simulation. They may be gone after a restart.

## Camera `nav-view` (page 5)

`add_machine_config_item`: `item_type: "component"`, `name: "nav-view"`, `api: "rdk:component:camera"`, `model: "viam-labs:nav-stack:nav-camera"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:nav-stack"`, no `version`. Attributes:

```json
{ "navigation": "nav" }
```

It shows the map, and once a goal has been sent, the costmap, the path and the goal. It doesn't draw obstacles the LIDAR sees that aren't on the map.

## Cameras and tag tracker (page 9)

All with `add_machine_config_item`, `item_type: "component"`, no `version`; then each frame with `update_machine_config_item`.

**`tray-cam`:** `api: "rdk:component:camera"`, `model: "viam-labs:mujoco-sim:camera"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:mujoco-sim"`.

```json
{ "world": "sim-world", "width": 640, "height": 480 }
```

```json
{
  "frame": {
    "parent": "tracer",
    "translation": { "x": 0, "y": -15, "z": 1150 },
    "orientation": { "type": "quaternion", "value": { "w": 0, "x": 1, "y": 0, "z": 0 } }
  }
}
```

**`front-cam`:** `api: "rdk:component:camera"`, `model: "viam-labs:mujoco-sim:camera"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:mujoco-sim"`.

```json
{ "world": "sim-world", "width": 1280, "height": 720, "fov_deg": 90, "near_m": 0.02 }
```

```json
{
  "frame": {
    "parent": "tracer",
    "translation": { "x": 0, "y": 340, "z": 450 },
    "orientation": { "type": "quaternion", "value": { "w": 0.7071068, "x": -0.7071068, "y": 0, "z": 0 } }
  }
}
```

**`station-tag`:** `api: "rdk:component:pose_tracker"`, `model: "viam:apriltag:pose_tracker"`, `module_id: "a6914576-632a-4e8f-92f0-79dca687ae43:apriltag"` (the station fragment already imports it). No frame.

```json
{ "camera_name": "front-cam", "tag_family": "tag36h11", "tag_width_mm": 160 }
```

## DoCommands the learner sends

From the resource's card on the **CONTROL** tab. If they ask you to send one, use `call_machine_api` with `method: "DoCommand"`, the `resource_name` and `api` below, and `request: {"command": <the JSON>}`.

| What | Resource | `api` | Command |
| --- | --- | --- | --- |
| Reset the world: the robot back to its start pose, props back | `sim-world` | `rdk:component:generic` | `{"command": "reset"}` |
| Move the chair into the south aisle (page 7) | `sim-world` | `rdk:component:generic` | `{"command": "set_prop_pose", "prop": "office/room1_chair00", "position": [2.0, 0, 0], "orientation_wxyz": [1, 0, 0, 0]}` |
| Put the chair back in its meeting room (page 7) | `sim-world` | `rdk:component:generic` | `{"command": "set_prop_pose", "prop": "office/room1_chair00", "position": [0.5, 6.35, 0], "orientation_wxyz": [1, 0, 0, 0]}` |
| Tell SLAM where the robot is (meters, `theta` in radians) | `slam` | `rdk:service:slam` | `{"command": "set_initial_pose", "pose": {"x": 0, "y": 0, "theta": 0}, "refine": true}` |
| Find a lost robot | `slam` | `rdk:service:slam` | `{"command": "global_localize"}` |
| The same, the whole map | `slam` | `rdk:service:slam` | `{"command": "global_localize", "full_map": true, "max_apply_ray_mae_m": 1.0}` |
| Remove a location, such as a misplaced desk-4 | `nav` | `rdk:service:navigation` | `{"command": "remove_location", "name": "desk-4"}` |
| Cancel a goal that never ends | `nav` | `rdk:service:navigation` | `{"command": "cancel"}` |
| The zones on the map | `nav` | `rdk:service:navigation` | `{"command": "list_zones"}` |
| Remove a zone | `nav` | `rdk:service:navigation` | `{"command": "delete_zone", "name": "<zone>"}` |
| Preview a path without moving; read `length_m` | `nav` | `rdk:service:navigation` | `{"command": "plan_to_point", "x": 8.5, "y": 3.2, "start": {"x": 6.9, "y": 0, "theta": 0}}` |
| Load the order's cup onto the tray (about 25 s) | `coffee-station` | `rdk:service:generic` | `{"command": "load_order"}` |
| Ground truth (`x`, `y` in mm; map heading is `theta` plus 90°) | `tracer` | `rdk:component:base` | `{"command": "get_true_pose"}` |

A move on the `tracer` card: **MoveStraight** with a distance in mm, or **Spin** with an angle in degrees. Not the keyboard. If they ask you to move it: `call_machine_api`, `resource_name: "tracer"`, `api: "rdk:component:base"`, `method: "MoveStraight"`, `request: {"distanceMm": "500", "mmPerSec": 300}`, or `method: "Spin"`, `request: {"angleDeg": 10, "degsPerSec": 30}`.

## nav-stack-ui

`https://nav-stack-ui_viam-labs.viamapplications.com/`, then pick the machine. It signs in on its own. Keep it closed while a script or the card drives the robot: an open UI stops the base when its window loses focus, and the move ends with `context canceled`.
