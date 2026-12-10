---
name: deploy-ml-model
description: Deploys a trained ML model (a registry item of type ml_model) to a Viam machine or fragment as a package entry plus the services that read it, with search_configuration_blocks, read_training_job, add_machine_config_item and update_machine_config_item, and checks it with read_machine_config, read_part_status and read_machine_logs. Covers the package entry and its version, which mlmodel service each model framework uses and the attributes that point into the package, models deployed with registry modules (such as robot policies), the vision service added for classification and detection models, re-pinning a version, removing a model, and why a saved deployment can still fail on the machine. Relevant when a user asks to deploy, update, re-pin or remove an ML model on a machine, or to run a model they or someone else trained.
---

# Deploy an ML model

A deployed ML model is two kinds of config entry on a part:

- A **package** entry, which tells viam-server which model to download and which version.
- One or more **resources** (usually an `rdk:service:mlmodel` service) whose attributes point into the downloaded package's directory through the placeholder `${packages.ml_model.<package entry name>}`.

Saving the config checks the package and its version, but nothing checks the resource's attributes. A path that names a file the package does not contain saves without error, and the service then fails to start on the machine, which shows only in the part's status and logs.

Further reading, loaded when a step needs it:

- [references/frameworks.md](references/frameworks.md): the complete config for each model framework, module IDs, and older forms an existing config may hold.
- [references/troubleshooting.md](references/troubleshooting.md): a deployment that saved but does not run, and the tools that show why.

## Finding the model

| Source | What it gives |
|---|---|
| `search_configuration_blocks` with `kinds: ["ml_model"]`, a `search_term` and the `organization_id` | The best-matching models: public ones from any organization, plus the organization's own private and unlisted ones. Each has `package_id`, `versions` (newest first), `model_type`, `model_framework` and `deployment_services`. |
| `read_training_job` | For a model a training job produced: `model_name`, `model_version`, `model_type`, `model_framework` and `deployment_services`. The package ID is `<job's organization_id>/<model_name>` and its version is `model_version`. The package exists only once the job's status is completed. |

`model_framework` decides the service (below). `model_type` decides whether a vision service is added: `single_label_classification`, `multi_label_classification` and `object_detection` get one; `robot_policy` does not.

## Step 1: the package entry

```json
{
  "machine_id": "<id from list_machines>",
  "item_type": "package",
  "name": "my-detector",
  "package": "<organization id>/my-detector",
  "package_type": "ml_model",
  "version": "latest"
}
```

- `version` is required: one of the model's versions, or `latest`. An exact version stays pinned; `latest` resolves to the newest version uploaded to the model. The call is refused for a package the caller cannot read or a version it does not have, and the refusal lists the newest versions.
- `name` is the package entry's own name, which the placeholder uses. It shares the part's name pool with components and services, follows the same naming rules, and cannot contain dots. The app names it after the model, with `-2`, `-3` appended when taken.
- The result's `package_path` is the placeholder for the package's directory, for example `${packages.ml_model.my-detector}`. Every path below starts with it.
- The result's `package_files` lists the files in the version the entry resolves to (for `latest`, the newest), as stored at upload; a directory ends in `/`. The paths in step 2 name files from this list. `update_machine_config_item` returns the same list when it changes `version`.
- `add_fragment_config_item` takes the same item with a `fragment_id` in place of `machine_id`.

## Step 2: the service

`add_machine_config_item` with `item_type: service`. The model depends on `model_framework`:

| `model_framework` | `model` (api `rdk:service:mlmodel`) | Attributes |
|---|---|---|
| `tflite`, or `unspecified` | `viam:mlmodel-tflite:tflite_cpu` | `package_reference`, `model_path`, `label_path` |
| `onnx` | `viam:mlmodel:onnx-cpu` | `package_reference`, `model_path`, `label_path` |
| `tensorflow` | `viam:mlmodel:tensorflow-cpu` | `package_reference`, `model_path`, `label_path` |
| `pytorch` | `viam:mlmodel:torch-cpu` | `package_reference`, `model_path`, `label_path` |
| `registry` | each triplet in `deployment_services` | `model_path` only |

- `package_reference` is the package ID (`<organization id>/<name>`).
- `module_id` can be left out: the add finds the registry module that provides the api and model and adds it to the part when missing, reported as `module_added`.
- A TFLite detector:

  ```json
  {
    "machine_id": "<same id>",
    "item_type": "service",
    "name": "mlmodel-1",
    "api": "rdk:service:mlmodel",
    "model": "viam:mlmodel-tflite:tflite_cpu",
    "attributes": {
      "package_reference": "<organization id>/my-detector",
      "model_path": "${packages.ml_model.my-detector}/my-detector.tflite",
      "label_path": "${packages.ml_model.my-detector}/labels.txt"
    }
  }
  ```

### File names inside the package

`model_path` and `label_path` name files from the package entry's `package_files`, appended to its `package_path`. The app picks them the same way:

- `model_path`: the first file with the framework's extension: `.tflite`; `.onnx`; `.pb` or `.h5`; `.pt` or `.pth`. A TensorFlow package holding `saved_model.pb` is a SavedModel, and its `model_path` is the directory with a trailing slash: `${packages.ml_model.<name>}/`.
- `label_path`: the first `.txt` file. It is left out when the package has none.
- Directories and hidden files (a name starting with `.`, such as the macOS metadata file `._effdet0.tflite`) are never the model or labels file, though they carry the same extension.
- Uploaded models name their files freely: a package `EfficientDetection-COCO` holding `effdet0.tflite` and `effdetlabels.txt` gives `"model_path": "${packages.ml_model.EfficientDetection-COCO}/effdet0.tflite"` and `"label_path": "${packages.ml_model.EfficientDetection-COCO}/effdetlabels.txt"`. Viam's built-in training produces `<model name>.tflite` or `saved_model.pb`, plus `labels.txt`.
- `package_files` is absent when the package's record holds no file list; the model's page in the Viam app and the user are then the only source of its file names.

### Models deployed with registry modules

A model whose `model_framework` is `registry` (robot policies, for example) names the module models that run it in `deployment_services`, such as `viam-labs:vla:vla-policy`. Each triplet becomes its own resource:

- Its api is not necessarily `rdk:service:mlmodel`. `search_configuration_blocks` with the triplet as `search_term` returns the module's models with their apis.
- `model_path` is the bare placeholder, `${packages.ml_model.<name>}`, with no file name and no trailing slash. No `package_reference` or `label_path`.
- Other attributes are the module's own. `get_registry_item_information` with the api and model returns the model's documentation, which describes them.

## Step 3: the vision service (classification and detection)

For `single_label_classification`, `multi_label_classification` and `object_detection` models on an `rdk:service:mlmodel` service, the app also adds a vision service that runs the model on camera images:

```json
{
  "machine_id": "<same id>",
  "item_type": "service",
  "name": "vision-1",
  "api": "rdk:service:vision",
  "model": "rdk:builtin:mlmodel",
  "attributes": {
    "mlmodel_name": "mlmodel-1",
    "default_minimum_confidence": 0.5
  }
}
```

`rdk:builtin:mlmodel` is built into viam-server, so the call takes no `module_id` or `version`. `camera_name` is optional: the app sets it to a camera already on the part and leaves it out when the part has none, and callers that pass a camera name with each request need no default. `mlmodel_name` is the stored name of the service from step 2. A part that already has a vision service whose `mlmodel_name` names that service needs no second one.

## Changing the version

`update_machine_config_item` with `name` set to the package entry and `patch: {"version": "<version or latest>"}`. The new version is checked like the add. `package` and `package_type` cannot be patched: a different model is a new package entry, and the services' attributes move to its placeholder.

## Removing a model

`delete_machine_config_item` on the package entry is refused while a component, service or module on the part (or in a fragment it imports) points at it through its placeholder or its package ID, and the refusal names each one. Deleting the vision service, then the mlmodel or module resources, then the package entry, removes the deployment. The module entry stays on the part; deleting it is refused while any resource still uses one of its models. Renaming a package entry is refused in the same cases as deleting it.

## Checking the result

1. `read_machine_config`: the package is in `parts[].config.packages` with the expected `version`, and each service's paths start with that package's placeholder.
2. A running part applies a saved config within its refresh interval (10 seconds by default), then downloads the package and any new module before the services start; a large model takes longer.
3. `read_part_status`: each service reports ready. A service that is not ready carries an error, covered in [references/troubleshooting.md](references/troubleshooting.md).
4. `read_machine_logs`: package download errors and unresolved placeholders appear here and nowhere else.
