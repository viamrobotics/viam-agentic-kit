---
name: machine-troubleshooting
description: Diagnose a Viam machine that is offline, has a resource that failed to build, has a module stuck in a restart loop, or is running a viam-server or viam-agent version that disagrees with what its config pins. Uses the Viam MCP tools (read_machine_status, read_part_status, read_machine_logs, read_machine_config, read_machine_metadata, call_machine_api) to gather evidence, then names the likely cause and the fix. Use whenever a user says a machine or part is offline, broken, stuck, "not working", or when a resource shows as not built.
---

# Troubleshooting a Viam machine

A Viam machine can misbehave in four common ways: the part is offline, a resource failed to build, a module keeps restarting, or `viam-server`/`viam-agent` is running at a version that disagrees with its pinned version. Work from the outside in — connectivity, then build errors, then runtime errors, then version — and only act once the evidence names a cause.

For fleet layout, authentication, or interface choice, read the `using-viam` skill first (load with `retrieve_skill`, name `using-viam`).

## Always start here

Every path below assumes you first did:

1. Identify the machine. The in-app assistant already has it in context; otherwise ask the user for the machine id.
2. `read_part_status` on the main (or named) part. The result tells you whether the part is cloud-connected, and when it was last online. **Everything else depends on this**: an offline part cannot stream logs, cannot answer machine-API calls, and may be running a config that no longer matches what the cloud shows.
3. `read_machine_config` on the part. Keep the returned config in mind — most diagnoses compare *what the part is running* against *what the config says it should be running*.

Never guess which part is at fault on a multi-part machine; `read_part_status` on each part and work on the ones that report problems. If the user says "the machine is broken" without naming a part, the main part is the usual starting point.

## Offline machine

**Symptom.** `read_part_status` reports the part is not online, or `last_online` is more than a couple of minutes old. MCP tools that need a live connection (`read_machine_api`, `call_machine_api`, resource reads) fail or time out.

**Diagnose.**

- Ask when it was last known to work. A part that was never online is usually a setup problem (network, credentials in `/etc/viam.json`, or `viam-agent` not running); a part that was online and went silent is usually a network drop, a crash, or the host rebooting without `viam-agent` restarting the `viam-server` process for some reason.
- `read_machine_logs` still works for an offline part — it reads from the cloud log store, not the part directly. Pull the last few minutes before `last_online` and look for a fatal error, a panic, or a repeated reconnect attempt.
- If the machine runs `viam-agent`, the agent is a system service process (e.g. `systemd` on Linux) responsible for keeping `viam-server` up

**Fix.**

- Network problem: not much to do from the MCP. Ask the user to check the devices physical connections if relevant and run something like `mtr` from the machine itself (or just open a browser window).
- Crash-looping `viam-server`: there should be a panic or fatal error in the logs; make sure the process that `viam-agent` is starting seems to actually be a valid `viam-server`
- Agent not running: the user should restart `viam-agent` on the host (`systemctl restart viam-agent` on Linux). MCP cannot do this directly.

Never recommend reinstalling `viam-server` or wiping the config as a first step. The evidence has to say so.

## Failed resource build

**Symptom.** A resource is in the config but is not usable: `read_machine_status` returns it in an unhealthy or not-configured state, or the user reports a specific component or service is "not there."

**Diagnose.**

1. `read_machine_status` lists every resource and its state. A resource that failed to build shows as such with the error the builder returned. **This is the most important datum for build failures**; read it before touching logs.
2. `read_machine_logs` filtered to the minutes around the last config save. A build failure writes an error at `ERROR` level naming the resource; a dependency failure names the resource whose dependency is missing.
3. `read_machine_config` to confirm the failing resource is actually configured and what its attributes are. A resource may fail to build because:
   - The module that provides the model failed to download or load (see **Module restart loop** below).
   - The model is misspelled
   - A required attribute is missing or has the wrong type.
   - A dependency does not exist or itself failed to build (common issue). Build failures cascade; fix the root one first.

**Fix.**

- Missing/wrong attribute: `update_machine_config_item` with the corrected attributes.
- Missing model: either add the module that provides it with `add_machine_config_item`, or correct the model string with `update_machine_config_item`.
- Dependency chain: fix the root resource, then re-check — dependents usually recover on their own without further edits.
- Confirm by calling `read_machine_status` again and reading logs for the next build; do not claim a fix until the resource reports as `ready`/`running`.

Every config write prompts the user to confirm, as the config tools do by default. Do NOT bypass that even when you are sure.

## Module restart loop

**Symptom.** A module is listed in the config but never provides working resources; logs show the same module starting, failing, and restarting on a short interval.

**Diagnose.**

1. `read_machine_logs` for lines from the module's process. The module writes its own log lines; `viam-server` also writes a log when it launches or kills the module. Look for:
   - A panic or unrecovered error in the module's own output — the module's code is broken for this config.
   - An exec/permission error from `viam-server` — the module binary is missing, not executable, or at the wrong path.
   - A dependency error naming a library — the host does not have what the module needs installed.
   - A repeated "exited with status N" with no useful module output — the module is crashing before it can log; likely a startup problem.
2. `read_machine_config` to check the module entry: pinned version, type (registry or local)
3. `get_registry_item_information` on the module id to see the latest version and the module's own docs.

**Fix.**

- Broken module code: usually not fixable from MCP. Report the error to the user and point them at the module's repo (or its author, if a registry module).
- Wrong version: `update_machine_config_item` to pin a known-good version. Prefer a specific semver (or a `^<major>` / `~<minor>` constraint) over `latest` once you know one works. The valid values for a module version are `latest`, `latest-with-prerelease`, an exact semver, or a `^`/`~` constraint — there is no `stable` channel.
- Missing host dependency: the user must install it on the host. MCP cannot.
- Transient flake (one failed start, then stable): leave it alone. Only act on repeated failures.

## Version mismatch

**Symptom.** The machine is online but a module pinned in the config never provides its resources, or viam-server is failing to start, or the user reports behavior that matches a different module/viam-server release than what they think they are running.

**Diagnose.**

1. `read_machine_metadata` — returns `running_agent_version` and `running_viam_server_version`, what the part last reported about its own subsystems. Ground truth of what is actually running. (A part that does not run under viam-agent reports nothing here.)
2. `read_machine_config` — the `agent.version_control` section pins which `viam-server` and `viam-agent` versions the machine *should* be running. Compare against step 1.
3. The common mismatches:
   - Config pins a specific version; running version differs → the agent has not completed an update, is disabled, or an update failed. Check `read_machine_logs` for agent update errors around the time the pin last changed.
   - A module version in the config declares a `min_viam_server_version` greater than what is running → the module version will not resolve on this part. Check the module's version metadata with `get_registry_item_information`.

**Fix.**

- Agent/server pin needs to change: `update_agent_config` with a patch like `{"version_control": {"viam-server": "0.80.3"}}`. The agent picks the new pin up on its next poll, but also check the config's maintenance window (should be reported by `read_machine_status`) — if one is configured, the restart will wait until that window opens instead of happening immediately, and the running version will keep disagreeing with the pin until then. Set expectations accordingly, then have the user watch `read_machine_metadata` to confirm.
- Module requires a newer server than what is running: either `update_machine_config_item` to pin a module version whose `min_viam_server_version` the running server satisfies, or update the server pin via `update_agent_config`.

## When to stop and ask

- `read_machine_logs` is empty but the problem is clearly happening: confirm you are looking at the right part and the right time window before spending more tool calls.
- The error names a specific user-installed module or a custom binary: ask the user who owns it before suggesting a fix.
- The fix would delete a resource or remove a module: always confirm with the user first, even though the config tool will prompt as well.

## What this skill does not cover

- Data capture, data sync, or data pipeline problems — those need the data-specific tools and are not in scope here.
- Network diagnosis beyond "is the part cloud-connected" — host-level network troubleshooting is outside MCP's reach.
- Fixing a module's source code. MCP cannot write to a module's repo; point the user at the module's own issue tracker.

## Using the Shell

It is possible to run commands directly on the machine through Viam via the `run_shell_command` tool, but confirm with the user before you do this. This should be a last-resort technique as it is dangerous.

## Using `agent` configuration

Sometimes an issue can be solved by using the `agent` configuration (editable through `update_agent_config` tool). Use caution when editing this section of the config as it can control OS-level behavior. Read about configuration here https://docs.viam.com/reference/viam-agent/,
