# SO-101 Motor Setup (DoCommands)

Motor provisioning runs on the **calibration sensor** (`devrel:so101:calibration`), not the arm. Run each payload with `call_machine_api` (`method: "DoCommand"`, `api: "rdk:component:sensor"`) **alone** in that response. It runs as soon as you call it; you read `current_id` / `target_id` / `found_baudrate` / `success` from the tool result — never ask them to paste the response into chat.

Wrap the module payload in `request.command`:

```json
{
  "resource_name": "<calibration sensor name>",
  "api": "rdk:component:sensor",
  "method": "DoCommand",
  "request": { "command": { "command": "motor_setup_discover", "motor_name": "gripper" } }
}
```

## Pre-check: verify before provisioning

Do **not** ask the user whether motors are already flashed. With all six motors daisy-chained, run `motor_setup_verify` first:

```json
{ "command": "motor_setup_verify" }
```

Typical response:

```json
{
  "success": true,
  "all_ok": true,
  "status": "✅ All SO-101 motors verified successfully",
  "motors": {
    "shoulder_pan": { "id": 1, "status": "ok", "model": "…" },
    "shoulder_lift": { "id": 2, "status": "ok", "model": "…" },
    "elbow_flex": { "id": 3, "status": "ok", "model": "…" },
    "wrist_flex": { "id": 4, "status": "ok", "model": "…" },
    "wrist_roll": { "id": 5, "status": "ok", "model": "…" },
    "gripper": { "id": 6, "status": "ok", "model": "…" }
  }
}
```

Interpretation:

| Result | Meaning | Next step |
|--------|---------|-----------|
| `success: true` and `all_ok: true`, every `motors.*.status` is `ok` | Unique IDs 1–6 already provisioned | Tell the user; **skip** discover/assign |
| `all_ok: false`, or any `not_found` / `not_responding` | Missing or wrong IDs | Tell which failed; run per-motor discover/assign, then verify again |

Daisy-chain is confirmed in Step 3 (after discovery, once the components you added are ready, immediately before `motor_setup_verify`) — do not re-ask power/USB or daisy-chain before `DiscoverResources`. Optional diagnostics: `motor_setup_scan_bus`, `motor_setup_reset_status`.

## Order (reverse assembly — avoid ID conflicts)

Only when pre-check failed:

| # | `motor_name`   | Target ID | Description            |
|---|----------------|-----------|------------------------|
| 1 | `gripper`      | 6         | Gripper (end effector) |
| 2 | `wrist_roll`   | 5         | Wrist Roll Joint       |
| 3 | `wrist_flex`   | 4         | Wrist Flex Joint       |
| 4 | `elbow_flex`   | 3         | Elbow Flex Joint       |
| 5 | `shoulder_lift`| 2         | Shoulder Lift Joint    |
| 6 | `shoulder_pan` | 1         | Shoulder Pan Joint     |

Connect **only one** motor at a time during discover/assign. Disconnect all others from the daisy chain. Use `confirm_and_continue` (alone) with checkbox actions for disconnect/connect before each discover call — do not ask them to type that they are ready.

## Discover

Module payload inside `request.command`:

```json
{ "command": "motor_setup_discover", "motor_name": "gripper" }
```

Typical response fields: `current_id`, `target_id`, `model`, `found_baudrate`, `success`.

## Assign ID

Use values from the discover **tool result** (`current_id`, `target_id`, `found_baudrate` as `current_baudrate`):

```json
{
  "command": "motor_setup_assign_id",
  "motor_name": "gripper",
  "current_id": 1,
  "target_id": 6,
  "current_baudrate": 57600
}
```

## Verify after provisioning

After every motor is configured, reconnect them:

`Controller → Shoulder Pan → Shoulder Lift → Elbow → Wrist Flex → Wrist Roll → Gripper`

Then DoCommand `motor_setup_verify` again. Expect each motor status `ok` and `success: true` before leaving this step.

## Safety reminders for the user

- Power supply connected and stable
- USB serial cable to the robot computer
- Workspace clear; support the arm when torque is disabled later during calibration
