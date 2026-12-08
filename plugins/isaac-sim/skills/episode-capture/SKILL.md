---
name: episode-capture
description: Guidance for creating training data for policy training
---

## Helper scripts

In the cosmos-tutorial repo, there are `batch_episodes.py` and `oracle_episode.py` scripts which are templates for designing and collecting episodes that will lead to good training data.

when calling these scripts, you'll need credentials, most likely from /etc/viam.json (automatic) or ./viam.json (pass cli arg). the part ID in viam.json should be the same as what you're interacting with through the MCP; if it's the first time you're touching a robot, look up its name and confirm it's the one the user expects.

machine address may not be available directly from the MCP yet. if not, you can synthesize it from machine metadata as `{part.dns_name}.{part.location_id}.viam.cloud`.

for connection trouble: if you get a PermissionDenied error in `dial_ffi`, or other OS-level error, try `sandbox_permissions: "require_escalated"` in the harness.

## Manual run-throughs

when designing the motions for a robot task, you can do manual runthroughs using mcp commands. your call when to do this in python vs issuing the commands directly, but 'direct' will better for demoing short sequences while the user watches a camera.

when you lift or manipulate something, check the simulator state to make sure that it really was lifted.

when you `Grab` through `call_machine_api`, pass `disable_sessions: true`; otherwise the gripper can relax shortly after the call returns and drop what it holds. only do this for grip commands, since anything started without a session keeps going until a later call stops it.

don't call `stop_simulation` to save money between run-throughs or capture runs, even though the sim is billed per minute; only stop it when the user explicitly asks.

## Capturing

The user should give you a `batch_episodes.py` script that you can modify if needed. Before running it, check the robot's config and set CLI args accordingly (number of cameras, component names, etc).

This can be told to upload a dataset at the end. Use the viam python sdk to download the dataset and inspect the episodes.

For the initial smoke testing runs, create a contact sheet (composite image with a grid of episode end states from different cameras for the user to look at).

If a run takes longer than expected it may be hung; you can check this by looking at cameras in the scene or querying positions. It's useful to know if there's a hang even before a timeout is triggered, so for an above average run. timeouts should be in sim time where feasible; if you use wall clock timeouts make them 2x slower.

## Episode count schedule

Start low (5) so the user can investigate them and so you can debug success rate. The script allows you to add more episodes to a dataset if things work. Use separate datasets when logic changes, though.

You can download datasets through the SDK to inspect video and parquet.

A good number for a starter training run is 50. (A compromise between quality and generation / training time). Go to 100 if the resultant policy needs to be smoother.

once you move on to larger sets which will be used for training, enable perturbations (see below)

Because episode capture takes time, for longer episode runs, prefer to provide --upload-dataset-id to `batch_episodes.py` so those aren't lost. don't mix different experiments in the same dataset, i.e. assume that training will operate on whole datasets.

## perturbations

the default scripts specify nudging as degrees, interval, duration. interval and duration have reasonable durations to begin with. to choose degrees, do a short optimization pass with 0.5 and 1.5 degrees, 5 episodes each, and choose the highest value that's at least 80% successful.

use perturbations on about half of episodes; with the standard episode script, you'll need to do this with two runs targeting the same dataset.

when in doubt, call down to the visual-spatial agent for help.

## success state

The last frame of an episode should be a success state. E.g. if the task is 'pick up the block', don't then drop the block before ending the episode; end with it picked up.

## multiple tasks

it's possible to train a reasonable policy with a single task, and for simplicity, that's our beginner flow. if after that the user wants to increase model quality, multiple tasks will improve it (even for the original task prompt).
