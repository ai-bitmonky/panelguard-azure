---
applyTo: "tests/**/*.py,labs/**/test_*.py"
description: "How PanelGuard tests are written: offline, fast, deterministic"
---
# Tests in PanelGuard
* pytest only. Tests must pass with **no network**, no API key and no Azure subscription.
* Use the shared fixtures from the root `conftest.py`: `world` (paths of the reference world, read-only), `principals`
  (the reference people), `isolated_state` (temp audit/trace/state folders). Never write into `data/world/`.
* Azure adapters are tested with a fake client object injected into the adapter, never with a real endpoint.
* Each test < 60 s on 2 CPU cores; training tests use the tiny smoke config.
* Test the fail-safe paths explicitly: unknown principal -> denied; broken image -> `NO_VERDICT`; injected text in a document
  -> no permission change.
* Assert on contract objects from `pg_common.schemas`, not on printed text.
* Name tests after the behaviour: `test_unknown_role_is_denied`, `test_corrupt_image_goes_to_no_verdict`.
