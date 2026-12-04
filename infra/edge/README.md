# PanelGuard at the edge

The inspection decision must be made at the line, in the station's takt time, and keep working when the WAN is down.
So `pg-inference` (FastAPI + ONNX Runtime) and the operator console run on a small computer next to the EL station.
The cloud is used for training, the model registry, fleet configuration, analytics and long-term evidence.

Two ways to run it. Both use the same container images (`docker/Dockerfile.inference`, `docker/Dockerfile.console`).

| | `k8s/` — Azure Arc-enabled Kubernetes + Azure IoT Operations | `iotedge/` — Azure IoT Edge |
|---|---|---|
| Choose when | a site with several lines or stations, an OT/IT team that can run Kubernetes, or a plan to add more edge workloads | one station, one box, no Kubernetes skills on site |
| Runtime | K3s or AKS Edge Essentials (AKS enabled by Azure Arc on Windows IoT) | IoT Edge 1.5 (LTS) runtime on Linux or EFLOW |
| Rollout | GitOps (Flux v2 via the Arc `microsoft.flux` extension): merge a PR → the cluster converges | IoT Hub deployment manifest (`az iot edge set-modules` or layered deployments) |
| Line integration | Azure IoT Operations: MQTT broker, OPC UA connector to the PLC, data flows to the cloud | edgeHub routes; OPC Publisher module for OPC UA |
| Rollback | revert one commit (model version lives in a ConfigMap) | re-apply the previous deployment manifest |
| Registry auth | pull-only credential in a Kubernetes secret `acr-pull`, synced from Key Vault by the Azure Key Vault Secret Store extension | `registryCredentials` from an ACR token with a pull-only scope map; values come from the pipeline, never from git |

## Folder map

```
k8s/
  base/                 Deployment/Service/PVC for pg-inference and pg-console, edge-sync CronJob (stub),
                        NetworkPolicies (default deny + needed flows), ServiceAccounts, namespace (PSA "restricted")
  components/shadow/    second inference Deployment that scores the same images with the candidate model
  overlays/dev/         lab / test bench box
  overlays/line-l2/     ring 1 "canary line": PUNE-01 / L2 / EL-03, with the shadow component
  overlays/line-l1/     ring 2 "all lines"
  flux/                 GitRepository + one Flux Kustomization per ring (what `az k8s-configuration flux create` makes)
iotedge/
  deployment.template.json   single-station alternative (pginference + pgconsole modules)
```

## How a model version moves (and moves back)

1. The Azure ML pipeline registers version N only if the release gate passes (`ml/`, `.github/workflows/ml-train.yml`).
2. **Shadow**: a PR sets `pg-model-shadow` → `PG_MODEL_VERSION=N` in `overlays/line-l2`. The shadow pod scores the same
   images; its results go to the spool for comparison and never to the PLC or the operator.
3. **Canary line**: after the shadow comparison is reviewed, a PR sets `pg-model` → `PG_MODEL_VERSION=N` in `overlays/line-l2`.
4. **All lines**: after the observation window, the same change in `overlays/line-l1`.
5. **Rollback** = `git revert <commit>` + merge. Flux re-applies the previous ConfigMap (the name carries a content hash, so
   the Deployment rolls back to pods that load version N-1, which is still on the node's `pg-models` volume).

Safety built into the manifests: `maxUnavailable: 0`; an init container refuses to start a pod whose model is not on the
node; readiness = `/readyz` (model loaded **and** golden self-test passed), so a broken model never receives traffic.
`.github/workflows/ml-release.yml` opens these PRs and records who approved them.

## Arc onboarding prerequisites (ask the site and platform teams)

* An edge machine that meets the K3s / AKS Edge Essentials requirements, with a supported OS, time sync (NTP) and a disk
  sized for the spool (see below). GPU only if the benchmark says CPU is too slow (see sizing).
* Outbound HTTPS (443) from the edge machine to the Azure Arc endpoints, Microsoft Container Registry (or your ACR only, if
  you mirror the Arc extension images), your ACR, and the storage account — directly or through the site proxy.
  Get the current endpoint list from the Azure Arc "network requirements" page on Microsoft Learn at deployment time.
* Rights to onboard: a service principal or user with "Kubernetes Cluster - Azure Arc Onboarding" on the target resource
  group; resource providers `Microsoft.Kubernetes`, `Microsoft.KubernetesConfiguration`, `Microsoft.ExtendedLocation`
  (and `Microsoft.IoTOperations`, `Microsoft.DeviceRegistry`, `Microsoft.SecretSyncController` for Azure IoT Operations)
  registered.
* Commands (run by the platform team; review them first):

```bash
az connectedk8s connect --name arc-pune01-l2 --resource-group <rg> --location <region>
az k8s-extension create --name flux --extension-type microsoft.flux \
  --cluster-name arc-pune01-l2 --resource-group <rg> --cluster-type connectedClusters
az k8s-configuration flux create --name panelguard --cluster-name arc-pune01-l2 --resource-group <rg> \
  --cluster-type connectedClusters --namespace flux-system --scope cluster \
  --url https://github.com/<org>/panelguard-azure --branch main \
  --kustomization name=panelguard path=./infra/edge/k8s/overlays/line-l2 prune=true
```

## Azure IoT Operations: role in this design

* **MQTT broker** (in the `azure-iot-operations` namespace) is the local message bus. Topic convention:
  `pg/<site>/<line>/<station>/result` — e.g. `pg/PUNE-01/L2/EL-03/result` carries one `InspectionResult` JSON per cell.
  Related topics: `pg/<site>/<line>/<station>/request` (image reference from the camera PC) and
  `pg/<site>/<line>/<station>/status` (health, model version).
* **OPC UA connector** talks to the PLC: it reads the "cell present / part id" tags and writes the PASS / STOP / REVIEW
  decision tag. PanelGuard never writes to the PLC directly; only the connector does, and only the lane from the primary
  inference pod (never the shadow).
* **Data flows** forward results and status to Event Hubs (`inspection-events`) in the cloud, buffering while offline.
* The NetworkPolicies allow exactly: line integration → inference (8000), inference → MQTT broker TLS listener (18883),
  console → inference, ingress controller → console, edge-sync → HTTPS 443, everyone → DNS.

## Offline behaviour (WAN down)

* Inspection continues: model, thresholds and policy are local. Nothing in the decision path calls the cloud.
* Results, review decisions and audit records go to `/spool/outbox` (PVC `pg-spool`) and are uploaded when the link
  returns (edge-sync). Size `pg-spool` as: images or results per hour × the longest outage you must survive × average size.
* Model updates and configuration changes wait; the line keeps the last good version.
* If the model cannot load or the self-test fails, `/readyz` is false and the policy returns `NO_VERDICT` → every part goes
  to a person (fail safe). It never becomes PASS.
* `edge-sync` is shipped as a **stub** that only reports what it would upload/download. Replace it with your chosen
  mechanism (for example Azure Container Storage enabled by Azure Arc cloud-ingest volumes for files, and IoT Operations
  data flows for events) before production.

## Sizing guidance (no numbers invented here)

* Measure, do not guess: run `python -m pg_inference.bench` on the candidate edge machine with the exported ONNX model at
  the production input size. Read p95 latency and images/s and compare with the station takt time and the cells per module.
* Start on CPU (ONNX Runtime). Add a GPU (and the ONNX Runtime GPU build in a separate image) only if p95 on CPU does not fit
  the takt budget with headroom for reshoots and the shadow pod.
* Set `resources.requests/limits` and `PG_ORT_THREADS` in the overlay from that benchmark. The values in `base/` are
  starting points, not measurements.
* Memory: the model file size × a small factor for the runtime plus the image batch; check with the benchmark under load.

## Validation status

`kustomize build` of all three overlays and `kubeconform -strict` (Kubernetes 1.31 schemas + Flux CRD schemas) pass.
The IoT Edge template is well-formed JSON. Nothing here has been applied to a real cluster or IoT Hub.
