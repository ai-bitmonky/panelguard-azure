"""Edge manifests: Kustomize structure, hardened pods, default-deny network, GitOps rollback via ConfigMap."""
from __future__ import annotations

import json
import subprocess

import pytest
from infra_testutil import EDGE, load_yaml, load_yaml_all, tool

K8S = EDGE / "k8s"
OVERLAYS = ["dev", "line-l2", "line-l1"]


def _base_objects() -> list[dict]:
    kz = load_yaml(K8S / "base" / "kustomization.yaml")
    objs = []
    for r in kz["resources"]:
        objs += load_yaml_all(K8S / "base" / r)
    return objs


def _by_kind(objs, kind):
    return {o["metadata"]["name"]: o for o in objs if o["kind"] == kind}


def test_kustomize_layout():
    base = load_yaml(K8S / "base" / "kustomization.yaml")
    for r in base["resources"]:
        assert (K8S / "base" / r).exists(), r
    gens = {g["name"] for g in base["configMapGenerator"]}
    assert {"pg-model", "pg-site"} <= gens
    for o in OVERLAYS:
        kz = load_yaml(K8S / "overlays" / o / "kustomization.yaml")
        assert "../../base" in kz["resources"]
        model = [g for g in kz["configMapGenerator"] if g["name"] == "pg-model"]
        assert model and any(lit.startswith("PG_MODEL_VERSION=") for lit in model[0]["literals"]), (
            f"{o}: model version must live in the pg-model ConfigMap (rollback = revert one commit)"
        )
        names = {i["name"] for i in kz["images"]}
        assert names == {"panelguard/inference", "panelguard/console"}


def test_inference_pod_is_hardened_and_probed():
    dep = _by_kind(_base_objects(), "Deployment")["pg-inference"]
    spec = dep["spec"]["template"]["spec"]
    assert dep["spec"]["strategy"]["rollingUpdate"]["maxUnavailable"] == 0
    assert spec["securityContext"]["runAsNonRoot"] is True
    assert spec["automountServiceAccountToken"] is False
    c = spec["containers"][0]
    assert c["readinessProbe"]["httpGet"]["path"] == "/readyz"
    assert c["livenessProbe"]["httpGet"]["path"] == "/healthz"
    assert c["securityContext"]["readOnlyRootFilesystem"] is True
    assert c["securityContext"]["allowPrivilegeEscalation"] is False
    assert c["securityContext"]["capabilities"]["drop"] == ["ALL"]
    assert "limits" in c["resources"] and "requests" in c["resources"]
    mounts = {m["mountPath"]: m for m in c["volumeMounts"]}
    assert mounts["/models"].get("readOnly") is True
    assert spec["initContainers"][0]["name"] == "wait-for-model"


def test_all_workloads_non_root_read_only():
    objs = _base_objects()
    pods = [d["spec"]["template"]["spec"] for d in _by_kind(objs, "Deployment").values()]
    pods += [c["spec"]["jobTemplate"]["spec"]["template"]["spec"] for c in _by_kind(objs, "CronJob").values()]
    assert len(pods) >= 3
    for p in pods:
        assert p["securityContext"]["runAsNonRoot"] is True
        for c in p["containers"]:
            assert c["securityContext"]["readOnlyRootFilesystem"] is True


def test_network_policy_default_deny():
    pols = _by_kind(_base_objects(), "NetworkPolicy")
    deny = pols["default-deny-all"]["spec"]
    assert deny["podSelector"] == {} and set(deny["policyTypes"]) == {"Ingress", "Egress"}
    assert "ingress" not in deny and "egress" not in deny
    assert len(pols) >= 5


def test_flux_objects():
    repo = load_yaml(K8S / "flux" / "gitrepository.yaml")
    assert repo["kind"] == "GitRepository" and repo["apiVersion"].startswith("source.toolkit.fluxcd.io/")
    ks = load_yaml_all(K8S / "flux" / "kustomizations.yaml")
    paths = {k["spec"]["path"] for k in ks}
    assert all(k["kind"] == "Kustomization" and k["spec"]["prune"] is True for k in ks)
    for p in paths:
        assert (EDGE.parent.parent / p.lstrip("./")).is_dir(), p


def test_iotedge_template():
    d = json.loads((EDGE / "iotedge" / "deployment.template.json").read_text())
    mods = d["modulesContent"]["$edgeAgent"]["properties.desired"]["modules"]
    assert {"pginference", "pgconsole"} <= set(mods)
    co = mods["pginference"]["settings"]["createOptions"]
    assert co["User"] == "10001:10001" and co["HostConfig"]["ReadonlyRootfs"] is True
    creds = d["modulesContent"]["$edgeAgent"]["properties.desired"]["runtime"]["settings"]["registryCredentials"]["acr"]
    assert creds["password"].startswith("$"), "registry password must be a placeholder, never a literal"


@pytest.mark.skipif(tool("kustomize") is None, reason="kustomize not on PATH")
def test_overlays_render(tmp_path):
    for o in OVERLAYS:
        proc = subprocess.run([tool("kustomize"), "build", str(K8S / "overlays" / o)], capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
        (tmp_path / f"{o}.yaml").write_text(proc.stdout)
        assert "REGISTRY.azurecr.io/panelguard/inference" in proc.stdout
    if tool("kubeconform"):
        proc = subprocess.run(
            [tool("kubeconform"), "-strict", "-summary", "-kubernetes-version", "1.31.0", "-schema-location", "default",
             "-skip", "GitRepository,Kustomization", *[str(tmp_path / f"{o}.yaml") for o in OVERLAYS]],
            capture_output=True, text=True, timeout=120,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
