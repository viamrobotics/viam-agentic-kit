# Isaac Sim models and config

Checked against `viam-labs:isaac-sim` v0.0.5: its README, `fragments/pick-and-place.json`, and https://docs.viam.com/simulate/isaac-sim/. Every model's full attribute list is in the module README: https://github.com/viam-modules/viam-isaac-sim#readme

Each block below is the component as it appears in the saved config. Add it with `add_machine_config_item` (name, `api`, `model`, `module_id: "viam-labs:isaac-sim"`, `attributes`), then set `frame` with `update_machine_config_item`. Replace `sim-world`, `my-arm`, and `pick-gripper` with the user's names when theirs differ.

Units: frame `translation` is **millimeters**. Prop `position` and `size`, and camera `target`, are **meters**.

Only a frame whose `parent` is `world` sets where a component spawns. Changing it on a component that's already in the scene needs a module restart.

## World

One per machine. Every other component names it in `world`.

```json
{
  "name": "sim-world",
  "api": "rdk:component:generic",
  "model": "viam-labs:isaac-sim:world",
  "attributes": { "headless": true }
}
```

- The default scene is an empty stage with a ground plane.
- `boot_timeout_sec` (default 300) is how long the world waits for Isaac Sim to boot. Raise it only if the logs say `isaac sim did not boot within`.

## Arm

The frame's `parent` is `world`. The module serves kinematics for both arms below, so the motion service can plan for them.

### UR20 (recommended)

The starter arm from the docs. Isaac Sim 4.5 or newer.

```json
{
  "name": "my-arm",
  "api": "rdk:component:arm",
  "model": "viam-labs:isaac-sim:arm",
  "frame": { "parent": "world" },
  "attributes": {
    "world": "sim-world",
    "asset": "ur20"
  }
}
```

No gripper in this skill for the UR20.

### Lite6 with its gripper

Needs **Isaac Sim 5.0 or newer**. On your own GPU, the module installs 5.0 on Ubuntu 24.04 and 4.5 on Ubuntu 22.04, so the Lite6 fails on 22.04; use the UR20 there.

```json
{
  "name": "pick-arm",
  "api": "rdk:component:arm",
  "model": "viam-labs:isaac-sim:arm",
  "frame": { "parent": "world" },
  "attributes": {
    "world": "sim-world",
    "asset": "lite6",
    "max_joint_deg_s": 30,
    "max_joint_deg_s2": 60
  }
}
```

- `max_joint_deg_s` and `max_joint_deg_s2` cap joint speed (degrees per second) and acceleration (degrees per second squared), so moves are easy to watch. Changing either later needs a module restart.

### Lite6 gripper

The gripper built into the Lite6's model. Set `arm` (not `mount`) to the arm's name. The frame's `parent` is the arm, and `translation.z` 83.6 mm puts the motion planner's tool point between the jaws.

```json
{
  "name": "pick-gripper",
  "api": "rdk:component:gripper",
  "model": "viam-labs:isaac-sim:gripper",
  "frame": {
    "parent": "pick-arm",
    "translation": { "x": 0, "y": 0, "z": 83.6 }
  },
  "attributes": {
    "world": "sim-world",
    "asset": "lite6_gripper",
    "arm": "pick-arm",
    "jaw_layout": "wide",
    "sensorless": true
  }
}
```

- `sensorless: true` makes `IsHolding` behave like the real Lite6 gripper. Without it, the module logs a warning.
- `Open` and `Grab` latch open or closed and return at once, before the jaws finish moving.

## Overview camera

A fixed camera on the world, aimed with `target`. Use the values for the chosen arm.

| Arm | Frame `translation` (mm) | `target` (m) |
| --- | --- | --- |
| UR20 | `{"x": 2000, "y": 2000, "z": 2000}` | `[0, 0, 0.5]` |
| Lite6 | `{"x": 2200, "y": 2200, "z": 2000}` | `[0.3, 0, 0.15]` |

```json
{
  "name": "scene-cam",
  "api": "rdk:component:camera",
  "model": "viam-labs:isaac-sim:camera",
  "frame": {
    "parent": "world",
    "translation": { "x": 2000, "y": 2000, "z": 2000 }
  },
  "attributes": {
    "world": "sim-world",
    "target": [0, 0, 0.5],
    "width": 1280,
    "height": 720
  }
}
```

- `target` overrides the frame's orientation. Frame position and `target` changes apply live; `width` and `height` changes need a module restart.
- Depth and point clouds need `"depth": true`, which also needs a restart. Not part of this skill.

## Pick workspace

Optional (Step 7), Lite6 only. The layout is the module's own `isaac-sim-pick-and-place` fragment.

### Props

Props go in the world's `props` attribute: patch the world with `update_machine_config_item`. `props` is an array, so a patch replaces it whole: include any props already there. Props spawn when the world starts, so the user restarts the module once `read_machine_status` shows the world ready with a last update after the change.

```json
"props": [
  {
    "name": "pick_block",
    "type": "cube",
    "position": [2.5, 0, 0.02],
    "size": 0.0313,
    "scale": [1, 1, 1],
    "color": [1, 0, 0],
    "static_friction": 2.0,
    "dynamic_friction": 2.0
  },
  {
    "name": "place_pad",
    "type": "cube",
    "fixed": true,
    "position": [0.32, -0.22, 0.005],
    "size": 0.2,
    "scale": [1, 1, 0.05],
    "color": [0.1, 0.3, 0.9]
  }
]
```

- `pick_block` spawns parked 2.5 m away, out of the arm's reach, as in the module's fragment. Place it in front of the arm with `set_prop_pose` (see `docommands.md`); `park_props` sends it back to the parking spot.
- A cube's size is `size` times `scale`: the block is a 31.3 mm cube, which fits between the Lite6's open jaws. The pad is 200 × 200 × 10 mm and `fixed`, so it doesn't move.
- Props are invisible to the motion planner. Code that moves near the block must pass it to the motion service as an obstacle.

### World state store

Props exist only in the simulator, so the 3D SCENE tab doesn't show them until the world publishes them to a world state store. Add the builtin service with `item_type: "service"` and no `module_id`. The world finds a store named `world_state_store` on its own.

```json
{
  "name": "world_state_store",
  "api": "rdk:service:world_state_store",
  "model": "rdk:builtin:builtin"
}
```

For a store with another name, set the world's `world_state_store` attribute to that name.
