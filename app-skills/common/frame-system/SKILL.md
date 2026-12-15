---
name: frame-system
description: How Viam frames work. A component's frame field (parent, translation, orientation and collision geometry), the frame tree rooted at world, coordinates measured from an arm's base, how a frame patch merges, and the frame mistakes that stop a part's config or every plan. Its reference file gives the frames of UFactory xArm and SO-101 arms, their grippers and arm-mounted depth cameras. Load it before setting or changing a component's frame.
---

# Frame system

A component's frame places it in the machine's frame system: a tree of frames rooted at the fixed `world` frame. The motion service plans in it and keeps the arm and gripper out of the collision geometry in it, and the machine works out where every component is from it.

The frames of UFactory xArm and SO-101 arms, their grippers and arm-mounted depth cameras are in [references/arm-frames.md](references/arm-frames.md).

## The frame field

`frame` is a top-level field of a component, next to `attributes`, never inside them. Every number in it is a JSON number.

- `parent` (required): the frame this one hangs from. Choose it by how the component is mounted:
  - fixed in the room (a table-mounted arm, a wall camera, a fixed obstacle): `"world"`;
  - on another component (a gripper on an arm, a wrist camera): that component's name, or its frame's `id` when the frame sets one (the component name then names no frame). The component moves with its parent;
  - partway along an arm: `"<arm-name>:<link-name>"`, where the link name is an `id` from the arm's kinematic model.

  An arm's frame name is the end of its kinematic chain, not its base: a component whose `parent` is an arm hangs off the flange and moves with it.
- `translation`: `{"x", "y", "z"}` in mm, the position of the frame's origin relative to the parent, along the parent's axes. Omitted axes are 0.
- `orientation`: `{"type": <type>, "value": <value>}`, relative to the parent. The identity, which keeps the axes aligned with the parent's, is `{"type": "ov_degrees", "value": {"x": 0, "y": 0, "z": 1, "th": 0}}`, and a frame with no `orientation` gets it too.
- `geometry` (optional): a collision shape centered on the frame's origin, in the form below.

### Orientation types

- `ov_degrees`: `{"x", "y", "z", "th"}`; `x, y, z` is the direction the component's z axis points (not all 0), `th` the rotation about it in degrees. `{"x": 0, "y": 0, "z": 1, "th": 30}` turns an upright component 30 degrees counterclockwise seen from above.
- `ov_radians`: the same, with `th` in radians.
- `euler_angles`: `{"roll", "pitch", "yaw"}` in radians, applied as yaw about z, then pitch about the new y, then roll about the new x.
- `quaternion`: `{"w", "x", "y", "z"}`.
- `axis_angles`: `{"x", "y", "z", "th"}`, a rotation of `th` radians about the axis `x, y, z`, which cannot be all 0. viam-server reads it, but the Viam app's builder accepts only the four types above: a machine config holding an `axis_angles` frame disables the builder view for that machine. Use one of the other four.

### Geometry

Dimensions are in millimeters, and the shape is centered on the frame's origin.

| `type` | Fields |
|---|---|
| `box` | `x`, `y`, `z`: edge lengths along the frame's axes |
| `sphere` | `r`: radius |
| `capsule` | `r`: radius; `l`: total length end to end, along the frame's z axis, at least `2 * r` (exactly `2 * r` is served as a sphere) |
| `cylinder` | `r`: radius; `l`: total length end to end, along the frame's z axis. Solid, with flat ends |

- `type` is lowercase, and every dimension is a JSON number (`"x": "100"` fails). A box with a dimension left out is flat along that axis, with no error. A capsule shorter than `2 * r` does not parse.
- A `cylinder` in a frame needs viam-server 1.18.0 or newer, and on a component from a Go module, a module built on RDK 1.18.0 or newer. Otherwise the component does not run: an older viam-server leaves it out of the config it runs, logging `error converting from proto to config`, and frames whose `parent` it is are unlinked. `"capped": false` (an open tube) is for an obstacle's `attributes.geometries` only: in a frame, the app cannot serve the part's config at all.
- Optional on a geometry: `translation` (`{"x", "y", "z"}` in mm, shifting the shape off the frame's origin), `orientation` (the same form as a frame's) and `label`.

### Size and offset through the frame

- A model with no size or mounting-offset attributes (every `fake` model, many grippers, cameras and IMUs) gets its physical extent from its frame: for a gripper, set `translation.z` to the flange-to-tool-center-point distance and add a collision `geometry`; for a camera, put the mount offset in `translation`; for an IMU, put the mounting rotation in `orientation`. Left unset, the planner treats the component as a zero-volume point at the parent's origin, and real motion misses targets by exactly that offset.
- Arms, and grippers whose models ship a kinematics file, already define their own shape: do not add a duplicate `geometry` to those.

## Changing a frame

There is no frame tool. A frame changes with `update_machine_config_item` on a machine or `update_fragment_config_item` on a fragment, with `frame` in the patch, applied as a JSON Merge Patch:

- `{"frame": {"translation": {"z": -20}}}` changes `translation.z` and keeps the rest of the frame.
- A component with no frame takes a full one: `parent`, `translation` and `orientation`. A frame with only `parent` puts the component's origin at the parent's origin, unrotated.
- A patch that changes the orientation's `type` passes the new `type` and every key of its `value`. `value` merges key by key: a key left out keeps the old type's number when the old type has it (`x`, `y` and `z` are in `ov_degrees`, `ov_radians`, `axis_angles` and `quaternion`), and viam-server reads it as 0 when it does not. The old type's other keys stay in the saved config, where viam-server and the builder ignore them, and the next save from the app's builder or JSON editor drops them. Setting them to `null` in the same patch removes them now. From `ov_degrees` to `euler_angles`: `{"frame": {"orientation": {"type": "euler_angles", "value": {"roll": 0, "pitch": 0, "yaw": 0.5, "x": null, "y": null, "z": null, "th": null}}}}`.
- `{"frame": null}` takes the component out of the frame system. Unlike a delete or a rename, it is not refused when another frame has the component as `parent`; that frame is then unlinked.

## Frames that break the config or every plan

- **A frame that does not parse stops the whole part.** Neither the config tools nor the app's save path check a frame. The app parses every frame when it serves the part's config to viam-server, and one it cannot parse (an unknown orientation `type`, an orientation vector with `x`, `y` and `z` all 0 or left out, a string where a number goes, a `geometry` that does not parse) fails the part's whole config. viam-server keeps running its previous config, and no other change to the part takes effect until the frame is fixed. A frame in a fragment does this to every machine that imports the fragment.
- **A `parent` that names no frame** leaves the frame unlinked. From viam-server 1.1.0 the builtin motion service then refuses every plan on the machine with `Some frames are not linked to the world frame`; older versions plan without that frame.
- **No `frame`, or one with an empty `parent`:** viam-server leaves the component out of the frame system. The component still runs and the config looks complete, but nothing places it and the planner never sees its geometry.

## Coordinates

- When the arm's frame is `parent: "world"` with zero translation and the identity orientation (the usual setup), the world frame is the arm's base frame. Its origin is the arm model's base origin, which for a UFactory xArm is the center of the base's mounting face: table height for an arm bolted straight to the table, and z = -P at the table surface for an arm on a plate or pedestal P mm tall.
- +z points up for an arm mounted upright. +x and +y are the arm model's base axes, set by its kinematics and by how the base is turned on the table, not by where the workspace is; +y is 90 degrees counterclockwise from +x seen from above. A UFactory xArm reaches toward +x at zero joint angles, and the arm's `pose_in_world` from `get_world_state` (its flange now), set against where the flange is on the real table, shows which way +x and +y point there.
- Forward, back, left and right mean +x, -x, +y and -y. A user's own "back" or "left" matches these only when the user faces +x, e.g. standing on the -x side of the arm.
- When the arm's frame (with `parent` `world`) has a translation or rotation, a position measured from the arm base goes into a `world`-parented frame as the arm's `translation` plus that position rotated by the arm's `orientation` (with the identity orientation, the two translations added). Something aligned with the arm's axes takes the arm's `orientation` as well. On an arm turned only about z, something turned about z from the arm's axes takes the arm's `th` plus its own turn. Parenting it to the arm instead hangs it off the arm's flange.
- The arm's own frame (`parent`, `translation`, `orientation`) in the config places the arm's base. `get_world_state` gives an arm's `pose_in_world` at the end of its kinematic chain (the flange at the current joint positions), not at its base.
- Lengths are in millimeters; `ov_degrees` angles are in degrees.
