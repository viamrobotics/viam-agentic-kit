# Config per model framework

What the Viam app writes when it deploys a model, for each `model_framework`. In every case the package entry is the same:

```json
{ "name": "<name>", "package": "<organization id>/<model name>", "type": "ml_model", "version": "<version or latest>" }
```

`<name>` below is that entry's `name`.

## Services and modules

| `model_framework` | Service model | Module |
|---|---|---|
| `tflite`, `unspecified` | `viam:mlmodel-tflite:tflite_cpu` | `viam:tflite_cpu` |
| `onnx` | `viam:mlmodel:onnx-cpu` | `viam:onnx-cpu` |
| `tensorflow` | `viam:mlmodel:tensorflow-cpu` | `viam:tensorflow-cpu` |
| `pytorch` | `viam:mlmodel:torch-cpu` | `viam:torch-cpu` |
| `registry` | each `deployment_services` triplet | the module that provides it |

The add tool resolves and names the module itself when `module_id` is left out.

## Attributes

| Attribute | tflite, onnx, tensorflow, pytorch | registry |
|---|---|---|
| `package_reference` | the package ID | not set |
| `model_path` | `${packages.ml_model.<name>}/<model file>`; TensorFlow SavedModel: `${packages.ml_model.<name>}/` | `${packages.ml_model.<name>}` |
| `label_path` | `${packages.ml_model.<name>}/<labels file>`, when the package has one | not set |

Model file by framework: the first `.tflite`; `.onnx`; `.pb` or `.h5` (a `saved_model.pb` means the directory form); `.pt` or `.pth`. Labels: the first `.txt` file.

## Examples

**TFLite object detector trained by Viam** (model `my-det`):

```json
{
  "packages": [{ "name": "my-det", "package": "<org id>/my-det", "type": "ml_model", "version": "latest" }],
  "services": [
    {
      "name": "mlmodel-1", "api": "rdk:service:mlmodel", "model": "viam:mlmodel-tflite:tflite_cpu",
      "attributes": {
        "package_reference": "<org id>/my-det",
        "model_path": "${packages.ml_model.my-det}/my-det.tflite",
        "label_path": "${packages.ml_model.my-det}/labels.txt"
      }
    },
    {
      "name": "vision-1", "api": "rdk:service:vision", "model": "rdk:builtin:mlmodel",
      "attributes": { "mlmodel_name": "mlmodel-1", "default_minimum_confidence": 0.5, "camera_name": "camera-1" }
    }
  ]
}
```

**TensorFlow classifier trained by Viam** (model `my-cls`): service model `viam:mlmodel:tensorflow-cpu`, attributes

```json
{
  "package_reference": "<org id>/my-cls",
  "model_path": "${packages.ml_model.my-cls}/",
  "label_path": "${packages.ml_model.my-cls}/labels.txt"
}
```

plus the same vision service.

**ONNX or PyTorch model**: service model `viam:mlmodel:onnx-cpu` or `viam:mlmodel:torch-cpu`, `model_path` naming the model file, and `label_path` only when the package has a `.txt` file.

**Registry-framework model** (a robot policy whose `deployment_services` is `["viam-labs:arm-policy:policy"]`):

```json
{
  "packages": [{ "name": "my-policy", "package": "<org id>/my-policy", "type": "ml_model", "version": "latest" }],
  "services": [
    {
      "name": "policy-1", "api": "<api from search_configuration_blocks>", "model": "viam-labs:arm-policy:policy",
      "attributes": { "model_path": "${packages.ml_model.my-policy}" }
    }
  ]
}
```

The module's other attributes (the arm, cameras and so on a policy drives) come from its documentation, which `get_registry_item_information` returns.

## Forms an existing config may hold

- `rdk:builtin:tflite_cpu`: the TFLite service built into older viam-server versions, deprecated in favor of `viam:mlmodel-tflite:tflite_cpu`.
- `${packages.<name>}`: the older placeholder form, which viam-server resolves as an `ml_model` package. A package entry is still in use while either form names it.
- `model_source`: an attribute the app reads as naming a package when it matches existing config, and never writes.
