# Model, dataset and prompt versioning policy

Every decision PanelGuard makes must be traceable to: **model version + dataset version + policy version + (for LLM outputs)
prompt version + model deployment + retrieval configuration**. If one of these is missing, the decision cannot be audited.

## 1. What gets a version, and where it is recorded

| Artefact | Version format | Created by | Recorded in | Immutable after |
|---|---|---|---|---|
| Dataset | `<name>/<int>` e.g. `el-cells/3`, with `parent_version` | ML pipeline (split step) | `DatasetManifest.version`, Azure ML data asset version | freeze (status draft → frozen) |
| Test manifest | same, flagged `frozen_test` | ML lead + QE | manifest + release gate report | creation; never receives new labels |
| Model | `panelguard-clf/<int>` | ML pipeline (register step) | `ModelRecord` (`dataset_version`, `code_sha`, `onnx_sha256`, `preprocessing`, `calibration`, `thresholds`) | registration |
| Decision policy | `policy-<int>` | quality engineer (PR) | `Decision.policy_version` in every `InspectionResult` | merge |
| Hybrid policy | `hybrid-policy-<int>` | quality engineer (PR) | `HybridDecision.policy_version` | merge |
| Prompt | `<prompt>/<int>` e.g. `investigator/4` | PR with CODEOWNERS review | trace attribute on every LLM call | merge |
| LLM deployment | Foundry deployment name + model version | platform owner | trace attribute; `Answer.usage` | — |
| Retrieval configuration | `rag-config-<int>` (index name, filters, k, reranker) | ML engineer (PR) | trace attribute; Day 2 results table | merge |
| Infrastructure | Git tag | GitHub Actions | deployment log | tag |

## 2. Rules

1. **No silent change.** Any change to data, labels, model, thresholds, calibration, prompt or retrieval settings creates a new
   version. Never overwrite in place.
2. **Lineage both ways.** From a decision you can find the model, from the model the dataset and code, from the dataset the images
   and labels (with annotators and agreement).
3. **Frozen test set.** The acceptance test manifest is frozen. Reviewer labels go into the next *training* dataset version only.
4. **Compare by version.** Dashboards and reports always show the versions being compared (curriculum p.18 improvement dashboard).
5. **Reproducible.** Seeds, package versions and the container image digest are recorded in the MLflow run.
6. **Approved releases only.** Only versions that passed the release gate and a named approval reach the edge (release lifecycle).
7. **Prompts are code.** Prompts live in Git, are reviewed like code, and the runtime reads only merged, versioned prompts.
8. **Retire, do not delete.** Old models are `archived`, not deleted, while any decision they made is retained.
