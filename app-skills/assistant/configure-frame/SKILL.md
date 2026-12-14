---
name: configure-frame
description: How to set or change a component's frame — its parent, position (translation), orientation, and optional bounding geometry — by editing the component's frame field with the update tool advertised on this page. For standalone collision obstacles (rdk:builtin:obstacle), use edit-obstacle instead.
---
Configure a component's frame — its pose (position and orientation) relative to a parent frame, plus an optional bounding geometry.

For standalone collision obstacles (`rdk:builtin:obstacle`, or leftover `viam:obstacle-pack:obstacle` / `erh:vmodutils:obstacle`), use the **`edit-obstacle`** skill instead — it covers the two-call add workflow this tool cannot complete alone.

A component's frame is its `frame` field. There is no dedicated frame tool: edit the field with `update_machine_config_item` on a machine or `update_fragment_config_item` on a fragment, passing a `frame` object in the patch. First call `read_machine_config` (`read_fragment_config` on a fragment) to find the component's name and its current `frame` (at `components[i].frame`), so you can mirror the existing shape and change only what the user asked for.

Frames form a tree rooted at the fixed `world` frame; the motion service uses it for planning and obstacle avoidance, and to compute where every component is.

The `frame` object:

- `parent` (required): the name of the parent frame. Choose it by how the component is physically mounted:
  - fixed in space (table-mounted arm, wall camera) — `"world"`;
  - mounted on another component (gripper on arm, wrist camera) — that component's name, so it moves with its parent automatically;
  - mounted partway along an arm — `"<arm-name>:<link-name>"`, where the link name is an `id` from the arm's kinematic model.
- `translation`: position offset from the parent, in millimeters — `{ "x": <mm>, "y": <mm>, "z": <mm> }`. Omitted axes default to 0. In the standard world orientation, +z points up.
- `orientation`: rotation, as `{ "type": <type>, "value": <value> }`. The default is the identity — `ov_degrees` with `{ "x": 0, "y": 0, "z": 1, "th": 0 }` — which leaves the component's axes aligned with its parent. type/value is one of exactly these four (the `axis_angles` type mentioned in Viam docs is not supported by this config editor):
  - `euler_angles` — `{ "roll": <rad>, "pitch": <rad>, "yaw": <rad> }` (radians, applied in z-y'-x'' order)
  - `quaternion` — `{ "x": <n>, "y": <n>, "z": <n>, "w": <n> }`
  - `ov_degrees` — orientation vector `{ "x": <n>, "y": <n>, "z": <n>, "th": <deg> }`
  - `ov_radians` — orientation vector `{ "x": <n>, "y": <n>, "z": <n>, "th": <rad> }`
- `geometry` (optional): a bounding geometry the motion planner uses for collision avoidance, centered on the frame's origin (add an optional `translation` inside the geometry object to shift it). It is `{ "type": <type>, ... }` with dimensions in millimeters:
  - `box` — `{ "type": "box", "x": <mm>, "y": <mm>, "z": <mm> }`
  - `sphere` — `{ "type": "sphere", "r": <mm> }`
  - `capsule` — `{ "type": "capsule", "r": <mm>, "l": <mm> }`
  - `cylinder` — `{ "type": "cylinder", "r": <mm>, "l": <mm> }`, with flat ends and `l` along the frame's z axis. Only for machines on viam-server v1.18.0 or newer; older ones fail to load the config.

Best practices:

- If a model has no size or mounting-offset attributes (every `fake` model, many grippers, cameras, and IMUs), its physical extent is configured through the frame: for a gripper, set `translation.z` to the flange-to-tool-center-point distance and add a collision `geometry`; for a camera, put the mount offset in `translation`; for an IMU, put the mounting rotation in `orientation`. Left unset, the planner treats the component as a zero-volume point at the parent's origin, and real motion misses targets by exactly that offset.
- Arms, and grippers whose models ship a kinematics file, already define their own shape — don't add a duplicate `geometry` to those.

`update_machine_config_item` and `update_fragment_config_item` apply the patch with JSON Merge Patch semantics, so:

- To adjust one part of an existing frame (e.g. nudge `translation.z`), patch only that field — the rest of the frame is preserved.
- To switch the orientation to a different `type`, pass the whole new `orientation` object (both `type` and its matching `value`); the previous value's leftover keys are ignored.
- To add a frame to a component that has none, pass the full `frame` (at minimum `parent`), writing its keys in the alphabetical order saved configs serialize in: `geometry`, `orientation`, `parent`, `translation`.

Example — place `camera` 100 mm above the world origin, axes aligned with world:
`{ "name": "camera", "patch": { "frame": { "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }, "parent": "world", "translation": { "x": 0, "y": 0, "z": 100 } } } }`
