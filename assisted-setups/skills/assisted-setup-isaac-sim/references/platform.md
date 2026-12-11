# Where Isaac Sim runs

Checked against `viam-labs:isaac-sim` v0.0.5 and https://docs.viam.com/simulate/isaac-sim/.

## Viam cloud GPU

- Viam starts a container on a GPU machine that runs `viam-server` as this machine's part, with Isaac Sim already installed. It reads the part's **saved** config, so unsaved edits aren't included.
- Simulation must be turned on for the organization. If `read_simulation` or `start_simulation` says simulation environments aren't available or enabled, the user can't use this path yet; tell them and don't retry.
- **Billing:** per minute while it runs, after any monthly cloud credit the organization has. It stops when the user stops it, after an hour in which no component moves, or when the cloud host shuts it down. A module restart keeps it running, and the minutes Isaac Sim takes to boot again are billed.
- **Start:** usually a few minutes; up to an hour when GPUs are busy. If it takes longer than a warm start, Viam emails the user who started it when it's up.
- **States** (`read_simulation`): `pending` or `provisioning` while it starts, `started` once it runs, then `failed`, `terminated`, or `none`. The state is recorded, so a sandbox can read as starting for up to a minute after it's up.
- **Stop:** the **Stop sim** button on the machine's page, or `stop_simulation` when the user asks. A `pending` simulation can't be stopped yet; tell the user to wait a moment and ask again.
- **Restart after it stops:** the **Restart sim** button, or `start_simulation` when the user asks. It starts from the saved config and is billed the same way.
- The user can also create a machine with the setup wizard's **No hardware yet • Simulate it** option, which starts a cloud simulation directly.

## The user's own GPU

Requirements the module can't install, which the user must confirm:

- Ubuntu 22.04 or 24.04 on x86_64.
- An RTX-capable NVIDIA GPU with 8 GB or more of VRAM (RTX 4080 or L40 and up recommended), 32 GB or more of RAM, and about 60 GB of free disk.
- An NVIDIA driver from the **580** branch, or no driver yet (the module installs 580). Branches 590 and newer crash Isaac Sim's renderer on startup.
- `viam-server` running as root, or as a user with passwordless `sudo`, with the machine online in the Viam app.
- Network access to pypi.nvidia.com, pypi.org, and NVIDIA's asset servers.

What the module's first run does: installs the system libraries Isaac Sim needs, a Python version for it, an NVIDIA driver if none is present, and Isaac Sim itself: **5.0 on Ubuntu 24.04, 4.5 on Ubuntu 22.04**. The download is over 10 GB, longer than `viam-server`'s default first-run timeout of 1 hour, so set the module entry's `first_run_timeout`:

```json
{
  "type": "registry",
  "name": "viam-labs_isaac-sim",
  "module_id": "viam-labs:isaac-sim",
  "version": "latest",
  "first_run_timeout": "2h0m0s"
}
```

If the first run installed a driver, the user reboots the computer before adding the world.

If Isaac Sim is already installed, the user can set the module's `env` to `{"ISAAC_SIM_PATH": "<directory containing python.sh>"}` instead, and the first run skips the install. Only do this if the user gives you the path.
