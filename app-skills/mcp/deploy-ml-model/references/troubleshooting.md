# A deployment that saved but does not run

The config tools check the package and its version when they save. Everything else is checked only on the machine, so a broken deployment saves cleanly. `read_part_status` shows which resource is not ready and its error, and `read_machine_logs` shows the package download and placeholder resolution.

| Symptom | Cause |
|---|---|
| The service is not ready, with an error about a missing or unreadable file | `model_path` or `label_path` names a file the package does not contain, or a TensorFlow SavedModel's `model_path` names `saved_model.pb` instead of the directory. The package entry's `package_files` (from the add, or from an update that changes `version`) lists what the package holds. |
| A path in the service's error or the logs still contains `${packages...}` | The placeholder names no package entry on the part: a typo, a renamed entry, or a different `type` in the typed form (`${packages.ml_model.<name>}` needs a package entry of type `ml_model`). |
| The logs show the package failing to download | The version no longer exists or the machine cannot reach the registry. `update_machine_config_item` with a new `version` re-pins it; the update refuses a version that does not exist. |
| Services wait for a while after the save | The part is downloading the package or a new module. Large models take minutes. |
| The add refuses the service with "no registry module provides model …" | The api does not match the model. `search_configuration_blocks` with the model triplet returns the right api. |
| A vision service returns nothing | Its `mlmodel_name` does not match the mlmodel service's stored name, its `camera_name` names no camera (or is left out and the request names none), or `default_minimum_confidence` filters every result. |
| A retrained model does not reach the machine | The package entry pins an exact version. Patching `version` to the new version moves it. |
| The package delete or rename is refused | A resource still points at it; the refusal names each one. They are deleted, or moved to another package's placeholder, first. |
