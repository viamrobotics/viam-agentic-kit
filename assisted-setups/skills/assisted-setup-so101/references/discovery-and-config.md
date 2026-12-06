# SO-101 Discovery and Config

Source: [viam-devrel/so-101](https://github.com/viam-devrel/so-101) module docs (`docs/arm.md`, `docs/gripper.md`, `docs/calibration.md`, `docs/discovery.md`).

## Models (`module_id`: `devrel:so101-arm`)

| Resource | API | Model |
|----------|-----|-------|
| Discovery | `rdk:service:discovery` | `devrel:so101:discovery` |
| Calibration sensor | `rdk:component:sensor` | `devrel:so101:calibration` |
| Arm | `rdk:component:arm` | `devrel:so101:arm` |
| Gripper | `rdk:component:gripper` | `devrel:so101:gripper` |

Find `module_id` with `search_configuration_blocks` for these models — do not guess.

## Serial bus ownership

All six servos share **one USB serial bus**. The **arm** opens and owns that connection (joints 1–5 plus servo commands for the gripper). The **gripper** has **no** `port`, `baudrate`, `timeout`, or `calibration_file` — it names the arm in `"arm"` and drives servo 6 through the arm's `servo_*` DoCommands. The **calibration sensor** opens the same port for setup/calibration workflows; when arm and calibration name the same port, the module shares one connection instead of opening it twice.

Configure the **arm before the gripper** — viam-server builds dependencies first and the gripper reports `dependency not ready` until its arm exists.

## Canonical resource names

Always use these fixed names — **never** port-suffixed names like `so101-arm-usbmodem…`:

| Resource | Name |
|----------|------|
| Discovery service | `so101-discovery` |
| Calibration sensor | `so101-calibration` |
| Arm | `so101-arm` |
| Gripper | `so101-gripper` |

Discovery may return port-suffixed suggested names; take the **attributes** (`port`, `calibration_file`, etc.) from the discovery payload but stage components with the canonical names above. Set the gripper's `"arm"` to `"so101-arm"`. Reuse an existing resource with that name instead of adding a duplicate.

## Discovery service

Model `devrel:so101:discovery` has **empty attributes** (no port filter yet).

Discovery scans candidate serial ports (Linux `/dev/ttyUSB*` / `/dev/ttyACM*`, macOS `usbmodem`/`usbserial`, Windows `COM*`) and pings servo **1** (arm) and **6** (gripper). It only returns configs when those IDs respond — motors must already have unique IDs, or discovery returns nothing.

Discovery's suggested **names** embed the port suffix (e.g. `so101-arm-usbmodem5AE60829141`). Ignore those — stage with the canonical names from the table above.

### What discovery returns vs what you stage

Discovery may return port-suffixed names. Read `port` (and `calibration_file` **only when present**) from the payload, then stage with canonical names.

**`calibration_file` rules (important):**

| Where | When to set |
|-------|-------------|
| **Arm** | Only if discovery returned it, or **after** `save_calibration` succeeds. Discovery omits it when no file exists on disk — do **not** invent one. |
| **Calibration sensor** | Optional **save destination** (module default `so101_calibration.json`). OK to set even when no file exists yet. Do **not** treat this as proof a file is on disk. |
| **Gripper** | Never — invalid attribute. |

**Discovery returns (arm) — file on disk:**

```json
{
  "name": "so101-arm-usbmodem5AE60829141",
  "attributes": {
    "port": "/dev/cu.usbmodem5AE60829141",
    "calibration_file": "so101_calibration.json"
  }
}
```

**You stage:**

```json
{
  "name": "so101-arm",
  "api": "rdk:component:arm",
  "model": "devrel:so101:arm",
  "attributes": {
    "port": "/dev/cu.usbmodem5AE60829141",
    "calibration_file": "so101_calibration.json"
  }
}
```

**Discovery returns (arm) — no file yet** (typical first-time even when motors already have IDs):

```json
{
  "name": "so101-arm-ttyACM0",
  "attributes": { "port": "/dev/ttyACM0" }
}
```

**You stage (port only — do not invent `calibration_file`):**

```json
{
  "name": "so101-arm",
  "api": "rdk:component:arm",
  "model": "devrel:so101:arm",
  "attributes": { "port": "/dev/ttyACM0" }
}
```

`calibration_file` is included in discovery output **only** when a file already exists under module data (`so101_calibration.json` or `<portSuffix>_calibration.json`).

**Discovery returns (gripper):**

```json
{
  "name": "so101-gripper-usbmodem5AE60829141",
  "attributes": { "arm": "so101-arm-usbmodem5AE60829141" }
}
```

**You stage:**

```json
{
  "name": "so101-gripper",
  "api": "rdk:component:gripper",
  "model": "devrel:so101:gripper",
  "attributes": { "arm": "so101-arm" }
}
```

Do **not** add `port`, `calibration_file`, or `baudrate` to the gripper — those attributes are invalid on `devrel:so101:gripper`.

**Discovery returns (calibration):**

```json
{
  "name": "so101-calibration-usbmodem5AE60829141",
  "attributes": { "port": "/dev/cu.usbmodem5AE60829141" }
}
```

**You stage** (optional save destination — not proof the file exists):

```json
{
  "name": "so101-calibration",
  "api": "rdk:component:sensor",
  "model": "devrel:so101:calibration",
  "attributes": {
    "port": "/dev/cu.usbmodem5AE60829141",
    "calibration_file": "so101_calibration.json"
  }
}
```

### How you run discovery (`call_machine_api`)

1. Discovery service is in the config and **saved**, status **ready**.
2. Propose `call_machine_api` **alone** (no other tools in that response):

```json
{
  "resource_name": "<discovery name>",
  "api": "rdk:service:discovery",
  "method": "DiscoverResources",
  "request": {}
}
```

3. After the user Approves, read the returned component configs from the tool result. Stage matching arm / gripper / calibration with `add_config_item` from that JSON. Save if you staged anything. Do **not** ask for daisy-chain confirmation before this call — that comes in Step 3 before `motor_setup_verify`. Do **not** ask the user to paste Discover output, and do **not** send them to the Test panel for this step.

## Manual first-time config (no discovery hits)

Ask for the serial port with `ask_user_question` (one fill-in: `Serial port`, e.g. `/dev/ttyACM0`, `/dev/cu.usbmodem…`) — never invent candidate ports.

**1. Calibration sensor first** (motor setup + calibration run here):

```json
{
  "name": "so101-calibration",
  "api": "rdk:component:sensor",
  "model": "devrel:so101:calibration",
  "attributes": {
    "port": "<port>",
    "calibration_file": "so101_calibration.json"
  }
}
```

**2. After motor setup**, add the **arm** with `port` only (no `calibration_file` until after `save_calibration`):

```json
{
  "name": "so101-arm",
  "api": "rdk:component:arm",
  "model": "devrel:so101:arm",
  "attributes": {
    "port": "<port>"
  }
}
```

**3. Then the gripper** — `arm` only (no port):

```json
{
  "name": "so101-gripper",
  "api": "rdk:component:gripper",
  "model": "devrel:so101:gripper",
  "attributes": {
    "arm": "so101-arm"
  }
}
```

After a successful `save_calibration`, patch the arm with the returned `calibration_file` path.

Never add a second SO-101 arm/gripper/calibration set if `so101-arm`, `so101-gripper`, or `so101-calibration` already exist.

## Attributes by model

### `devrel:so101:discovery` (service)

No attributes.

### `devrel:so101:calibration` (sensor)

| Attribute | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `port` | string | **Yes** | — | Serial port for motor setup and calibration |
| `calibration_file` | string | No | `so101_calibration.json` | **Save destination** under `$VIAM_MODULE_DATA`. Setting it does not mean a file exists yet. |
| `baudrate` | int | No | `1000000` | JSON number, never a quoted string |
| `timeout` | duration | No | `5s` | |
| `servo_ids` | []int | No | `[1,2,3,4,5,6]` | |

### `devrel:so101:arm`

| Attribute | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `port` | string | **Yes** | — | Owns the serial bus for all six servos |
| `calibration_file` | string | No | — | **Load path.** Set only when discovery returned it or after `save_calibration`. Else arm reads servo registers. |
| `baudrate` | int | No | `1000000` | JSON number |
| `servo_ids` | int[] | No | `[1,2,3,4,5]` | Arm joints only (not gripper) |
| `timeout` | duration | No | system default | |
| `speed_degs_per_sec` | float | No | `50` | Range 3–180 |
| `visualize_ee_frame` | bool | No | `false` | End-effector frame in 3D viewer |

Do **not** use `enter_manual_mode` / `exit_manual_mode` in this assisted setup — use calibration `start` / arm `set_torque` instead.

### `devrel:so101:gripper`

| Attribute | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `arm` | string | **Yes** | — | Name of the `devrel:so101:arm` on this bus |
| `servo_id` | int | No | `6` | |
| `gripper_type` | string | No | `follower` | `follower` or `leader` |
| `mesh_detail` | string | No | `low` | `low` or `high` |

**Invalid on gripper:** `port`, `calibration_file`, `baudrate`, `timeout`.

Gripper frame: parent to the arm with a **zero offset** — the module supplies the TCP/grasp point. Do not add a compensating translation (see `docs/gripper.md`).

## After config is online

Continue to [motor-setup.md](motor-setup.md). Step 3 starts with `motor_setup_verify` so you can skip provisioning when motors already respond.
