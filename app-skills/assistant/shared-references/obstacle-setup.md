# Obstacle and Workspace Safety Setup

Shared reference for obstacle placement math, fragment table/markers, and workspace boundaries. For creating or fixing standalone obstacles (two-call workflow, frames, anti-patterns), load the **`edit-obstacle`** skill.

Create new obstacles as **`rdk:builtin:obstacle`** (`api: "rdk:component:generic"`, no `module_id`). It is built into viam-server **1.12.0 and later** and publishes its geometries through a kinematic model — it is not a gripper. Before adding one, follow **`edit-obstacle`**: read `part.user_supplied_info.version`, and when that version is below 1.12.0 or missing, do not add the component — tell the user to upgrade that part's RDK (viam-server) to 1.12.0 or later. Leftover **`viam:obstacle-pack:obstacle`** and **`erh:vmodutils:obstacle`** components (the registry module this replaces, and the older gripper-API container) still work for planning; patch them in place, and never create new ones.

Never wire an obstacle name into an inline module's `gripper` attribute. New generic obstacles cannot satisfy that dependency. Fragment table/markers may still be leftover gripper-API obstacles; those reject `Open`/`Grab` with `obstacle can't open`.

## What plans around obstacles

| Motion path | Plans around obstacles? | Notes |
|---|---|---|
| Motion service / module `move_gripper_to` (gripper frame) | Yes | Used by the pick-and-place inline module and Step 4 DoCommands |
| 3D scene — move the **gripper** | Yes | Optional ad-hoc exploration; path preview before execute |
| Arm `MoveToPosition` / `move-to-position` test card | Avoid in pick-and-place setup | Targets the **arm frame** (flange), not the gripper — Z effectively floors around gripper length (~170 mm) |
| Arm `MoveToJointPositions` | No | Direct joint-space command; no collision checking |

## Table obstacle

Add the table obstacle up front with the default geometry below. Afterwards, ask the user for the real table dimensions (length, width, thickness in mm) and whether the arm base is centered on the table, then update the box to match.

A new table needs no module. The frame sits the box below the table surface: `translation.z = -(thickness / 2)`, so the top face lands at world z = 0.

Default configuration (1200 × 800 × 30 mm table, arm centered):

```json
{
  "name": "table",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "table",
        "type": "box",
        "x": 1200,
        "y": 800,
        "z": 30
      }
    ]
  },
  "frame": {
    "parent": "world",
    "translation": { "x": 0, "y": 0, "z": -15 },
    "orientation": {
      "type": "ov_degrees",
      "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
    }
  }
}
```

When the user's measurements come in, set the box's `x`, `y`, `z` to the measured length, width, and thickness, and recompute the frame's `translation.z`. If the arm base is not centered, offset the frame's `translation.x` / `translation.y` so the box covers the physical table relative to the arm base (which is the world origin).

Skip adding a second table when `read_machine_config` (`read_fragment_config` on a fragment) already shows a machine-owned `table` with a valid `frame.parent` — whether that component is `rdk:builtin:obstacle`, a leftover `viam:obstacle-pack:obstacle`, or a leftover `erh:vmodutils:obstacle`.

## Pick and place markers

Two small sphere obstacles act as visual markers at the pick and place **XY** positions (same x/y as in the setup's `references/workspace-poses.md`). They appear in the 3D scene so the user can see where to place the object and where it will be set down. Marker **z** sits just above the table surface (world z = 0), not at gripper TCP height — the module's hardcoded poses drive the actual grasp height.

They use the same `rdk:builtin:obstacle` model as the table; each marker is its own component, and each needs its own frame positioning it in the world. Several geometries may share one component instead — each entry's `translation` offsets that shape from the component frame, and each is planned around — but a marker that should move on its own stays its own component.

```json
{
  "name": "pick-marker",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "pick-marker",
        "type": "sphere",
        "r": 15
      }
    ]
  },
  "frame": {
    "parent": "world",
    "translation": { "x": 300, "y": -150, "z": 15 },
    "orientation": {
      "type": "ov_degrees",
      "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
    }
  }
}
```

```json
{
  "name": "place-marker",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "place-marker",
        "type": "sphere",
        "r": 15
      }
    ]
  },
  "frame": {
    "parent": "world",
    "translation": { "x": 300, "y": 150, "z": 15 },
    "orientation": {
      "type": "ov_degrees",
      "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
    }
  }
}
```

In the pick-and-place setup the table and both markers come from the `assisted-setup-ufactory-pick-and-place` fragment, which sizes and positions them from its variables. That fragment may still define them as leftover `erh:vmodutils:obstacle` grippers — do not replace those fragment resources from this skill. The fragment must define them with frames included.

## Additional workspace obstacles

Anything else the arm could hit — a wall, bin, fixture, piece of equipment — is one box component per item. Load the **`edit-obstacle`** skill for the two-call workflow. Enclose the real object; over-approximating is safer than under-approximating.

From the user's description: the geometry takes the object's size (`x` front-to-back, `y` left-to-right, `z` height) and the frame's translation takes its center relative to the arm base — the reported x/y, with `z` = half the height for anything standing on the table.

A wall is the same box with one side made thin. Defaults: 50 mm thick, 2000 mm tall, spanning 2000 mm along the wall. Given a distance `d` in mm from the arm base center to the wall face, for thickness `t` and height `h`:

| Side | Geometry (mm) | Frame translation (mm) |
|---|---|---|
| forward (+x) | `x: t, y: 2000, z: h` | `{ "x": d + t/2, "y": 0, "z": h/2 }` |
| back (−x) | `x: t, y: 2000, z: h` | `{ "x": -(d + t/2), "y": 0, "z": h/2 }` |
| left (+y) | `x: 2000, y: t, z: h` | `{ "x": 0, "y": d + t/2, "z": h/2 }` |
| right (−y) | `x: 2000, y: t, z: h` | `{ "x": 0, "y": -(d + t/2), "z": h/2 }` |

The `t/2` term puts the wall's inner face exactly at the measured distance. The planner adds no clearance of its own, so subtract a margin (20–50 mm) from `d` if the arm should be kept clear of the real wall rather than allowed to touch it.

Example, a wall 600 mm to the arm's right:

```json
{
  "name": "wall-right",
  "api": "rdk:component:generic",
  "model": "rdk:builtin:obstacle",
  "attributes": {
    "geometries": [
      {
        "label": "wall-right",
        "type": "box",
        "x": 2000,
        "y": 50,
        "z": 2000
      }
    ]
  },
  "frame": {
    "parent": "world",
    "translation": { "x": 0, "y": -625, "z": 1000 },
    "orientation": {
      "type": "ov_degrees",
      "value": { "x": 0, "y": 0, "z": 1, "th": 0 }
    }
  }
}
```

## Workspace boundaries

- Target poses must be within the arm's reach envelope. Poses too far from the base (or too close to it) will fail to plan.
- Ensure no physical obstructions sit in the planned path that are not modeled as obstacles.

## Troubleshooting: an obstacle has no effect

Cause: The component has no `frame`, or its `frame.parent` is empty, so viam-server left it out of the frame system. The config looks right and the planner never sees the geometry. An `rdk:builtin:obstacle` frame with no `geometry` of its own is normal: the shapes are `attributes.geometries`, and a `frame.geometry` is ignored.

Solution:

1. Read the component with `read_machine_config` (`read_fragment_config` on a fragment) and confirm it has a `frame` with `parent` set (`world` for a fixed obstacle) and a non-empty `attributes.geometries`
2. If the frame is missing, load **`edit-obstacle`** and patch the frame with `update_machine_config_item` on a machine or `update_fragment_config_item` on a fragment
3. If the obstacle comes from a fragment, the fragment has to be fixed — the tool cannot patch fragment-provided components
4. The patch saves. Once the part is running, `read_machine_api` `GetGeometries` (`api` `rdk:component:generic`, the obstacle's name) lists the shapes. Do not add `frame.geometry` to make a builtin obstacle show up

## Troubleshooting: motion planning fails

Cause: Table obstacle geometry incorrect or poses unreachable.
Solution:

1. Verify table dimensions and frame translation.z = -(thickness / 2)
2. Check that target poses are within the arm's reach envelope
3. Ensure no physical obstructions in the planned path
