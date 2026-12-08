---
name: resource-notes
description: How a resource's notes field (the builder Scratchpad) works, and how to set or clear it, including on a fragment-provided resource.
---

# Resource notes (Scratchpad)

`notes` is a freeform string stored on a resource. In the builder it is the Scratchpad on the resource card (the note icon): setup notes, context, or a troubleshooting reminder for that resource.

Write it as the resource's own `notes` field, next to `name` and `api`. `attributes.notes` is a model attribute. Fragment overwrites send `attributes.notes` to the machine; they do not send the scratchpad.

## Where it lives

These resources store a `notes` string. The builder shows the Scratchpad button for components, services, modules (registry and local), remotes, and triggers. Processes, packages, and jobs store the same string in config.

Fragment imports, and the agent, network, maintenance, and billing singletons, have no `notes` field.

A machine-local scratchpad on a resource from an imported fragment is a fragment overwrite in the part's `fragment_mods`. Example:

```json
{
  "fragment_id": "<fragment id>",
  "mods": [{ "$set": { "services.cart.notes": "threshold 6 matched the good pour" } }]
}
```

Paths ending in `.notes` are removed before fragment overwrites are applied to the config the machine runs, so a scratchpad override stays in the builder and leaves runtime behavior unchanged. Paths ending in `.attributes.notes` are kept. Paths ending in `.ui_folders` are removed the same way `.notes` paths are.

A `notes` string on an item the machine or fragment owns is stored on that item in the saved config.

## Read it first

`read_machine_config` returns each part's config as saved, including `fragment_mods` (imports are not merged in). `read_fragment_config` returns a fragment's own items, with `notes` on the item.

## Set or clear it

These tools save immediately.

**Item the machine part owns.** `update_machine_config_item` with `machine_id`, `name`, and `patch`: `{ "notes": "threshold 6 matched the good pour" }`. Pass `part_name` on a multi-part machine, and `item_type` when the name matches two items. Clear with `{ "notes": null }`.

**Item the fragment owns.** `update_fragment_config_item` with `fragment_id`, `name`, and the same patch. The save is the fragment's next revision.

**Resource an imported fragment provides on a machine.** `set_machine_config_properties` with `machine_id` and `changes`: `[{ "path": "services.cart.notes", "value": "threshold 6 matched the good pour" }]`. Pass `part_name` on a multi-part machine. Use the resolved, prefixed resource name from `read_machine_config`; an import with prefix `left` whose service is `cart` uses `services.left-cart.notes`. This tool only sets values: JSON null is stored as a value, not treated as delete or revert.

Add tools have no notes input. Add the item, then patch `notes`.
