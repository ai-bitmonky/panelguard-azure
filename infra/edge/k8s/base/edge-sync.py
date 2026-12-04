"""edge-sync STUB: store-and-forward upload + model pull for one PanelGuard edge site.

What the production version does (replace this stub; keep the contract):
  1. Upload: every file in /spool/outbox (inspection results JSONL, review decisions, audit records, sampled
     images) is uploaded to the data lake (container raw-images / audit) and moved to /spool/sent only after the
     upload is confirmed. On a WAN outage files simply accumulate: nothing is lost while pg-spool has space.
  2. Model pull: if /models/<PG_MODEL_NAME>/<PG_MODEL_VERSION>/ is missing, download that registered model version
     (ONNX + model card + thresholds), verify its sha256 against the model card, then move it into place atomically.
Managed Azure alternatives to writing this yourself: Azure Container Storage enabled by Azure Arc (cloud-ingest
edge volumes) for step 1, and an Azure IoT Operations data flow for the result events.
Identity: Arc workload identity federation or a pull-only credential from the Azure Key Vault Secret Store
extension; never a storage account key.

This stub only REPORTS what it would do. It never deletes anything.
"""
import os
from pathlib import Path

outbox = Path(os.environ.get("PG_SPOOL_DIR", "/spool/outbox"))
model_dir = Path("/models") / os.environ.get("PG_MODEL_NAME", "panelguard-clf") / os.environ.get("PG_MODEL_VERSION", "0")

pending = sorted(p for p in outbox.glob("**/*") if p.is_file()) if outbox.exists() else []
print(f"[edge-sync stub] outbox={outbox} pending_files={len(pending)} pending_bytes={sum(p.stat().st_size for p in pending)}")
print(f"[edge-sync stub] model {model_dir} present={model_dir.is_dir() and any(model_dir.iterdir())}")
print("[edge-sync stub] no upload or download performed (stub). See infra/edge/README.md.")
