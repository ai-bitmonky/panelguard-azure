# Known limitations

What is unfinished or uncertain in this repository, and what to do about each item. Everything here was still true on
2 December 2026. "Verified" in this repository means: offline tests pass, Bicep builds and lints clean, workflows,
manifests and Dockerfiles lint clean. Nothing was deployed to Azure.

## Identity and security

| Limitation | What to do |
|---|---|
| The Easy Auth header mapping (`pg_common.entra`) is unit-tested with realistic headers, never against a real Microsoft Entra tenant. | In the dev subscription, sign in as one test user per app role and run the checks at the end of [runbooks/identity-and-auth.md](runbooks/identity-and-auth.md). |
| `easy-auth` trusts `X-MS-CLIENT-PRINCIPAL` because the platform sets it; anyone who reaches a container by another route can forge it. | Keep every app reachable only through its ingress (pre-flight 5.5d); no extra TCP ports, no second ingress, no port-forwarding. |
| Built-in authentication on apps with **internal** ingress (`pg-agents-api`, `pg-mcp`) and token needs for app-to-app calls inside the environment are not confirmed on Microsoft Learn (the page describes external ingress). | Verify in dev: call each internal app without a token (expect 401) and with a managed identity token (expect 200). |
| The console in Azure accepts bearer tokens only (401 for unauthenticated browsers, no client secret, no token store). Interactive sign-in is not configured. | Decide with the security team: `RedirectToLoginPage` with ID-token sign-in on the app registration, or a front end that obtains tokens, or API Management. |
| Users in many groups can get an "overage" token without a `groups` claim; they then see no restricted documents. | Use "groups assigned to the application" in the token configuration, or add a Microsoft Graph group lookup. |
| A principal without a site claim and without `PG_DEFAULT_SITE` has no site restriction. | Set `PG_DEFAULT_SITE` for a single-site deployment, or issue a site claim (directory extension). |
| The edge console has no authentication layer (`PG_AUTH_MODE=none`, every call 401). | Put an Entra-validating reverse proxy in front of it, or validate the JWT in-process with `pg_inference.auth.set_principal_resolver()`. |
| Edge inference (`PG_AUTH_MODE=service`) relies on Kubernetes NetworkPolicy alone; there is no mutual TLS. | Add a service mesh with mTLS between the line integration and inference if the site's OT security rules require it. |
| The `pg-mcp` container runs as one fixed identity (`PG_PRINCIPAL=agent.investigator`) rather than as each caller. | Start it with `python -m pg_mcp --http 0.0.0.0:8000 --easy-auth` when per-caller identity is wanted, and assign the `agent` app role to the calling identity. |
| Issued approvals (`pg_common.approvals`) are an append-only JSON Lines file under `PG_STATE_DIR`; whoever can write that file can issue approvals. | Move the record to PostgreSQL with write access only for the approval service's identity, and protect it like the audit log. |
| `tools.make_approval` issues an approval for whatever authorised `Principal` object it is given in-process. | Call it (or `approvals.issue_approval`) only with the authenticated caller; never with an identity named in model output or documents. Keep this as a code-review rule. |
| The heuristic prompt-injection shield is English-only and regex-based (advisory by design). `AzurePromptShield` is tested with a fake client only; the Entra scope for Prompt Shields is not confirmed. | Test Azure AI Content Safety Prompt Shields in dev before relying on it; keep the code-level policy checks either way. |
| The Azure Monitor tracing exporter is only tested for its fallback (`azure-monitor-opentelemetry` is not installed or pinned). | Add and pin the package when Application Insights export is switched on, then test in dev. |

## Agents

| Limitation | What to do |
|---|---|
| The work-order idempotency key is `proposal_id:content_hash`. Two cases with identical proposals would share it; the workflow avoids this by starting the justification with `Case <case_id>:`. | Keep that prefix, or add the case id to the key when work orders move to a real system. |
| The tool-calling agent variant resumes only at the approval gate; crash-and-resume is shown on the plain and Microsoft Agent Framework engines. | Use the plain or graph engine where mid-run recovery matters. |
| Agent comparison numbers use the scripted stub model (tokens about characters ÷ 4, latency without model time) and an illustrative price. | Re-measure with the real model deployment and the client's price list before quoting them. |
| Day 3 README outputs were captured with `PG_KNOWLEDGE=baseline`; with the full RAG pipeline the criterion citation line can differ. | Regenerate that line if the trainer demonstrates with the default knowledge source. |
| After an approval resume, the graph engine's report keeps the original run's trace id (the resume has its own trace). | Search both trace ids when following one case end to end. |
| Agent-to-agent: the deadline field, Entra Agent ID status and hosted-agent A2A exposure are not verified against the A2A specification or Microsoft Learn (see `src/pg_agents/a2a/A2A_PROTOCOL_NOTES.md`). | Check the current specification and Foundry documentation before building on them. |
| The Azure hosting statements in `src/pg_mcp/azure/README.md` (Functions MCP extension, self-hosted SDK servers) were not re-verified on Microsoft Learn. | Check the current Learn pages before choosing the MCP hosting option. |

## RAG

| Limitation | What to do |
|---|---|
| `AzureSearchRetriever` is tested with a fake client only, never against a live Azure AI Search service. | Seed a dev index and run the Day 2 benchmark against it. |
| Document-level ACL support in Azure AI Search: Learn says ACL/RBAC filtering is GA in REST API 2026-10-01; SDK support was not checked. `acl_groups` is retrievable so the client can re-check hits. | Confirm SDK support; keep the client-side re-check. |
| IDF statistics and the TF-IDF/SVD model are fitted on all chunks, including restricted ones (restricted chunks are never ranked or returned). | Mention it in the security review; Azure AI Search behaves the same way. |
| Faithfulness is 1.00 by construction with the extractive stub model; real-model numbers are unknown. Remaining failures: dev D07, D22, D24, D25; held-out H08, H12, H13. | Re-run the Day 2 evaluation with the real model deployment before quoting answer quality. |

## Vision and MLOps

| Limitation | What to do |
|---|---|
| All lab images are synthetic; synthetic accuracy says nothing about a real line. Real-data numbers come only from [evidence/EVIDENCE.md](evidence/EVIDENCE.md). | Validate on client data with the rules in `labs/capstone/accuracy_validation_rules.md`. |
| Azure ML YAML was checked with yamllint and review only, not with the `az ml` CLI; `ml/compute/*.yml` contain `<subscription-id>` / `<resource-group>` placeholders. | Run `az ml ... --dry-run`/create in a dev workspace once. |
| `AzureMLRegistry` is tested with a fake MLflow client only. | Register and promote one model in a dev workspace. |
| The CI step that builds the `panelguard` wheel and registers the serving environment (`ml-train.yml`) has never run. | Run `ml-train` once in dev and check the environment image builds. |
| `scripts/get_elpv.py` was never run (network and licence step); it assumes ELPV's `labels.csv` is whitespace-separated. | Run it once on a connected machine and check the manifest. |
| Drift on small windows gives false alarms (a 120-cell window of an unchanged synthetic process gave PSI 0.89). | Use windows of 10 or more modules, as the Day 5 M4 lab does. |
| The Day 5 M2 pretrained example was captured with 600 cells, before the default grew to 1,200; lab timings come from a shared 2-core machine. | Treat them as orders of magnitude; re-time on the classroom laptops. |
| `docs/evidence/` scripts contain the absolute paths of the machine they ran on. | Adjust the paths at the top of each script before repeating the experiments (said in `docs/evidence/README.md`). |

## Infrastructure

| Limitation | What to do |
|---|---|
| No ARM deployment or what-if was run; Azure Policy interactions, API-version availability in the chosen region, Foundry model deployments and RBAC propagation are unverified. | Start with what-if in a dev subscription and work through [runbooks/azure-preflight-checklist.md](runbooks/azure-preflight-checklist.md). |
| No container image was built (`docker build`, `az acr build`); the default base image tag and its `python3 -m pip` are not confirmed. | Import the base image into ACR and build one image in dev first. |
| The GitHub Actions workflows were only linted, never run; the shell scripts were only checked with `bash -n`; the RBAC-Administrator condition string is untested against ARM. | Run each workflow once in a dev environment. |
| Flux / Azure Arc reconciliation and the IoT Edge deployment manifest are untested. | Reconcile the dev overlay on a test cluster before a line pilot. |
| `azd up` with resource-group scope is a beta feature of `azd`. | Prefer the pipeline path for test and prod. |
| The console probes are TCP in Bicep and HTTP on `/` at the edge, although the console now has `/healthz` and `/readyz`. | Switch the probes to `/healthz` and `/readyz` in `infra/main.bicep` and `infra/edge/k8s/base/console.yaml`. |
| Cloud apps read the synthetic reference world baked into the image; production data adapters (PostgreSQL, Search) are a follow-up. The edge `edge-sync` job is a stub. | Build the data adapters and the sync mechanism before production. |
| The Azure ML environment Dockerfiles (`ml/environments/{train,serve}/Dockerfile`) use `:latest` base images (hadolint DL3007 warning); the `docker/` Dockerfiles lint clean. | Pin the Azure ML base image tags you mirror into ACR. |
| Two linter findings are suppressed inline (diagnostic-settings API version, a what-if short-circuit). | Re-check them when the Bicep CLI or API versions change. |

## Classroom

| Limitation | What to do |
|---|---|
| `.vscode/mcp.json` starts the MCP server with `python` from VS Code's PATH, which may not be the project's virtual environment. | Follow the interpreter note in `labs/day3/m1_mcp_tools/README.md` (step 5) on every laptop before Day 3. |
| GitHub Copilot features (agent mode, MCP servers, prompt files, skills) depend on the client's Copilot policies. | Confirm the policy items in [runbooks/copilot-in-the-classroom.md](runbooks/copilot-in-the-classroom.md) with IT before the course; use the fallbacks listed there. |
| The Day 1 M3 governance lab uses lab-only identities (`sq.kiran`, a second-site operator, a deploy identity) that are not in the shared reference world. | Say so when presenting the lab; the reference world's only `supplier-quality` member is `aud.meera`. |
| The Day 5 M4 service output does not contain the planted EL-03 shift-B story, so an investigation on it finds less. | Expected; explain it when teams switch `PG_RECORDED_RESULTS`. |
| Lab starter files contain deliberate gaps and a few unused imports/variables that ruff reports. | Expected in starters; the solution files are the reference. |
