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

`update_fragment_config_item` changes the obstacle in the fragment, and `add_fragment_config_item` adds one. They have no `part_name`, and the name is checked against the fragment and the fragments it imports, not against the machines that import it.

- An array in the patch, such as `geometries`, replaces the fragment's whole array, so it is built from `read_fragment_config`'s `config`, which keeps each `{"$variable": ...}` reference. One copied from `read_machine_config`'s resolved `config` saves the substituted values in their place, and the field then stops following that variable on every machine that imports the fragment.

- Each save becomes the fragment's latest revision. Every import of the fragment without a pinned `version` (a revision number or release tag) picks it up: this part's other imports of it under other prefixes, every other machine that imports it, and every machine that gets it through another fragment whose import of it is unpinned. Only the import's variables or a builder override change one import alone. A machine whose own import pins a version keeps the old contents until that import's `version` is patched with `update_machine_config_item` (`{"version": null}` tracks the latest).
- A frame in a fragment that does not parse stops config delivery for every machine that picks up that revision (see "Frames that break the config or every plan" in `frame-system`).
- It needs permission to change the fragment. A fragment the caller can only read, such as a public fragment of another organization, is refused; the machine-side options are then the import's variables or a builder override.
- An obstacle that comes from a fragment nested inside the imported one is refused on the outer fragment as provided by the nested one. The nested fragment's id is in the outer fragment's `config.fragments` (`read_fragment_config`).

## Builder overrides

An override changes a fragment's value on one part and leaves the fragment unchanged. Overrides are stored in the part's `config.fragment_mods`: entries with `fragment_id` and `mods`, a list of `{"$set": {"<path>": <value>}}` and `{"$unset": {"<path>": ""}}` operations. The app's builder also stores `prefix` on an entry for a prefixed import. When the machine's config is built, each entry applies after variables and prefixes to every import of its fragment id, so a path names a resource the way the machine sees it: `<prefix>-<name>` under a prefixed import.

- `parts[].rendered_config` shows overrides applied; `resolved_fragments[].config` does not. A field an override sets keeps the override's value whatever the fragment or its variables say.
- `set_machine_config_properties` saves an override on a machine at once. It takes `part_name` (omit it for the main part) and `changes`: 1 to 100 `{"path": ..., "value": ...}` pairs applied in order. A path is dotted, with array elements indexed (`components.table.attributes.geometries.0.z`), and names the resource as `read_machine_config` shows it. For a path an enabled import provides, it updates an existing `$set` of that path, or of an object holding it, or adds a `$set` to the fragment's entry, creating the entry when the part has none. When the field comes from a fragment variable that nothing else uses and no override touches it, it sets that variable on the import instead. `results` gives each change's `success` or `error`, and the changes that succeed are saved.
- It writes only `$set`: `null` is saved as a value. It refuses `billing` and `access_policy`, a changed `name` or `id`, a field of a resource an override removed or replaced (set the whole resource instead), and a whole resource (`components.<name>`) of a fragment the part imports more than once.
- To remove an override or add a `$unset`, set the path `fragment_mods.<fragment id>.mods` to the complete new list, built from the part's saved `config.fragment_mods`. When the part has more than one entry for that fragment id, set `fragment_mods` to the whole new list instead.
- `add_machine_config_item` and `update_machine_config_item` never change `fragment_mods`. Deleting a fragment import with `delete_machine_config_item` also removes the entries with that import's fragment id and `prefix` (an entry with no `prefix` belongs to the import without one).
- An entry `set_machine_config_properties` adds has no `prefix`. For a fragment imported only with a prefix, the builder's view of that import does not show the override, and deleting that import leaves the entry in `fragment_mods`.
