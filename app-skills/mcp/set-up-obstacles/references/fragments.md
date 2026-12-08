# Obstacles that come from a fragment

## Reading what a fragment contributes

`read_machine_config` returns each part's own `config` (as saved, with its `fragments` imports and any `fragment_mods`) and, separately, `parts[].resolved_fragments[]`: one entry per import, with `fragment_id`, `name`, `version`, `prefix`, `disabled` and `config`.

- That `config` holds the fragment's contents with nested fragments inlined, variables substituted, and the import's prefix added to resource names (`<prefix>-<name>`). `update_fragment_config_item` takes the fragment's own, unprefixed name, as `read_fragment_config`'s `config` shows it.
- Only `name` fields get the prefix. A `frame.parent` that names another resource of the same fragment keeps the bare name unless the fragment writes it as `{"$this": "<name>"}`, so under a prefixed import that parent names no frame.
- It does not apply the part's `fragment_mods` (see Builder overrides below).
- An import with `disabled: true` is listed with its contents but contributes nothing to the machine.
- When an import cannot be resolved (unset variables, no access, or more than 24000 bytes of contents), its entry has `error` in place of `config`.

An obstacle that appears only in an enabled import's resolved `config` belongs to the fragment. `update_machine_config_item` and `delete_machine_config_item` refuse it as provided by the fragment, and `add_machine_config_item` refuses a component of the same name, so a machine-level copy cannot shadow it.

## Through the import's variables

When the fragment sizes or places the obstacle from a variable (`{"$variable": {"name": ...}}` in `read_fragment_config`'s `config`; `read_machine_config` shows only substituted values), the value comes from the machine's import (`config.fragments[].variables`), or from the variable's `default_value` when the import does not set it.

- `update_machine_config_item` with `name` set to the fragment id and `patch` `{"variables": {"<name>": <value>}}` changes it. Variables merge key by key, and the import must still resolve after the change.
- When the part imports the same fragment more than once, `prefix` (the import's prefix, or `""` for the one without) picks the import.
- A variable of a nested fragment that the outer fragment sets itself, in its own `config.fragments[].variables` entry for the nested fragment, cannot be changed from the machine under that name: the outer fragment's value wins. When that value is a `{"$variable": ...}` reference, the machine sets the outer variable it names instead.
- A field whose value is a `{"$variable": ...}` object is replaced whole by the variable's value, so keys added next to `$variable` have no effect.

## Through the fragment itself

`update_fragment_config_item` (`fragment_id`, `name`, `patch`) changes the obstacle in the fragment, and `add_fragment_config_item` adds one; they have no `part_name`, and the name is checked against the fragment and the fragments it imports, not against the machines that import it.

- An array in the patch, such as `geometries`, replaces the fragment's whole array, so it is built from `read_fragment_config`'s `config`, which keeps each `{"$variable": ...}` reference. One copied from `read_machine_config`'s resolved `config` saves the substituted values in their place, and the field then stops following that variable on every machine that imports the fragment.

- Each save becomes the fragment's latest revision. Every import of the fragment without a pinned `version` (a revision number or release tag) picks it up: this part's other imports of it under other prefixes, every other machine that imports it, and every machine that gets it through another fragment whose import of it is unpinned. Only the import's variables or a builder override change one import alone. A machine whose own import pins a version keeps the old contents until that import's `version` is patched with `update_machine_config_item` (`{"version": null}` tracks the latest).
- A frame in a fragment that does not parse stops config delivery for every machine that picks up that revision (see "A frame that does not parse stops the whole part" in `SKILL.md`).
- It needs permission to change the fragment. A fragment the caller can only read, such as a public fragment of another organization, is refused; the machine-side options are then the import's variables or a builder override.
- An obstacle that comes from a fragment nested inside the imported one is refused on the outer fragment as provided by the nested one. The nested fragment's id is in the outer fragment's `config.fragments` (`read_fragment_config`).

## Builder overrides

The app's builder can override a fragment's resource on one part. The overrides are stored in the part's `config.fragment_mods` (entries with `fragment_id`, `prefix` and `mods`, a list of `$set` / `$unset` operations) and are applied after variables when the machine's config is built.

- `resolved_fragments[].config` does not show them applied, and a field an override sets keeps the override's value whatever the fragment or its variables say.
- The config tools never add or change `fragment_mods`. Deleting a fragment import with `delete_machine_config_item` also removes that import's `fragment_mods` entries.
