# Object Detection Add-On

Optional vision phase layered on top of the base pick-and-place setup: a depth camera plus a color-based 3D detector let the arm find an object by color and pick it up, instead of running fixed poses. Offered only after the base cycle works, and only if the user has a depth camera (Intel RealSense or Orbbec) mounted on the arm.

## The detection services

Add two vision services directly with `add_machine_config_item` (`item_type: "service"`, `api: "rdk:service:vision"`), named exactly `color-detector` and `object-segmenter` — the segmenter's `detector_name` and the module code reference these names:

- `color-detector` (model `rdk:builtin:color_detector`, built-in — no `module_id`) — finds a 2D blob of the target color:

  ```json
  {
    "camera_name": "<the depth camera's name>",
    "detect_color": "#F40009",
    "label": "can",
    "hue_tolerance_pct": 0.1,
    "segment_size_px": 200
  }
  ```

- `object-segmenter` (model `viam:vision:detections-to-segments`, `module_id: "viam:detections-to-segments"`) — turns those detections into 3D point-cloud objects, each with a center pose and bounding box:

  ```json
  {
    "camera_name": "<the depth camera's name>",
    "detector_name": "color-detector",
    "mean_k": 5,
    "sigma": 0.5,
    "infer_minimum_depth": true
  }
  ```

Ask the user what color to detect and what to call the object; default `detect_color` to Coca-Cola red (`#F40009`) and `label` to `can`. Convert a named color to hex ("Coca-Cola red" → `#F40009`). If detection is noisy, widen `hue_tolerance_pct`; if it picks up specks, raise `segment_size_px` — both on `color-detector`.

## The depth camera

Hardware models and attributes live in `../shared-references/pick-and-place-setup.md` (RealSense and Orbbec sections); the frame in `../shared-references/frame-config.md`. In short:

- **RealSense**: `viam:camera:realsense`, attributes `{"sensors": ["color", "depth"]}`.
- **Orbbec**: `viam:orbbec:astra2`, attributes `{"serial_number": "<from the device>"}` — the serial is required and printed on the camera, so ask the user for it (a fact only they have, like the arm IP).

Both must expose color **and** depth so the segmenter can build point clouds. If a depth camera is already in the machine config (arm-farm machines provisioned with [armfarm-setup](https://github.com/viamrobotics/armfarm-setup) typically have a RealSense named `cam` with a calibrated wrist frame), **reuse it** — do not add a second camera and do not overwrite its frame. Frame for a **new** camera: parent it to the **arm's end** (`parent` = the arm's name, the same attachment the gripper uses), with orientation `ov_degrees` `{"x": 0, "y": 0, "z": 1, "th": <rotation about the lens axis>}`. Ask whether the mount is the standard one for that camera before asking for any measurements. **Every time** you ask — including if you ask again — show the standard UFactory mount in that same message. Emit this image markdown line directly (not in a code block) so it renders inline:

![Standard UFactory camera mount — flange plate with the camera housing attached](https://storage.googleapis.com/ai-assistant-assets/ufactory-standard-mount.webp)

On a standard mount the translation and `th` are known (RealSense `-80, 35, 35` / `th -90`; Orbbec `-75, 10, 35` / `th -90`, see `../shared-references/frame-config.md`); only a non-standard mount needs the user's own flange-to-camera measurements and rotation, which on a bracket is almost always 0, ±90, or 180. Skip that whole mount questionnaire (and do not show this image) when the camera already has a frame. If detections map to the wrong place, the camera frame is what to adjust: a quarter-turn or mirrored miss means the wrong `th` sign, a constant offset means the translation. On an arm-farm camera, do not "fix" it by applying the tutorial standard-mount offsets.

## Vision do-commands (control code)

In this phase the base module is replaced with the vision-enabled listing in `assets/module-template.md` ("Vision-enabled listing") via `run_tool_chain_as_subagent` (see SKILL step 6.4). It adds the segmenter, camera, and arm as dependencies and four actions:

- `find-object` — query only, the arm does not move: answers `{"found": true, "world_position": {"x": …, "y": …, "z": …}}` (the object's center in **world** mm) or `{"found": false}`. Use it to confirm the camera, colors, and frame are right before commanding any motion. **Always use the world frame** — see "World vs local frame" below.
- `go-to-watch` — park the arm at the fixed watch pose (`WATCH_POSE`) so the camera looks down at the workspace from above. Run it **before** the 3D-scene point-cloud / detection confirmation and before `find-object` — after a static cycle the arm is often left at the place pose, so the camera is aimed at that spot instead of the whole table.
- `go-to-detected` — ask the segmenter for objects (`get_object_point_clouds`), take the one closest to the camera, and grasp it. Each object's center comes back in the **camera frame**; an inline module has no `transform_pose`, so the module registers the center as a supplemental transform and asks the motion service for its **world** pose (`get_pose`), then grasps with table-clearance Z floors from `references/workspace-poses.md`. **Preserve the base module's pick-style `PICK_POSE` / `PLACE_POSE`** when installing this listing — read them from the current code (`abs(o_z) > 0.5` → top-down); never infer style from markers, and never leave the listing's default side poses if the static cycle was top-down (or the reverse). **Top-down** (`PICK_POSE` or detected center below **80 mm**): TCP at max(center_z + 60, **60**) with `o_z = -1`, vertical approach. When the user chose top-down (or Step 3.4 recommended it because the object was too short for side), set `OBJECT_HEIGHT_MM` from their standing-height answer and use `center_z = OBJECT_HEIGHT_MM / 2` (not the point-cloud center) — guessing height from the cloud underestimates tall objects and crashes the gripper into them; ask for height before the detection loop if it was never collected. **Side** only when `PICK_POSE` is side and the center is ≥ **80 mm**: horizontal grasp facing the object from the arm base, TCP clamped to that floor. The final run-in is slowed by setting the arm's joint speed via its `set_speed` DoCommand (the xArm driver ignores the motion service's linear speed), then restored.
- `detected-cycle` — `go-to-detected`, then set the object down at the fixed place x/y (`PLACE_POSE`) at the height it was picked from, release, and return to the watch pose. Place **orientation mirrors the actual grasp** (`place_pose_matching_grasp`): a short-object auto top-down pick must place top-down too — never drop with side `PLACE_POSE` orientation after a top-down pick (that rotates the object ~90°).

`go-to-pick`, `go-to-place`, and `go-to-detected` are the single moves; `static-cycle` and `detected-cycle` are the full cycles; `find-object` is the only action that reads without moving.

Resource names come from the module resource's attributes, `{"gripper": "gripper-1", "segmenter": "object-segmenter", "camera": "camera-1", "arm": "arm-1"}` by default; set any that differ — the `arm` and `camera` names in particular, since both are the user's own components. On an arm-farm machine these are typically `gripper`, `cam`, and `arm`. The `segmenter` default is **`object-segmenter`** (matching the service created above) — never invent `segmenter-1`.

## World vs local frame

`get_object_point_clouds` returns each object's center in the **camera** frame. Grasps and `PICK_POSE` / `PLACE_POSE` are in the **world** frame. The module must transform camera → world before returning or moving — the template does this by registering a supplemental `Transform` named `detected_object` parented to the camera, then calling `motion.get_pose(..., destination_frame="world", supplemental_transforms=[...])`.

The machine's **3D scene** shows both for a detection box:

| Field | Meaning | Use for |
|-------|---------|---------|
| **World position** | Center in world mm (arm base at origin) | Compare to `find-object`'s `world_position`; this is the grasp target |
| **Local position** (parent `camera-1`) | Center in the camera frame | Depth/debug only — **never** use as a grasp target |

**Always use world.** After `find-object`, compare `world_position` to the 3D scene's **world position**. Typical table-top z is near the object's height (~15–120 mm). If `find-object` instead returns numbers that match the scene's **local** position (often z ≈ 500+ mm while the object is on the table), the transform is broken — restore the template's supplemental-transform + `get_pose` path, and do not fall back to raw camera-frame centers (including any `hasattr(..., "transform_pose")` shortcut). The response shape must nest under `world_position` (`{"found": true, "world_position": {"x", "y", "z"}}`), not a flat `{x, y, z}`.

## Triggering

Send each action with `call_machine_api`, after a `confirm_and_continue` check for each one that moves the arm — every action but `find-object` (and pin `detected-cycle` into Quick test for convenience only — do not ask them to Execute from the tray). Order: once `ready`, first `{"action": "go-to-watch"}` so the camera looks at the whole workspace (after a static cycle the arm is often left at the place pose, aiming the camera at that spot only); then have the user confirm the point cloud and green detection box in the **3D Scene** (`confirm_and_continue`); then check detection with `{"action": "find-object"}` and confirm `world_position` matches the 3D scene **world** position; then `{"action": "detected-cycle"}` (pick with the same style as the static cycle, then place) or `{"action": "go-to-detected"}` (just grab it). `{"found": false}` or `{"success": false}` means no object of the target color was found — check lighting, the color/tolerance, and that the object is in the camera's view. An unrecognized action returns `{"error": "unknown command"}`.
