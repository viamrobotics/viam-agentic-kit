# Pallet Geometry and Pack Pattern

How the assisted setup turns the user's measurements into a grid of place slots. The module listing in `assets/module-template.md` implements this as `place_pose`. It matches Viam 102's packing math (`place_pose` / `clear_tip` in `palletizer-starter.py`), with box **width and length** as well as height, and a user-defined pallet origin instead of a `pallet` generic component.

All lengths are millimeters. World z = 0 is the table top (`table` obstacle from the UFactory fragment or `edit-obstacle`). The arm base is the world origin. The cable exit on the base plate is the back of that frame: +x points the other way (the direction the arm reaches), +y is to the arm's left when you stand on the cable side and look along +x, and +z is up. The arm can sit on any side of the table; the cable is the reference, not the room.

![UFactory xArm: stand where the cable leaves the base plate. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/ufactory-pick-frame.png)

![Universal Robots: stand where the cable leaves the base. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/ur-pick-frame.png)

![SO-101: stand where the cable leaves the rear of the base plate. Away from the cable is +x (W). To your left is +y (L). Up is +z (H).](https://storage.googleapis.com/ai-assistant-assets/so101-pick-frame.png)

## What the user provides

| Input | Meaning |
| --- | --- |
| Box **H × W × D** | **As the box sits on the pick mark**, not datasheet width/depth. Standing height (H, along z), along world +x / away from the cable / columns (`box_width_mm`), along world +y / to the arm's left / rows (`box_length_mm`). Same as Viam 102's `BOX_H`, `BOX_W`, `BOX_L`. A brick with its long side pointing away from the cable has the long size on +x. Aligned place does not yaw (`theta=0`); `placed-*` cuboids use those same world extents (`dims_mm.x` along +x, `dims_mm.y` along +y). If the box was measured on the wrong edges, swap seating or swap W/L; do not swap the listing's x/y. |
| Pallet **center** `(pallet_x, pallet_y)` | Center of the stacking area in the world frame, measured from the arm base. |
| Pallet **length × width** | Size of the stacking area: length along +x, width along +y. This is the region boxes must fit inside, not necessarily a full industrial pallet. |
| Pallet **thickness** | Height of the surface the first layer sits on. `0` if stacking directly on the table; ~144 for a pallet sitting on the table. That surface is `pallet_top_z`. |
| **Layers** | How many boxes high to stack. |
| **Layer pattern** | `aligned` (same orientation every layer) or `rotate` (odd layers 90°, W/L swapped, gripper `theta=90`, same outer footprint — turned ends land on the layer below). |
| Pick `(pick_x, pick_y)` | Center of where each box waits to be picked (table top, z = 0). |
| **Gripper kind** | Vacuum vs finger, asked in Step 2. Sets `place_gap_mm` (defaults in `references/supported-hardware.md`). |

## Pack pattern

Vacuum cups pack with **no gap**. Finger grippers need a gap so one jaw can descend and `Open()` without hitting the neighbor. The gripper is **centered** on the box it is placing — neighbors only need clearance for one jaw (stock tip thickness) plus a little open room, not two jaws. `place_gap_mm` is `0` for vacuum. A custom finger uses `finger_thickness_mm + 10`. Stock xArm and Robotiq 2F use **35 mm** (a 30 mm gap let the jaw shove the neighbor about 5 mm). Stock SO-101 stays **20 mm**. Defaults live in `references/supported-hardware.md`.

Pitch is box size plus that gap. `n` boxes fit when `n * box + (n - 1) * gap ≤ pallet`, which is:

```
place_gap = 0                                          # vacuum
place_gap = finger_thickness_mm + 10                   # custom finger
# stock named grippers: xArm / Robotiq 2F = 35; SO-101 = 20
pitch_x   = box_width  + place_gap
pitch_y   = box_depth  + place_gap
columns   = floor((pallet_length + place_gap) / pitch_x)
rows      = floor((pallet_width  + place_gap) / pitch_y)
```

When `place_gap` is 0 this is the same as `floor(pallet / box)` (Viam 102). `floor` keeps the grid inside the pallet. If either `columns` or `rows` is 0, the box-plus-gap does not fit — ask the user to enlarge the area, shrink the box, or (finger only) accept a smaller gap; do not start the module.

The leftover margin is split on both sides because the grid is **centered** on `(pallet_x, pallet_y)`:

```
x = pallet_x + (col - (columns - 1) / 2) * pitch_x
y = pallet_y + (row - (rows    - 1) / 2) * pitch_y
```

**2×2 demo zone** is not a fixed 400 × 300 mm when the gripper is a finger tool. Size it to the user's boxes and gap so two-by-two still fits:

```
pallet_length = 2 * box_width  + place_gap
pallet_width  = 2 * box_depth  + place_gap
```

Vacuum + a 200 × 150 mm box still yields 400 × 300 mm. Euro / GMA presets stay the named pallet sizes.

**Layer pattern.** `aligned` (default) uses that grid on every layer. `rotate` turns odd layers 90° (`theta=90`, W/L swapped in the cuboid) and keeps **one** footprint. The turned boxes run across the layer below so their ends land on its outer faces. A swapped copy of the same grid hangs past those faces (wide rectangle crossed with a tall one).

**2×2 demo + rotate** is a log-cabin frame, two boxes a layer, not a filled 2×2 in both orientations:

```
long    = max(W, D)
short   = min(W, D)
opening = max(place_gap, long - 2 * short)
side    = 2 * short + opening
```

If W ≥ D (long edge along +x): `columns = 1`, `rows = 2`, `rot_columns = 2`, `rot_rows = 1`. Otherwise swap those pairs. Pallet length and width are both `side`.

```
Even, theta 0 (long along +x)     Odd, theta 90
  [========]                         [#      #]
                                     [#      #]
  [========]                         [#      #]
```

Same outer square. The turned bricks' ends sit on the rails; the center stays open. A 75 × 25 mm brick with `place_gap = 0` is a 75 mm square, flush. A 30 mm gap makes an 80 mm square (the 75 mm turned edge sits 2.5 mm inside each outer face). The xArm / Robotiq 2F stock 35 mm gap makes an 85 mm square (`2 * 25 + 35`), and that turned edge sits 5 mm inside each outer face, still on the rails. The listing spreads the two rails out to those faces (`_stack_span` / `_axis_centers`); do not pack them tight in the middle or the turned box hangs past them. Do not shrink the opening below `place_gap_mm` to make the turned edge flush — the jaw still has to pass between the rails.

**Custom / Euro / GMA + rotate** keeps the pallet. Odd counts fit inside the even-layer span, not the empty margin around it:

```
span_x = columns * W + (columns - 1) * place_gap
span_y = rows    * D + (rows    - 1) * place_gap
rot_columns = floor((span_x + place_gap) / (D + place_gap))
rot_rows    = floor((span_y + place_gap) / (W + place_gap))
```

If either rotated count is 0, do not start the module — enlarge the area or fall back to aligned. Slot total is the sum over layers (even layers use `columns×rows`, odd layers use `rot_columns×rot_rows` after that fit). The listing clamps a too-large odd grid to this span, so a swapped 2×2 cannot grow a plus sign.

`place_pose(i, cx, cy, top)` in the listing returns `(x, y, z_tip, z_center, theta)`. `z_tip` is the gripper TCP (`fingertip_offset_mm` above the box center). `self.placed` stores **centers**. Slot progress is written to `$VIAM_MODULE_DATA/palletizing-placed.json` and each center is published to the `workcell-scene` world state store so a save/restart does not send the next `place` back to slot 0. `pack` fills **remaining** slots; it does not clear that list.

Slot `i` (0-based, filled in order) walks layers when `rotate` can change the per-layer count. For **aligned**:

```
per_layer = columns * rows
layer, slot = i // per_layer, i % per_layer
col, row    = slot % columns, slot // columns
```

That is the same indexing as Viam 102 (`place_pose` in the course starter). Rotate uses `_layer_spec` in the listing instead.

## Grasp height (top-down)

Palletizing uses a **top-down** grasp: gripper axis straight down (`o_x=0, o_y=0, o_z=-1, theta=0`). The TCP sits `fingertip_offset_mm` above the grasp band (the box center) so the fingertips reach mid-height while the gripper body clears the table. TCP z must stay ≥ `min_tcp_z_mm` or the planner hits `table` / the gripper body.

Patch both attributes on the module service (JSON numbers). Do not rewrite the listing. Family defaults (`references/supported-hardware.md`):

| Family | `fingertip_offset_mm` | `min_tcp_z_mm` |
| --- | --- | --- |
| UFactory | `60` | `60` |
| Universal Robots (Robotiq 2F) | `40` | `50` |
| SO-101 | `30` | `40` |

Do **not** raise these to dodge `case-gripper` vs `held` on `release-pick`. That IK is held-cuboid overlap (see below), not a too-low TCP. Inventing `150` lifts the jaws off a short box.

**Pick** (box sitting on the table):

```
z_center = box_height / 2
z_tcp    = max(z_center + fingertip_offset_mm, min_tcp_z_mm)
```

**Place** (box `i` on the pallet):

```
z_center = pallet_top_z + (layer + 0.5) * box_height
z_tcp    = max(z_center + fingertip_offset_mm, min_tcp_z_mm)
```

Viam 102's vacuum gripper puts the **tip on top of the box** (`z_tip = top + (layer + 1) * box_h`). This listing puts the **TCP above the box center** by the fingertip offset. `self.placed` still stores **centers**, matching 102 — obstacle cuboids are then the right height.

## Suggested pallet sizes

Collaborative arms often cannot cover a full industrial pallet in front of the base. Prefer a stacking **zone** that fits the family reach envelope (`references/supported-hardware.md`). Warn on Euro/GMA; do not overwrite the user's measured numbers.

| Option | Length × width (mm) | Typical grid with a 200 × 150 box |
| --- | --- | --- |
| 2×2 demo zone | `2*W + gap` × `2*D + gap` (aligned). Rotate: square `2*short + max(gap, long - 2*short)` | Aligned always 2 × 2. Vacuum aligned: 400 × 300. xArm/2F finger (35 mm gap): 435 × 335. SO-101 (20 mm): 420 × 320. Rotate: two boxes a layer on that square (75 × 25, gap 0 → 75 mm; gap 30 → 80 mm; xArm stock 35 mm → 85 mm). |
| Euro pallet | 1200 × 800 | Vacuum 6 × 5; finger fewer columns/rows — warn: likely out of reach |
| GMA pallet | 1219 × 1016 | Vacuum 6 × 6; finger fewer — warn: likely out of reach |
| Custom | user-measured | compute with the formula above |

## Pallet obstacle

The pallet is a standalone `viam:obstacle-pack:obstacle` box so it appears in the 3D scene and the planner will not drive through it. Load **`edit-obstacle`** for the two-call create (geometries, then `frame`).

Example for a 400 × 300 × 144 mm pallet centered at (300, 150):

```json
{
  "geometries": [
    {
      "label": "pallet",
      "type": "box",
      "x": 400,
      "y": 300,
      "z": 144
    }
  ]
}
```

Frame: `parent: "world"`, translation = pallet **center** `{ "x": 300, "y": 150, "z": 72 }` (`z` is `pallet_thickness / 2`), orientation `ov_degrees` with `(0, 0, 1)` and `th: 0`. Substitute the user's size and center. If `pallet_thickness` is 0 (stacking on the table), **do not** add a pallet obstacle — the table already occupies z ≤ 0.

The `place-marker` sphere (fragment variable or `edit-obstacle`) is only a visual hint at the pallet center on the pallet top (`z = pallet_top_z + 15`). It is not the stacking surface.

## Held and placed boxes (world state store)

Config obstacles (table, walls, pallet) are already in the frame system. Placed boxes are **not** — they appear at runtime. This skill requires Viam's existing `rdk:service:world_state_store` model `viam:workcell-components:workcell-scene` (registry module `viam:workcell-components`). Default service name `workcell-scene`. The inline module is **generic only** — it does not implement a world state store.

Each successful `place` publishes a cuboid labeled `placed-N` on that store (`DoCommand` `apply_events`). `clear` removes those `placed-*` labels only — it must not `clear` the whole scene (that would wipe pallet / pick-station visuals if they are already on the store). The 3D scene streams those transforms. Cuboids are world-axis-aligned: `dims_mm.x` = along +x (`box_width_mm`), `dims_mm.y` along +y (`box_length_mm`), `theta=0` (rotate layers swap the two extents instead of yawing the visual). If a physical box is ~90° off those extents, the pick-mark seating does not match the measured +x/+y — reseat it relative to the cable, or swap W/L; do not swap x/y in `_box_item`. Do not require a camera to check this. Motion does **not** read store transforms as WorldState (those frames may be named `placed-0`, which motion rejects). The listing passes cuboids from `self.placed` with `reference_frame="world"` on **every** move, including the final descent onto a slot. Labels are un-namespaced (`placed-0`, not `palletizer/placed-0`) so workcell-scene's poll loop does not reap them.

That is what turns a repeat into an occupied slot into a **motion-planning error** instead of ramming the stack. The held (carried) box is **not** in the store — it is added only on **carry** moves (`hold-pick` lift, `pick` lift, `place` carry), in the gripper frame entirely **distal** to the fingertip plane: center at `(0, 0, fingertip_offset_mm + box_h/2)` so the cuboid does not overlap `case-gripper`. Omit the held box on the final descent (`release-pick` and `place`) — at the grasp pose it occupies the gripper body and the destination. Do **not** omit the placed-box WorldState on that descent. Do **not** raise `fingertip_offset_mm` / `min_tcp_z_mm` to dodge `case-gripper` vs `held`.

Do **not** add `viam:workcell-components:pallet` or `pick-station` for this skill. Those are visualization generics whose frame origin is a bounding-box centroid. Pallet collision stays the `viam:obstacle-pack:obstacle` named `pallet`. If a `workcell-scene` already exists with `component_names` listing a workcell pallet, reuse that service and leave `component_names` alone — extra pallet slats in the store are skipped when building WorldState (`placed-*` only).

Slot progress is also written to `$VIAM_MODULE_DATA/palletizing-placed.json` so a save/restart can rebuild the store. `pack` fills **remaining** slots; it does not clear that list.

## Reach

Target poses must stay inside the arm's envelope (`../shared-references/obstacle-setup.md`). If `hold-pick`, `release-pick`, or `go-to-pallet` fails to plan, the pallet or pick mark is too far, too close, or blocked — fix the measurements before `place` / `pack`.
