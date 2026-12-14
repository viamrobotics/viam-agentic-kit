---
name: resource-notes
description: Preview check for app PR 14698. How a resource's notes field (the builder Scratchpad) works and how to set or clear it. Use when the user asks to record a note, comment, reminder, or troubleshooting summary on a component, service, module, remote, trigger, process, package, or job, including a resource that comes from an imported fragment. The notes field is settable as a fragment overwrite; a fragment resource's name is not.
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

Read the saved config in the same turn before writing: `read_machine_config` on a machine, `read_fragment_config` on a fragment. Look at `fragment_mods` for `$set` paths such as `services.cart.notes`, and at `notes` on an item the machine or fragment owns. On a machine, `rendered_config` shows the effective notes after overrides. Replace an existing note, including a placeholder such as `asdf`, by setting the same path or field again.

## Set or clear it

Each call saves at once.

**Item this machine or fragment configures itself** — it is in that config, not only inside an import. `update_machine_config_item` on a machine, or `update_fragment_config_item` on a fragment, with `name` and `patch`:

`{ "name": "cart", "patch": { "notes": "threshold 6 matched the good pour" } }`

Clear the field with `{ "notes": null }`.

**Resource from an imported fragment, on a machine.** `update_machine_config_item` edits the machine's own items. Set the scratchpad with `set_machine_config_properties`, which saves a fragment override on this machine:

- `part_name`: only for a part other than the main one
- `changes`: `[{ "path": "services.cart.notes", "value": "threshold 6 matched the good pour" }]`

The path is `<section>.<resource>.notes`. Sections: `components`, `services`, `modules`, `remotes`, `packages`, `triggers`, `jobs`. Use the resource name `rendered_config` shows on this machine. Overrides apply after a prefix, so an import with prefix `left` whose service is `cart` is `services.left-cart.notes`.

Setting the path again replaces the text. Clear a machine-local scratchpad by setting it to `""`. The tool cannot remove the key or drop the override; to restore the fragment's own notes, tell the user to revert the override in the builder.

A fragment resource's name is not an overridable field (`services.cart.name` is rejected). The billing section is not overridable. The notes field is overridable. Wording that begins "Note a fragment resource's name..." is about the name.

On a fragment chat there is no `set_machine_config_properties`. Set notes on the fragment's own resources with `update_fragment_config_item`. A resource from a nested import is changed in the builder, which stages a fragment overwrite.

Notes on the fragment's own resource apply to every machine that imports that fragment's latest version. A machine-local scratchpad is the `set_machine_config_properties` path above.

`add_machine_config_item` on a machine, or `add_fragment_config_item` on a fragment, has no notes input. Add the item, then set notes with `update_machine_config_item` or `update_fragment_config_item`.
