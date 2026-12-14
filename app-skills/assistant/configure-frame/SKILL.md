---
name: configure-frame
description: How to set or change a component's frame — its parent, position (translation), orientation, and optional bounding geometry — by editing the component's frame field with the update tool advertised on this page. For standalone collision obstacles (rdk:builtin:obstacle), use edit-obstacle instead.
---
Configure a component's frame — its pose (position and orientation) relative to a parent frame, plus an optional bounding geometry.

For standalone collision obstacles (`rdk:builtin:obstacle`, or leftover `viam:obstacle-pack:obstacle` / `erh:vmodutils:obstacle`), use the **`edit-obstacle`** skill instead — it covers the two-call add workflow this tool cannot complete alone.

Load **`frame-system`** first: call `retrieve_skill` with `name` `frame-system`. It holds the `frame` field (parent, translation, orientation, geometry), the orientation types and geometry shapes, how a frame patch merges, and the frame mistakes that stop a part's config or every plan. Its reference file `references/arm-frames.md` holds the frames of UFactory xArm and SO-101 arms, their grippers and arm-mounted depth cameras. This skill adds what differs in the config assistant.

A component's frame is its `frame` field. There is no dedicated frame tool: edit the field with `update_machine_config_item` on a machine or `update_fragment_config_item` on a fragment, passing a `frame` object in the patch. The chat's machine or fragment is filled in. First call `read_machine_config` (`read_fragment_config` on a fragment) to find the component's name and its current `frame` (at `components[i].frame`), so you can mirror the existing shape and change only what the user asked for.

- Use one of the four orientation types the builder accepts: `ov_degrees`, `ov_radians`, `euler_angles` or `quaternion`. The `axis_angles` type mentioned in Viam docs turns off the builder for the whole machine.
- To add a frame to a component that has none, pass the full `frame` (at minimum `parent`), writing its keys in the alphabetical order saved configs serialize in: `geometry`, `orientation`, `parent`, `translation`.

Example — place `camera` 100 mm above the world origin, axes aligned with world:
`{ "name": "camera", "patch": { "frame": { "orientation": { "type": "ov_degrees", "value": { "x": 0, "y": 0, "z": 1, "th": 0 } }, "parent": "world", "translation": { "x": 0, "y": 0, "z": 100 } } } }`
