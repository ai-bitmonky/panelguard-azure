# Azure Machine Learning assets (CLI v2)

What runs in the classroom: everything in `src/pg_vision` on a laptop CPU with synthetic data.
What these files add: the same code as Azure ML jobs, a pipeline with a release gate, a model registry, and a
managed online endpoint for cloud scoring and shadow tests. Nothing here has been deployed by us; the YAML is
valid YAML that follows the Azure ML CLI v2 schemas named in each file's `$schema` line.

| file | what it is |
|---|---|
| `environments/train/` | GPU training image (Dockerfile + `conda.yaml`) |
| `environments/serve/` | CPU serving image (ONNX Runtime + the `panelguard` wheel built by CI) |
| `data/dataset.yml` | URI-folder data asset: images + `manifest.json` (+ `manifest.frozen.json`) |
| `data/weights.yml` | the pretrained resnet18d weights as a data asset (no internet download inside jobs) |
| `compute/gpu-cluster.yml` | ALTERNATIVE ONLY (see below): 1x T4 GPU nodes, **min 0** (scale to zero), max 1, identity `id-ml` |
| `compute/cpu-cluster.yml` | ALTERNATIVE ONLY: CPU nodes for evaluation, export, bench, registration, identity `id-ml` |
| `jobs/train.yml` | one command job: `python -m pg_vision.train ...` |
| `pipelines/train_eval_register.yml` | audit -> split -> train -> evaluate -> export -> bench + gate -> register |
| `models/model.yml` | register a local bundle by hand (classroom) |
| `endpoints/online/` | managed online endpoint (Entra auth, no public network), blue/green deployments, `score.py` |
| `release_limits.yaml` | the limits the release gate checks (teaching defaults; QE owns the real ones) |

## Commands (run from `ml/`, after `az login` and `az account set`)

```bash
RG=rg-panelguard-dev; WS=mlw-panelguard-dev
az configure --defaults group=$RG workspace=$WS

# once: compute. NORMAL PATH: `azd provision` (infra/modules/ml.bicep) already created gpu-cluster and cpu-cluster
# with the user-assigned identity id-ml that holds the data roles. Do NOT also run the two lines below.
# ALTERNATIVE (a workspace not built by the Bicep module): fill <subscription-id>/<resource-group> in the YAML, then
#   az ml compute create -f compute/gpu-cluster.yml
#   az ml compute create -f compute/cpu-cluster.yml
# environments, data
az ml environment create -f environments/train/environment.yml
# serving environment: its Dockerfile installs the panelguard wheel, so build it and copy it in first
# (CI does the same in .github/workflows/ml-train.yml, step "Build the panelguard wheel ...")
(cd .. && python -m build --wheel --outdir dist . && cp dist/panelguard-*.whl ml/environments/serve/)
az ml environment create -f environments/serve/environment.yml
python -m pg_vision.pipeline prepare --out ../data/synth/v1 --n 3000 --size 224 --seed 7   # SYNTHETIC teaching set
az ml data create -f data/dataset.yml --set path=../data/synth/v1                          # uploads the folder
az ml data create -f data/weights.yml                                                      # file next to the YAML

# one training job, or the whole gated pipeline
az ml job create -f jobs/train.yml --stream
az ml job create -f pipelines/train_eval_register.yml --stream

# registry: the pipeline registers a CANDIDATE only. Promotion is a human step with the gate report attached.
az ml model list --name panelguard-clf -o table

# cloud endpoint: blue = production, green = candidate
az ml online-endpoint create -f endpoints/online/endpoint.yml
az ml online-deployment create -f endpoints/online/blue.yml --all-traffic
az ml online-deployment create -f endpoints/online/green.yml
az ml online-endpoint update -n pg-inspect --mirror-traffic "green=10"    # SHADOW: copies, answers ignored
az ml online-endpoint update -n pg-inspect --traffic "blue=90 green=10"   # CANARY: green answers 10 %
az ml online-endpoint update -n pg-inspect --traffic "blue=0 green=100"   # PRODUCTION
az ml online-endpoint update -n pg-inspect --traffic "blue=100 green=0"   # ROLLBACK (blue is still running)
az ml online-endpoint invoke -n pg-inspect --request-file endpoints/online/sample_request.json
```

## What needs quota or approval

* Compute clusters: one path only. `infra/modules/ml.bicep` creates `gpu-cluster` and `cpu-cluster` with identity
  `id-ml`; `ml/compute/*.yml` mirror it (same names, sizes, identity) for workspaces not built by that module.
* GPU training: vCPU quota for `Standard NCASv3_T4 Family` in the region (4 vCPU per node; the Bicep default is 1 node).
  Without GPU quota, set `compute: azureml:cpu-cluster` and `--size 128 --epochs 3`: slower, still a valid run.
* The managed online endpoint uses `Standard_D2as_v4` (CPU). Line-speed decisions should run at the edge
  (ONNX Runtime container on Azure Arc-enabled Kubernetes with Azure IoT Operations), not through this endpoint.
* Private networking: workspace with managed virtual network (or private endpoints), `public_network_access: disabled`,
  images mirrored into the workspace's Azure Container Registry.

## How MLflow tracking works

`pg_vision.train` calls `mlflow.start_run()` / `log_params` / `log_metrics` / `log_artifact`.
* Laptop: no `MLFLOW_TRACKING_URI` set -> a local file store `./mlruns` (`MLFLOW_ALLOW_FILE_STORE=true` is set for you).
  Browse it with `mlflow ui --backend-store-uri ./mlruns` (needs the full `mlflow` package).
* Azure ML job: Azure ML sets `MLFLOW_TRACKING_URI` to the workspace (`azureml://...`), so the same code logs to the
  job's run page with no change. `azureml-mlflow` is in the training image for that.
* Registry: the `register` step uses MLflow's model registry of the workspace through `AzureMLRegistry`
  (aliases `shadow` / `canary` / `production` + a `stage` tag). The pipeline identity holds only the `ml_engineer`
  app role, so it can register but never promote.

## The release gate

`python -m pg_vision.gates --candidate <evaluation_report.json> --limits release_limits.yaml --bench <bench.json>`
returns exit code 1 when any check fails, which fails the pipeline. Checks: accuracy of automated decisions (point
and Wilson lower bound), defect escape (Wilson upper bound), false rejects, review rate, weakest-variant recall,
calibration error, latency p95, enough test defects, and no regression against a baseline report when given.
A missing value is a failed check.
