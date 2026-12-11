# API Patterns and Best Practices

Shared reference for the Viam Python SDK patterns used in assisted-setup modules.

## Motion Service

The motion service is the primary API for moving the arm. It plans collision-free paths using the configured frames and obstacle geometry.

### Moving to a Pose

```python
from viam.services.motion import MotionClient
from viam.proto.common import Pose, PoseInFrame, ResourceName

motion = MotionClient.from_robot(robot, "builtin")

# Move the gripper TCP to a pose in the world frame
# (pose values are illustrative — use your task's actual poses)
target = PoseInFrame(
    reference_frame="world",
    pose=Pose(x=300, y=-150, z=40, o_x=0.894, o_y=-0.447, o_z=0, theta=0),
)

await motion.move(
    component_name=ResourceName(
        namespace="rdk",
        type="component",
        subtype="gripper",
        name="gripper-1",
    ),
    destination=target,
)
```

### Key Points

- `component_name` is the gripper (the end effector), not the arm
- `destination` uses a `PoseInFrame` with the `world` reference frame
- The planner uses frames and obstacles from the machine config
- Orientation values (o_x, o_y, o_z, theta) define the gripper approach direction

## Gripper API

```python
from viam.components.gripper import Gripper

gripper = Gripper.from_robot(robot, "gripper-1")

# Open / Grab wait for the jaw move inside the UFactory driver — just await them.
await gripper.open()
got = await gripper.grab()  # bool: whether something was held
```

Do not poll `is_moving()` after open/grab (the driver only reports moving during those RPCs, so a post-await check is always false). Do not add a fixed settle sleep unless a specific driver bug requires it. Open before approaching a pick so a still-closed gripper from a prior grab does not hit the object. After a successful grasp, raise clear of the table before any lateral move to place.

## DoCommand Pattern

Any code generated for Inline modules should expose custom commands via `DoCommand` that allow for the execution of a sequence of components/services that control the machine. Sub-commands should also exist to test and troubleshoot parts over the overall workflow. The name of the `action` should vary and be intuitive for the task being completed:

```python
async def do_command(self, command, *, timeout=None, **kwargs):
    if command.get("action") == "full_task_1":
        return {"success": await self.full_task_1()}
    if command.get("action") == "full_task_2":
        return {"success": await self.full_task_2()}
    if command.get("action") == "sub_task_A":
        return {"success": await self.sub_task_A()}
    if command.get("action") == "sub_task_B":
        return {"success": await self.sub_task_B()}
    return {"error": "unknown command"}
```

The command names an `action` and the return value reports the outcome. An unrecognized action returns `{"error": "unknown command"}`.

## Common Error Codes

| Error | Cause | Resolution |
|-------|-------|------------|
| `connection refused` | Arm controller unreachable | Check IP address and Ethernet |
| `motion plan failed` | No collision-free path found | Check obstacle geometry and pose reachability |
| `component not found` | Name mismatch in config | Verify component names match exactly (case-sensitive) |
| `frame not found` | Missing or misconfigured frame | Ensure parent frames and translations are set |

## Rate Limiting

Arm controllers process commands sequentially. Do not send concurrent motion commands. The motion service handles sequencing internally, but custom scripts should `await` each move before starting the next.
