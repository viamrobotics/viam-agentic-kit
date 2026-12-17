# Palletizer Module Template

The Python inline module that picks a box from a fixed station and stacks it onto a user-defined pallet. The agent creates this in step 3 after the gripper, workspace, pallet obstacle, box size, and pallet/pick locations are in place.

The listing follows the Viam 102 `Palletizer` service (`viam-102/exercises/course-files/palletizer-starter.py`): the **module contract** (`validate_config`, `new`, `do_command`) first, then the verbs (`pick`, `place`, `pack`), then motion and pack-pattern helpers. Differences from the course starter: no simulated pick-station / pack-sequencer / pallet generic component — pick pose, pallet origin, box HxWxD, and the grid come from **validated config attributes**; grasp height uses `fingertip_offset_mm` / `min_tcp_z_mm` attributes (family defaults in `references/supported-hardware.md`); pack pitch uses `place_gap_mm` (`0` for vacuum, stock finger defaults in that same file). Each placed box is published onto an **existing** world state store (`viam:workcell-components:workcell-scene`) via `apply_events`. Inline modules only register a generic service — this file does not implement a world state store. `place` and `pack` are complete (the course leaves those as stubs for the learner).

## How to create the module

1. Create a Python inline module with `create_machine_inline_module`.
2. Record the two values inside `ModelFamily(...)` in the generated `MODEL` line, then replace the whole skeleton with the listing below, unchanged except for substituting those two values in place of `REPLACE_WITH_GENERATED_PREFIX` and `REPLACE_WITH_GENERATED_NAME` on the **one** `ModelFamily(...)` line. The generated class name is normally `MyGenericService`, matching the listing; if it differs, keep the generated name. Every other character of the listing — docstring, comments, constants, method bodies — must match exactly.
3. Add or reuse the registry world state store `viam:workcell-components:workcell-scene` (name `workcell-scene` unless one already exists). Keep the `viam_workcell-components` module on `latest` (0.7.0 and later register `workcell-scene`). Patch the generic service attributes, including `world_state_store` set to that service's name. `validate_config` rejects a missing store name. Do **not** add a second model to this listing, and do **not** add `{prefix}:{name}:world-state-store`.
4. Confirm `attributes.gripper` is the **real** gripper on the chosen arm (`viam:ufactory:gripper`, a Robotiq 2F or vacuum/epick from the search, or `devrel:so101:gripper` — usually `gripper-1` or `so101-gripper`) — never `table`, markers, `pallet`, walls, or any other obstacle (`rdk:builtin:obstacle`, leftover `viam:obstacle-pack:obstacle`, or leftover `erh:vmodutils:obstacle`). The generated skeleton often pre-fills `gripper` with the first gripper-API component (a leftover fragment obstacle such as `table`) plus leftover `arm` / `camera` / `vision` keys — **replace the entire attributes object** with the palletizer set. Also patch `fingertip_offset_mm`, `min_tcp_z_mm`, `place_gap_mm` (`0` vacuum, or the finger default from `references/supported-hardware.md`), `layer_pattern` (`aligned` or `rotate`), and `rot_columns` / `rot_rows` (same as `columns` / `rows` when aligned).

## DoCommand verbs

The caller's JSON names a verb with `command`, matching Viam 102 (not the pick-and-place skill's `action` key):

| Payload | What it does |
| --- | --- |
| `{"command": "status"}` | Report resolved resources, `boxes_packed`, and the **next** slot xyz |
| `{"command": "clear"}` | Empty the pack list (memory, `placed-*` cuboids on the world state store, and `$VIAM_MODULE_DATA/palletizing-placed.json`). Does not move physical boxes. Does **not** `clear` the whole scene (would wipe pallet / pick-station visuals). |
| `{"command": "go-to-pick"}` | Preview the pick pose (open, descend, grab empty air, lift) |
| `{"command": "hold-pick"}` | Grab a box at the pick mark and hold it up so the user can tape the table under it |
| `{"command": "release-pick"}` | Lower the held box onto the pick mark, open, lift away |
| `{"command": "go-to-pallet"}` | Hover above the **next** slot (not always slot 0) |
| `{"command": "pick"}` | Pick the next box at the pick mark |
| `{"command": "place"}` | Pick and stack the next slot. Returns `slot` / `x` / `y` / `z`. |
| `{"command": "pack"}` | `place` remaining slots. Does **not** clear — would re-drive slot 0 into a box already there. |

`call_machine_api` wraps that payload as `request.command`. Pin with `add_to_quick_test` for convenience only.

## Complete listing

Copy this listing exactly; the only permitted edits are the two `REPLACE_WITH_GENERATED_*` substitutions in the `ModelFamily(...)` line (and the generic class name, only if the editor generated a different one). Attribute **values** are set on the module service in config, not by editing this file.

```python
"""Palletizing inline module for the assisted setup.

Structured like Viam 102's Palletizer generic service: the contract methods
first (validate_config, new, do_command), then pick / place / pack, then
motion and pack-pattern helpers. Pick pose, pallet origin, box HxWxD, and
the grid are validated configuration attributes.

Each placed box is published as a cuboid on the configured world state
store (viam:workcell-components:workcell-scene) via apply_events. Motion
passes those same cuboids as WorldState obstacles — including on the
final descent — so a repeat into an occupied slot fails planning instead
of ramming the stack. This file does not implement a world state store;
inline modules only register a generic service.

Status: assembled from the Viam 102 starter and the assisted-setup
inline-module template. Grasp height uses fingertip_offset_mm /
min_tcp_z_mm attributes (family defaults in supported-hardware.md).
Pack pitch uses place_gap_mm (0 for vacuum; finger stock defaults
in supported-hardware.md). layer_pattern aligned keeps every
layer the same. rotate turns odd layers 90 degrees (theta=90,
W/L swapped) but keeps one footprint: the turned boxes run
across the layer below so their ends land on its outer faces
(log-cabin), instead of a swapped grid that hangs past them.
Held-box WorldState hangs distal to the fingertip
plane; release-pick and the final place descent omit it so the
planner does not report case-gripper vs held.

Usage: in the inline module editor, keep the class name and MODEL line the
editor generated and bring in everything else. Resource names and the pack
pattern come from the module resource's attributes.
"""

import asyncio
import json
import os
from typing import ClassVar, Mapping, Optional, Sequence, Tuple, cast

from typing_extensions import Self
from viam.components.gripper import Gripper
from viam.proto.app.robot import ComponentConfig
from viam.proto.common import (
    GeometriesInFrame,
    Geometry,
    Pose,
    PoseInFrame,
    RectangularPrism,
    ResourceName,
    Vector3,
    WorldState,
)
from viam.resource.base import ResourceBase
from viam.resource.easy_resource import EasyResource
from viam.resource.types import Model, ModelFamily
from viam.services.generic import Generic as GenericService
from viam.services.motion import MotionClient
from viam.services.worldstatestore import WorldStateStore
from viam.utils import ValueTypes, struct_to_dict

# --- Default dependency names -------------------------------------------------
DEFAULT_GRIPPER_NAME = "gripper-1"
DEFAULT_WORLD_STATE_STORE_NAME = "workcell-scene"

# Top-down grasp: TCP sits fingertip_offset_mm above the box center so the
# fingertips reach mid-height. TCP must stay at least min_tcp_z_mm above the
# table (world z = 0) or the gripper body / wrist links hit the table.
# Family defaults (patch on the module service; do not edit this listing):
#   UFactory 60 / 60, Universal Robots 40 / 50, SO-101 30 / 40.
DEFAULT_FINGERTIP_OFFSET_MM = 60.0
DEFAULT_MIN_TOP_DOWN_TCP_Z_MM = 60.0
DEFAULT_PLACE_GAP_MM = 0.0  # vacuum / touching; finger defaults in supported-hardware.md
DEFAULT_LAYER_PATTERN = "aligned"
APPROACH_MM = 100.0  # standoff above a grasp/place pose before descending
LIFT_MM = 150.0  # extra carrying height above the TCP after grasping
PLACED_FILENAME = "palletizing-placed.json"
PLACED_LABEL_PREFIX = "placed-"


def down_pose(x, y, z, theta=0) -> Pose:
    """A target pose at (x, y, z) with the tool pointing straight down."""
    return Pose(x=x, y=y, z=z, o_x=0, o_y=0, o_z=-1, theta=theta)


def _positive_number(attrs, key):
    value = attrs.get(key)
    if value is None or value <= 0:
        raise ValueError(f"{key} must be greater than zero")
    return value


def _positive_whole(attrs, key):
    value = attrs.get(key)
    if value is None or value < 1 or value != int(value):
        raise ValueError(f"{key} must be a positive whole number")
    return int(value)


def _non_negative_number(attrs, key):
    value = attrs.get(key)
    if value is None or value < 0:
        raise ValueError(f"{key} must be zero or greater")
    return value


def _required_number(attrs, key):
    value = attrs.get(key)
    if value is None:
        raise ValueError(f"{key} is required")
    return value


# IMPORTANT: keep the class name and MODEL line your inline editor generated.
# The platform uses those auto-generated values to identify your module, and
# changing them breaks it. The ModelFamily below is a placeholder.
class MyGenericService(GenericService, EasyResource):
    MODEL: ClassVar[Model] = Model(
        ModelFamily("REPLACE_WITH_GENERATED_PREFIX", "REPLACE_WITH_GENERATED_NAME"),
        "generic-service",
    )

    # ---------------------------------------------------------------- contract
    # validate_config declares what this service needs; new receives it.

    @classmethod
    def new(
        cls, config: ComponentConfig, dependencies: Mapping[ResourceName, ResourceBase]
    ) -> Self:
        """This method creates a new instance of this Generic service."""
        self = super().new(config, dependencies)
        attrs = struct_to_dict(config.attributes)

        self.gripper_name = attrs.get("gripper", DEFAULT_GRIPPER_NAME)
        self.gripper = cast(
            Gripper, dependencies[Gripper.get_resource_name(self.gripper_name)]
        )
        self.motion = cast(
            MotionClient, dependencies[MotionClient.get_resource_name("builtin")]
        )
        self.wss_name = attrs.get(
            "world_state_store", DEFAULT_WORLD_STATE_STORE_NAME
        )
        self.world_state_store = cast(
            WorldStateStore,
            dependencies[WorldStateStore.get_resource_name(self.wss_name)],
        )

        # The pattern now comes from configuration. Counts are converted
        # with int() because JSON numbers are floats.
        self.columns = int(attrs["columns"])
        self.rows = int(attrs["rows"])
        self.layers = int(attrs["layers"])
        self.box_w = float(attrs["box_width_mm"])
        self.box_l = float(attrs["box_length_mm"])
        self.box_h = float(attrs["box_height_mm"])
        self.pick_x = float(attrs["pick_x"])
        self.pick_y = float(attrs["pick_y"])
        self.pallet_x = float(attrs["pallet_x"])
        self.pallet_y = float(attrs["pallet_y"])
        self.pallet_top_z = float(attrs["pallet_top_z"])
        self.fingertip_offset_mm = float(
            attrs.get("fingertip_offset_mm", DEFAULT_FINGERTIP_OFFSET_MM)
        )
        self.min_tcp_z_mm = float(
            attrs.get("min_tcp_z_mm", DEFAULT_MIN_TOP_DOWN_TCP_Z_MM)
        )
        self.place_gap_mm = float(
            attrs.get("place_gap_mm", DEFAULT_PLACE_GAP_MM)
        )
        self.layer_pattern = str(
            attrs.get("layer_pattern") or DEFAULT_LAYER_PATTERN
        )
        if self.layer_pattern not in ("aligned", "rotate"):
            raise ValueError("layer_pattern must be aligned or rotate")
        self.rot_columns = int(attrs.get("rot_columns", self.columns))
        self.rot_rows = int(attrs.get("rot_rows", self.rows))

        # Slot progress is persisted: a save/reconfigure constructs a new
        # instance, and pack() must not rewind to slot 0 onto a real box.
        self.placed = []
        self._scene_synced = False
        self._load_placed()
        return self

    @classmethod
    def validate_config(
        cls, config: ComponentConfig
    ) -> Tuple[Sequence[str], Sequence[str]]:
        """Tell viam-server what this service needs before it starts.

        Returns two lists: required dependencies, then optional ones.
        viam-server calls the constructor only after every required
        resource is up and healthy.
        """
        attrs = struct_to_dict(config.attributes)
        gripper_name = attrs.get("gripper", DEFAULT_GRIPPER_NAME)
        wss_name = attrs.get("world_state_store")
        if not wss_name:
            raise ValueError("world_state_store is required")
        wss_name = str(wss_name)

        _positive_whole(attrs, "columns")
        _positive_whole(attrs, "rows")
        _positive_whole(attrs, "layers")
        _positive_number(attrs, "box_width_mm")
        _positive_number(attrs, "box_length_mm")
        _positive_number(attrs, "box_height_mm")
        _required_number(attrs, "pick_x")
        _required_number(attrs, "pick_y")
        _required_number(attrs, "pallet_x")
        _required_number(attrs, "pallet_y")
        pallet_top = attrs.get("pallet_top_z")
        if pallet_top is None or pallet_top < 0:
            raise ValueError("pallet_top_z must be zero or greater")
        if "fingertip_offset_mm" in attrs:
            _positive_number(attrs, "fingertip_offset_mm")
        if "min_tcp_z_mm" in attrs:
            _positive_number(attrs, "min_tcp_z_mm")
        if "place_gap_mm" in attrs:
            _non_negative_number(attrs, "place_gap_mm")
        pattern = attrs.get("layer_pattern", DEFAULT_LAYER_PATTERN)
        if pattern not in ("aligned", "rotate"):
            raise ValueError("layer_pattern must be aligned or rotate")
        if "rot_columns" in attrs:
            _positive_whole(attrs, "rot_columns")
        if "rot_rows" in attrs:
            _positive_whole(attrs, "rot_rows")

        req_deps = [gripper_name, "rdk:service:motion/builtin", wss_name]
        return req_deps, []

    async def do_command(
        self,
        command: Mapping[str, ValueTypes],
        *,
        timeout: Optional[float] = None,
        **kwargs,
    ) -> Mapping[str, ValueTypes]:
        """Route every command a caller sends to this service.

        The caller's JSON arrives as `command`, a dict; the dict you
        return goes back to the caller as JSON. Each verb routes to a
        method. Unknown verbs get an error dict, never a stack trace.
        """
        verb = command.get("command")

        if verb == "status":
            return await self.status()

        if verb == "clear":
            await self.clear_placed()
            return {"cleared": True}

        if verb == "go-to-pick":
            await self.go_to_pick()
            return {"success": True}

        if verb == "go-to-pallet":
            await self.go_to_pallet()
            return {"success": True}

        try:
            if verb == "hold-pick":
                await self.hold_pick()
                return {"success": True}

            if verb == "release-pick":
                await self.release_pick()
                return {"success": True}

            if verb == "pick":
                return {"picked": await self.pick()}

            if verb == "place":
                return await self.place()

            if verb == "pack":
                return {"placed": await self.pack()}
        except RuntimeError as exc:
            self.logger.warning(str(exc))
            return {"error": str(exc)}

        self.logger.warning(f"unknown command: {verb}")
        return {"error": f"unknown command: {verb}"}

    async def status(self):
        """Report each resource this service resolved, and the count."""
        await self._ensure_scene()
        total = self._slot_total()
        seq = len(self.placed)
        nxt = None
        if seq < total:
            cx, cy, top = self.pallet_origin()
            x, y, _z_tip, z_box, theta = self.place_pose(seq, cx, cy, top)
            nxt = {"slot": seq, "x": x, "y": y, "z": z_box, "theta": theta}
        store_ok = "ok" if self.world_state_store is not None else "missing"
        return {
            "resources": {
                self.gripper_name: "ok" if self.gripper is not None else "missing",
                "builtin": "ok" if self.motion is not None else "missing",
                self.wss_name: store_ok,
            },
            "boxes_packed": seq,
            "slots": total,
            "next": nxt,
            "place_gap_mm": self.place_gap_mm,
            "layer_pattern": self.layer_pattern,
            "world_state_store": self.wss_name,
        }

    # ------------------------------------------------------------ the verbs

    def pick_tcp_z(self) -> float:
        """TCP z for a top-down grasp of a box sitting on the table (z = 0)."""
        return max(self.box_h / 2 + self.fingertip_offset_mm, self.min_tcp_z_mm)

    async def go_to_pick(self) -> None:
        """Open, approach, descend, grab empty air, then raise clear."""
        z_tcp = self.pick_tcp_z()
        await self.open_gripper()
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp + APPROACH_MM),
            await self.obstacles(),
        )
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp),
            await self.obstacles(),
        )
        await self.grab(expect_holding=False)
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp + LIFT_MM),
            await self.obstacles(),
        )

    async def hold_pick(self) -> None:
        """Grab the box at the pick mark and hold it up for an exact tape mark."""
        z_tcp = self.pick_tcp_z()
        await self.open_gripper()
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp + APPROACH_MM),
            await self.obstacles(),
        )
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp),
            await self.obstacles(),
        )
        if not await self.grab(expect_holding=True):
            raise RuntimeError("grab failed — is a box at the pick mark?")
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp + LIFT_MM),
            await self.obstacles(held=True),
        )

    async def release_pick(self) -> None:
        """Lower the held box onto the pick mark, open, and lift away.

        Omit the held cuboid on this descent — at the grasp pose it
        overlaps case-gripper (and the table), the same reason place
        omits held on the final descent. Do not raise
        fingertip_offset_mm / min_tcp_z_mm to dodge that IK error.
        """
        z_tcp = self.pick_tcp_z()
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp),
            await self.obstacles(),
        )
        await self.open_gripper()
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, z_tcp + LIFT_MM),
            await self.obstacles(),
        )

    async def go_to_pallet(self) -> None:
        """Hover above the next slot so the user can see where place will go."""
        cx, cy, top = self.pallet_origin()
        seq = len(self.placed)
        x, y, z_tip, _z_box, theta = self.place_pose(seq, cx, cy, top)
        await self.open_gripper()
        await self.move_gripper(
            down_pose(x, y, self.clear_tip(z_tip), theta),
            await self.obstacles(),
        )

    async def pick(self, seq=0):
        """Pick the box at the pick mark and lift it clear.

        Complete, matching Viam 102's pick as a template: approach,
        descend, grab, then lift with the held-box obstacle attached.
        There is no pick-station component — the pose comes from attributes.
        """
        z_tcp = self.pick_tcp_z()
        home = down_pose(self.pick_x, self.pick_y, z_tcp + APPROACH_MM)
        grasp = down_pose(self.pick_x, self.pick_y, z_tcp)
        await self.open_gripper()
        await self.move_gripper(home, await self.obstacles())
        await self.move_gripper(grasp, await self.obstacles())
        if not await self.grab(expect_holding=True):
            return False
        await self.move_gripper(
            down_pose(self.pick_x, self.pick_y, self.clear_tip(z_tcp)),
            await self.obstacles(held=True),
        )
        return True

    async def place(self):
        """One full pick-and-place of the next box onto the pallet.

        Pallet origin, slot from place_pose, pick, carry above the slot
        with the held box, descend with placed-box WorldState (not the
        held box), release, record the box CENTER (not the TCP) and
        publish that cuboid to the world state store.
        """
        cx, cy, top = self.pallet_origin()
        seq = len(self.placed)
        if seq >= self._slot_total():
            raise RuntimeError("pallet is full; send {\"command\": \"clear\"} first")
        x, y, z_tip, z_box, theta = self.place_pose(seq, cx, cy, top)

        if not await self.pick(seq):
            raise RuntimeError("grab failed — is a box at the pick mark?")

        await self.move_gripper(
            down_pose(x, y, self.clear_tip(z_tip), theta),
            await self.obstacles(held=True),
        )
        # Placed boxes stay in WorldState so a repeat into an occupied
        # slot is a planning error. Omit the held box here — it occupies
        # the empty destination and would early-collide with itself.
        await self.move_gripper(
            down_pose(x, y, z_tip, theta),
            await self.obstacles(),
        )
        await self.open_gripper()
        await self.move_gripper(
            down_pose(x, y, self.clear_tip(z_tip), theta),
            await self.obstacles(),
        )

        # Store the box CENTER (z_center from place_pose), not a TCP-derived
        # height — min_tcp_z_mm clamp must not flatten layers or slots.
        self.placed.append((x, y, z_box))
        self._save_placed()
        await self._publish_placed(seq, x, y, z_box)
        return {
            "slot": seq,
            "x": x,
            "y": y,
            "z": z_box,
            "boxes_packed": len(self.placed),
        }

    async def pack(self):
        """Fill remaining slots. Does not clear — that would re-place slot 0."""
        total = self._slot_total()
        while len(self.placed) < total:
            await self.place()
        return len(self.placed)

    async def clear_placed(self):
        """Drop pack progress and remove only this module's placed-* cuboids."""
        existing = await self._scene_labels()
        self.placed = []
        self._save_placed()
        for label in existing:
            if not str(label).startswith(PLACED_LABEL_PREFIX):
                continue
            await self._scene_remove(str(label))
        self._scene_synced = True

    # --------------------------------------------------------------- motion

    async def move_gripper(self, pose, obstacles=None):
        """Move the gripper frame to `pose`, routing around `obstacles`.

        Name the gripper, not the arm: the fingertips hang below the flange,
        so moving the arm to `pose` puts the grasp below the target.
        """
        destination = PoseInFrame(reference_frame="world", pose=pose)
        return await self.retry(
            "move",
            lambda: self.motion.move(
                component_name=self.gripper_name,
                destination=destination,
                world_state=obstacles,
                extra={"timeout": 15.0},
                timeout=120,
            ),
        )

    async def open_gripper(self) -> None:
        """Open the gripper. Open waits for the jaw move to finish."""
        await self.gripper.open()

    async def grab(self, *, expect_holding: bool) -> bool:
        """Close the gripper. Grab waits for the jaw move and returns success."""
        got = await self.gripper.grab()
        if not expect_holding:
            return True
        return bool(got)

    def _placed_label(self, i) -> str:
        return f"{PLACED_LABEL_PREFIX}{i}"

    def _box_item(self, i, x, y, z):
        """Wire-format box for workcell-scene apply_events.

        Axis-aligned in world: dims_mm.x is along +x (box_w / columns),
        dims_mm.y along +y (box_l / rows). Rotate layers swap those
        extents via _box_xy_mm; keep theta 0 here so a yaw-aware
        renderer does not double-rotate. If a physical box looks 90° off
        these extents, the pick-mark seating does not match box_w/box_l
        — do not swap x and y in this payload.
        """
        label = self._placed_label(i)
        bw, bl = self._box_xy_mm(i)
        return {
            "type": "box",
            "label": label,
            "parent_frame": "world",
            "pose": {
                "x": x,
                "y": y,
                "z": z,
                "ox": 0.0,
                "oy": 0.0,
                "oz": 1.0,
                "theta": 0.0,
            },
            "dims_mm": {"x": bw, "y": bl, "z": self.box_h},
            "color": {"r": 210.0, "g": 160.0, "b": 70.0},
            "opacity": 0.9,
        }

    def _placed_obstacle_frame(self, i, x, y, z) -> GeometriesInFrame:
        pose = Pose(x=x, y=y, z=z, o_x=0, o_y=0, o_z=1, theta=0)
        bw, bl = self._box_xy_mm(i)
        return GeometriesInFrame(
            reference_frame="world",
            geometries=[
                Geometry(
                    center=pose,
                    box=RectangularPrism(
                        dims_mm=Vector3(x=bw, y=bl, z=self.box_h)
                    ),
                    label=self._placed_label(i),
                )
            ],
        )

    async def _scene_labels(self):
        """Labels currently in the world state store (empty on failure)."""
        try:
            result = await self.world_state_store.do_command({"command": "list"})
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(f"world state store list failed: {exc}")
            return set()
        items = result.get("items") or []
        labels = set()
        for item in items:
            if isinstance(item, dict) and item.get("label"):
                labels.add(str(item["label"]))
        return labels

    async def _scene_remove(self, label: str) -> None:
        try:
            await self.world_state_store.do_command(
                {"command": "remove", "label": label}
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(f"world state store remove {label}: {exc}")

    async def _publish_placed(self, i, x, y, z, existing=None) -> None:
        """Add or update placed-i on the world state store. Never scene-wide clear."""
        label = self._placed_label(i)
        if existing is None:
            existing = await self._scene_labels()
        kind = "updated" if label in existing else "added"
        try:
            await self.world_state_store.do_command(
                {
                    "command": "apply_events",
                    "events": [
                        {
                            "kind": kind,
                            "label": label,
                            "item": self._box_item(i, x, y, z),
                        }
                    ],
                }
            )
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(f"world state store apply_events {label}: {exc}")

    async def _ensure_scene(self) -> None:
        """Republish persisted boxes after a restart; drop leftover placed-* labels."""
        if self._scene_synced:
            return
        existing = await self._scene_labels()
        for i, (x, y, z) in enumerate(self.placed):
            await self._publish_placed(i, x, y, z, existing=existing)
        keep = {self._placed_label(i) for i in range(len(self.placed))}
        for label in existing:
            if str(label).startswith(PLACED_LABEL_PREFIX) and str(label) not in keep:
                await self._scene_remove(str(label))
        self._scene_synced = True

    async def obstacles(self, held=False):
        """Planner extras from placed boxes (plus a held box).

        Config obstacles (table, walls, pallet) are already in the frame
        system. Placed boxes are runtime cuboids: published to the world
        state store for the 3D scene, and passed here as WorldState from
        self.placed with reference_frame world. Do not pass store
        transforms — workcell-scene may name the label (placed-0) as
        the frame, which motion rejects with "frame with name
        placed-0 not in frame system", and list_uuids may return nil.

        With held=True the carried box hangs in the gripper frame
        entirely distal to the fingertip plane (center at
        fingertip_offset_mm + box_h/2) so it does not overlap
        case-gripper. Omit held on the final descent (release-pick
        and place) — at the grasp pose the cuboid would occupy the
        gripper body and the destination.
        """
        await self._ensure_scene()
        obs = []
        for i, (x, y, z) in enumerate(self.placed):
            obs.append(self._placed_obstacle_frame(i, x, y, z))
        if held:
            obs.append(
                GeometriesInFrame(
                    reference_frame=self.gripper_name,
                    geometries=[
                        Geometry(
                            center=Pose(
                                x=0,
                                y=0,
                                z=self.fingertip_offset_mm + self.box_h / 2,
                                o_x=0,
                                o_y=0,
                                o_z=1,
                                theta=0,
                            ),
                            box=RectangularPrism(
                                dims_mm=Vector3(
                                    x=self.box_w, y=self.box_l, z=self.box_h
                                )
                            ),
                            label="held",
                        )
                    ],
                )
            )
        return WorldState(obstacles=obs) if obs else None

    # ------------------------------------------------------- pattern geometry

    def pallet_origin(self):
        """(cx, cy, z) of the pallet-top center — Viam 102's pallet_top, from attributes."""
        return self.pallet_x, self.pallet_y, self.pallet_top_z

    def _pattern_key(self):
        """Identify the grid so a resized pallet does not reuse old slot xyz."""
        return [
            self.columns,
            self.rows,
            self.layers,
            float(self.box_w),
            float(self.box_l),
            float(self.box_h),
            float(self.pallet_x),
            float(self.pallet_y),
            float(self.pallet_top_z),
            float(self.place_gap_mm),
            self.layer_pattern,
            "inwards",
            int(self.rot_columns),
            int(self.rot_rows),
        ]

    def _placed_path(self):
        root = os.environ.get("VIAM_MODULE_DATA") or "."
        return os.path.join(root, PLACED_FILENAME)

    def _load_placed(self):
        """Restore slot progress after a process restart or resource replace."""
        path = self._placed_path()
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            self.placed = []
            return
        if not isinstance(data, dict) or data.get("key") != self._pattern_key():
            self.placed = []
            return
        boxes = data.get("placed") or []
        restored = []
        for item in boxes:
            if not isinstance(item, (list, tuple)) or len(item) != 3:
                self.placed = []
                return
            restored.append((float(item[0]), float(item[1]), float(item[2])))
        self.placed = restored

    def _save_placed(self):
        path = self._placed_path()
        payload = {"key": self._pattern_key(), "placed": [list(p) for p in self.placed]}
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(payload, handle)
        except OSError as exc:
            self.logger.warning(f"could not persist placed boxes: {exc}")

    def place_pose(self, i, cx, cy, top):
        """Box i -> (x, y, gripper-tip z, box-center z, theta) for the pattern.

        XY indexing matches Viam 102. Pitch is box size plus place_gap_mm
        (0 for vacuum; finger stock defaults leave room for one jaw).
        Tip z is the TCP (fingertip_offset_mm above the box center), not
        the vacuum-cup contact height of the course cell.

        rotate keeps a single footprint. Odd layers set gripper theta=90
        and swap W/L, and those boxes are placed so their ends land on
        the layer below. They are not a second rectangle hanging past it.
        """
        _layer, local, cols, rows, bw, bl, theta = self._slot_layer_and_local(i)
        col, row = local % cols, local // cols
        span_x, span_y = self._stack_span()
        x = self._axis_centers(cols, bw, span_x, cx)[col]
        y = self._axis_centers(rows, bl, span_y, cy)[row]
        z_center = top + (_layer + 0.5) * self.box_h
        z_tip = max(z_center + self.fingertip_offset_mm, self.min_tcp_z_mm)
        return x, y, z_tip, z_center, theta

    def _packed_span(self, n, extent):
        """Length covered by n boxes of `extent` with place_gap_mm between them."""
        n = int(n)
        if n <= 1:
            return float(extent) if n == 1 else 0.0
        return n * float(extent) + (n - 1) * float(self.place_gap_mm)

    def _fit_count(self, span, extent):
        """How many boxes of `extent` fit in `span` without hanging past it."""
        extent = float(extent)
        gap = float(self.place_gap_mm)
        if extent <= 0 or span + 1e-9 < extent:
            return 0
        return int((span + gap) // (extent + gap))

    def _stack_span(self):
        """Outer (x, y) size of the stack, in mm. Every layer stays inside it.

        aligned is the packed grid. rotate on a log-cabin frame (one box
        along the long axis, rails along the short axis) opens that square
        so the turned boxes' ends meet the outer faces. A swapped grid
        that is longer than this span does not grow it.
        """
        sx = self._packed_span(self.columns, self.box_w)
        sy = self._packed_span(self.rows, self.box_l)
        if self.layer_pattern != "rotate":
            return sx, sy
        if (
            self.columns == 1
            and self.rows >= 2
            and self.rot_rows == 1
            and self.rot_columns >= 1
        ):
            sy = max(sy, float(self.box_w))
            sx = max(sx, self._packed_span(self.rot_columns, self.box_l))
        if (
            self.rows == 1
            and self.columns >= 2
            and self.rot_columns == 1
            and self.rot_rows >= 1
        ):
            sx = max(sx, float(self.box_l))
            sy = max(sy, self._packed_span(self.rot_rows, self.box_w))
        return sx, sy

    def _axis_centers(self, n, extent, span, origin):
        """Centers of n boxes of `extent` inside `span`, around `origin`.

        When the leftover is a log-cabin opening (at most one box, or the
        jaw gap), the first and last boxes sit on the outer faces so the
        other layer's ends land on them. A larger leftover stays centered
        so a course is not shoved out to a pallet rim.
        """
        n = int(n)
        if n <= 1:
            return [float(origin)]
        extent = float(extent)
        gap = float(self.place_gap_mm)
        packed = n * extent + (n - 1) * gap
        extra = float(span) - packed
        if extra < -1e-6 or extra > max(extent, gap) + 1e-6:
            pitch = extent + gap
            return [origin + (i - (n - 1) / 2.0) * pitch for i in range(n)]
        if extra < 0.0:
            extra = 0.0
        pitch = extent + gap + extra / (n - 1)
        start = origin - float(span) / 2.0 + extent / 2.0
        return [start + i * pitch for i in range(n)]

    def _layer_spec(self, layer):
        """columns, rows, box_w, box_l, theta for this layer.

        Odd rotate layers yaw 90 degrees and swap extents, but only as
        many boxes as fit inside the shared footprint.
        """
        if self.layer_pattern == "rotate" and layer % 2 == 1:
            span_x, span_y = self._stack_span()
            cols = min(
                int(self.rot_columns), self._fit_count(span_x, self.box_l)
            )
            rows = min(int(self.rot_rows), self._fit_count(span_y, self.box_w))
            return cols, rows, self.box_l, self.box_w, 90.0
        return self.columns, self.rows, self.box_w, self.box_l, 0.0

    def _slot_total(self):
        total = 0
        for layer in range(self.layers):
            cols, rows, _bw, _bl, _th = self._layer_spec(layer)
            total += cols * rows
        return total

    def _slot_layer_and_local(self, i):
        remaining = i
        for layer in range(self.layers):
            cols, rows, bw, bl, theta = self._layer_spec(layer)
            per = cols * rows
            if per <= 0:
                continue
            if remaining < per:
                return layer, remaining, cols, rows, bw, bl, theta
            remaining -= per
        raise RuntimeError("pallet is full; send {\"command\": \"clear\"} first")

    def _box_xy_mm(self, i):
        _layer, _local, _cols, _rows, bw, bl, _th = self._slot_layer_and_local(i)
        return bw, bl

    def clear_tip(self, z_tip):
        """A carrying height at which the held box clears the tallest placed box."""
        carry = z_tip + LIFT_MM
        if not self.placed:
            return carry
        max_top = max(z + self.box_h / 2 for (_x, _y, z) in self.placed)
        return max(carry, max_top + self.box_h + 10.0)

    async def retry(self, what, factory, attempts=6, delay=2.0):
        """Run an RPC, riding out the occasional connection blip."""
        last = None
        for k in range(attempts):
            try:
                return await factory()
            except Exception as e:  # noqa: BLE001
                last = e
                self.logger.warning(
                    f"[retry] {what}: attempt {k + 1}/{attempts} ({type(e).__name__})"
                )
                await asyncio.sleep(delay)
        raise last
```
