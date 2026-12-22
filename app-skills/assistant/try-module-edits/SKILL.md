---
name: try-module-edits
description: Use before you create, edit, or update a Try Viam inline module's code. Puts each milestone's changes in one save, so a Go module builds once, and says what to tell the visitor after it.
metadata:
  try-only: "true"
---

# Try module edits

Every module save is something the visitor waits on. `edit_inline_module_code` and `update_inline_module_code` each save the next source revision the moment they run: a Python module restarts on the machine with the new code, and a Go module starts a cloud build, from a small number of builds the session allows. `create_machine_inline_module` makes the module from a working template; a Go module's first build starts on its first save. A save of a module the visitor has not approved yet waits on their approval.

## Work in milestones

A milestone is one change the visitor can see working: the module reads the scene camera, the arm picks one block, the loop runs over every block.

Make every edit the milestone needs, then save or build once.

1. **Read.** `read_inline_module_code` returns the latest revision as `version` and numbers each line.
2. **Plan the whole milestone.** Decide every change it needs before you save anything: imports, helpers, the method that calls them, constants.
3. **Save once.** Put all of those changes in one call: one `edit_inline_module_code` whose `edits` hold every line range, each numbered as the read showed the file, or one `update_inline_module_code` with the whole new file. Pass the read's `version` as `base_version`.
4. **Tell the visitor.** Tell the visitor once per milestone what to try: one or two sentences on what changed and what to do or watch now.

Never save or build after each small change. Ten one-line saves are ten approvals, ten restarts, and for a Go module ten builds of the session's few.

## Fix

- A `base_version` refused as no longer the latest: read again and redo the whole milestone in one call.
- The saved code fails on the machine or in its build: read the logs, fix every error they show, then save once more.
- A save refused as over the source limit: shorten the code; never split one milestone across several saves to fit.
