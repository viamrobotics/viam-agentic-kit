# MuJoCo models and config

Checked against `viam-labs:mujoco-sim` 0.22.0: its README and `examples/lite6-pick.json` / `examples/ur5e-pick.json`. Every model's full attribute list is in the module README: https://github.com/viam-labs/viam-mujoco-sim#models

Each block below is the component as it appears in the saved config. Add it with `add_machine_config_item` (name, `api`, `model`, `module_id: "viam-labs:mujoco-sim"`, `attributes`), then set `frame` with `update_machine_config_item`. Replace `sim-world`, `pick-arm`, and `pick-gripper` with the user's names when theirs differ.

Units: frame `translation` and `geometry` are **millimeters**. Prop `position` and `size`, and camera `target`, are **meters**.

## World

One per machine. Every other component names it in `world`. No attributes needed; the defaults give a floor and a light.

```json
{
  "name": "sim-world",
  "api": "rdk:component:generic",
  "model": "viam-labs:mujoco-sim:world",
  "attributes": {}
}
```

## Arm

Two bundled arms, set by `asset`. The frame's `parent` is `world`.

| `asset` | Arm | Home (degrees) |
| --- | --- | --- |
| `lite6` | UFactory Lite6, with its own gripper built into its model | `[0, 0, 90, 0, 90, 0]` |
| `ur5e` | Universal Robots UR5e, no gripper | `[-90, -90, 90, -90, -90, 0]` |

```json
{
  "name": "pick-arm",
  "api": "rdk:component:arm",
  "model": "viam-labs:mujoco-sim:arm",
  "frame": { "parent": "world" },
  "attributes": {
    "world": "sim-world",
    "asset": "lite6",
    "max_joint_deg_s": 30
  }
}
```

- `max_joint_deg_s`: per-joint speed limit, degrees per second (default 180). 30 makes moves easy to watch.
- Joint values in `GetJointPositions` and `MoveToJointPositions` are degrees. A move returns when the arm arrives, or fails after 30 seconds.
- `MoveToPosition` is not supported. Cartesian moves go through the motion service.

## Gripper

Set `mount` to the arm's name. The frame's `parent` is that arm, and `translation.z` is the gripper's TCP (tool center point), which puts the motion planner's tool point at the fingertips. Don't add a frame `geometry`: each gripper serves its own collision shape, and a frame box adds to it.

| Pairing | Gripper `asset` | Frame `translation.z` (mm) | Notes |
| --- | --- | --- | --- |
| Lite6 | omit (default `lite6_gripper`) | 81.1 | The gripper in the Lite6's own model. Jaw gap 39 mm open, 21 mm closed. |
| UR5e + Robotiq 2F-85 | `robotiq_2f85` | 155.8 | Two-finger jaw gripper, up to 85 mm open. |
| UR5e + Robotiq ePick | `robotiq_epick` | 130 | Suction, one 45 mm cup. `Grab` turns the vacuum on and `Open` turns it off. |

Lite6:

```json
{
  "name": "pick-gripper",
  "api": "rdk:component:gripper",
  "model": "viam-labs:mujoco-sim:gripper",
  "frame": {
    "parent": "pick-arm",
    "translation": { "x": 0, "y": 0, "z": 81.1 }
  },
  "attributes": {
    "world": "sim-world",
    "mount": "pick-arm"
  }
}
```

UR5e with the 2F-85: the same, with `"asset": "robotiq_2f85"` in `attributes` and `z` 155.8. With the ePick: `"asset": "robotiq_epick"` and `z` 130.

`Grab` and `Open` return at once, before the jaws finish moving.

## Overview camera

A fixed camera on the world, aimed with `target`. Use the values for the chosen arm; the UR5e's camera sits farther back because the arm is larger.

| Arm | Frame `translation` (mm) | `target` (m) |
| --- | --- | --- |
| Lite6 | `{"x": 1200, "y": 1200, "z": 1000}` | `[0.3, 0, 0.15]` |
| UR5e | `{"x": 1800, "y": 1500, "z": 1200}` | `[0.5, 0, 0.2]` |

```json
{
  "name": "scene-cam",
  "api": "rdk:component:camera",
  "model": "viam-labs:mujoco-sim:camera",
  "frame": {
    "parent": "world",
    "translation": { "x": 1200, "y": 1200, "z": 1000 }
  },
  "attributes": {
    "world": "sim-world",
    "target": [0.3, 0, 0.15],
    "width": 1280,
    "height": 720
  }
}
```

`target` overrides the frame's orientation. A camera whose frame parent is the arm rides the end effector instead (a wrist camera), and then must not have `target`.

## Pick workspace

Optional (Step 7). Obstacles are fixed shapes that both MuJoCo and the motion planner see. Props are movable objects that only MuJoCo sees.

### Obstacles

Model `viam-labs:mujoco-sim:obstacle`, `api: "rdk:component:generic"`. The frame's `parent` must be `world`, with either a frame `geometry` (box, sphere, or capsule, in mm) or a `mesh` attribute, not both. The module bundles a bin mesh, `meshes/bin.stl`: 150 × 150 × 80 mm outside, 5 mm walls, with its origin at the center of its underside.

Lite6 (no table; the arm stands on the floor):

```json
{
  "name": "bin",
  "api": "rdk:component:generic",
  "model": "viam-labs:mujoco-sim:obstacle",
  "frame": { "parent": "world", "translation": { "x": 320, "y": -220, "z": 0 } },
  "attributes": { "world": "sim-world", "mesh": "meshes/bin.stl", "color": [0.3, 0.5, 0.8] }
}
```

UR5e (a table and a bin):

```json
{
  "name": "table",
  "api": "rdk:component:generic",
  "model": "viam-labs:mujoco-sim:obstacle",
  "frame": {
    "parent": "world",
    "translation": { "x": 600, "y": 0, "z": -5 },
    "geometry": { "type": "box", "x": 800, "y": 1200, "z": 20 }
  },
  "attributes": { "world": "sim-world", "color": [0.55, 0.45, 0.35] }
},
{
  "name": "bin",
  "api": "rdk:component:generic",
  "model": "viam-labs:mujoco-sim:obstacle",
  "frame": { "parent": "world", "translation": { "x": 550, "y": -350, "z": 0 } },
  "attributes": { "world": "sim-world", "mesh": "meshes/bin.stl", "color": [0.3, 0.5, 0.8] }
}
```

The table's top is at z = 5 mm (center at -5, 20 mm thick).

### The block (a prop)

Props go in the world's `props` attribute: patch the world with `update_machine_config_item`. `props` is an array, so a patch replaces it whole: include any props already there.

```json
"props": [
  {
    "name": "pick_block",
    "type": "cube",
    "size": 0.0313,
    "position": [0.3, 0, 0.02],
    "mass": 0.03,
    "color": [1, 0, 0],
    "static_friction": 2.0
  }
]
```

- `position` is the block's center in meters. A prop rests on its support at z = the support's top + half its height. On the floor (Lite6), z = 0.02 leaves the 31.3 mm block just above the floor. On the UR5e's table (top at 0.005 m), use `[0.45, 0.15, 0.021]`: on the table, in reach, and clear of the bin.
- Props are invisible to the motion planner. Code that moves near the block must pass it to the motion service as an obstacle.

### World state service

Shows movable props in the 3D SCENE tab (obstacles and arms already appear there). Add it with `item_type: "service"`.

```json
{
  "name": "world-state",
  "api": "rdk:service:world_state_store",
  "model": "viam-labs:mujoco-sim:world_state",
  "attributes": { "world": "sim-world" }
}
```
