---
name: machine-shell-diagnostics
description: Troubleshoot a live machine with shell commands — network/IPs when a device cannot connect, USB enumeration for depth cameras, and basic performance checks. Reads the part OS via read_machine_metadata and uses linux, macOS (darwin), or Windows PowerShell commands. Use when the user asks why something cannot connect, which USB port to use, or why the robot is slow. run_shell_command runs each command as soon as it is called.
metadata:
  machine-only: "true"
---

# Machine shell diagnostics

Use `run_shell_command` for live troubleshooting on a machine. The command runs as soon as you call the tool, so say what you are about to run and why first. Never claim a command ran without a tool result.

## Prerequisites

1. Call `read_machine_metadata` (same `part_name` you will use for the shell). Read `user_supplied_info.os` and `user_supplied_info.platform` and pick the command family **before** running commands:
   - **linux** — `os` is `linux`, `ubuntu`, or another Linux distro. WSL reports `linux`: use this family, not Windows.
   - **darwin** — macOS. Not Linux: no `ip`, no `lsusb`, no `free -h`.
   - **windows** — Viam's Windows shell is **PowerShell**, not cmd.exe. Use PowerShell cmdlets; join with `;`. Do not use cmd `&`.
   - If `os` is missing, say so and default to **linux**.
2. Call `read_machine_config`.
3. If the part lacks the ViamShellDanger fragment (`__VIAM_SHELL_DANGER_FRAGMENT_ID__`) and has no `rdk:service:shell` service:
   - Tell the user you are adding the shell fragment, then call `add_machine_config_item` with `item_type: "fragment"` and that `fragment_id`. It saves the import.
   - The shell is ready once the machine applies the saved config; check with `read_machine_status` before running commands.
4. Prefer read-only commands for that OS family. Explain briefly why the command helps, then call `run_shell_command` with `command` and `rationale`.

## Prefer one call with `;`

When several related diagnostics are needed, join them with `;` in a **single** `run_shell_command` call. `;` works on linux, macOS (bash/zsh), and Windows PowerShell.

Do **not** make a separate call for each of five related commands.

## Playbooks

### Arm / device cannot connect (network)

- **linux:** `ip -brief addr; ip route` — then optionally `ping -c 3 8.8.8.8`. DNS: `resolvectl status` or `cat /etc/resolv.conf`.
- **darwin:** `ifconfig; netstat -rn` — then optionally `ping -c 3 8.8.8.8`. DNS: `scutil --dns`.
- **windows:** `Get-NetIPConfiguration; Get-NetRoute -DestinationPrefix '0.0.0.0/0'` — then optionally `ping -n 3 8.8.8.8`. DNS: `Get-DnsClientServerAddress`.

### Depth camera / USB port choice

- **linux:** `lsusb; ls -l /dev/video* /dev/bus/usb/*/* 2>/dev/null | head -50` then `dmesg | tail -n 80`.
- **darwin:** `system_profiler SPUSBDataType; system_profiler SPCameraDataType`.
- **windows:** `Get-PnpDevice -PresentOnly | Where-Object { $_.Class -match 'USB|Camera|Image|MEDIA' }`.

On linux, recommend USB3 ports when depth cameras need bandwidth; avoid hubs when `dmesg` shows errors.

### Low performance

- **linux:** `uptime; free -h; df -h; top -bn1 | head -n 20`
- **darwin:** `uptime; df -h; vm_stat; top -l 1 -n 15 -s 0`
- **windows:** `Get-CimInstance Win32_OperatingSystem | Select-Object Caption, FreePhysicalMemory, TotalVisibleMemorySize; Get-PSDrive -PSProvider FileSystem; Get-Process | Sort-Object CPU -Descending | Select-Object -First 15 Name, CPU, WorkingSet`

Correlate with `read_machine_status` / `read_machine_logs` for unhealthy resources.

## Rules

- Read each result before choosing the next command. `timed_out`, `shell_exited`, or `truncated` mean the output may be incomplete, and no result carries an exit code.
- Prefer `;`-joined compound commands over multiple calls for related diagnostics.
- Never send linux-only commands (`ip`, `lsusb`, `free -h`, `dmesg`, `ping -c`) to darwin or windows, or PowerShell cmdlets to unix.
- Do not run destructive commands (`rm`, `mkfs`, `dd`, `Remove-Item -Recurse`, rewriting networking) unless the user explicitly asks for that command.
