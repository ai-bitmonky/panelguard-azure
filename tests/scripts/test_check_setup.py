"""Unit tests for scripts/check_setup.py (no network; one short real smoke run for Day 1)."""
from __future__ import annotations

import argparse
import importlib.util
import socket
import sys
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "check_setup.py"
_spec = importlib.util.spec_from_file_location("check_setup", _PATH)
cs = importlib.util.module_from_spec(_spec)
sys.modules["check_setup"] = cs  # dataclasses needs the module registered
_spec.loader.exec_module(cs)


@pytest.mark.parametrize(("version", "spec", "ok"), [
    ("2.15.0", ">=2.4,<3", True),
    ("2.2.2", ">=2.4,<3", False),
    ("3.0.0", ">=2.4,<3", False),
    ("2.15.0+cpu", ">=2.4,<3", True),
    ("0.17.6", ">=0.5", True),
    ("1.0rc1", ">=1.0", True),
    ("1.26.4", "==1.26.*", True),
    ("1.27.0", "==1.26.*", False),
    ("4.2", "~=4.1", True),
    ("5.0", "~=4.1", False),
    ("1.2", "", True),
])
def test_satisfies(version, spec, ok):
    assert cs.satisfies(version, spec) is ok


def test_read_requirements_follows_includes():
    dev = cs.read_requirements("requirements/dev.txt")
    assert "pytest" in dev and "pydantic" in dev  # pydantic comes from base.txt through "-r base.txt"
    assert dev["pydantic"] == ">=2.7,<3"
    vision = cs.read_requirements("requirements/vision.txt")
    assert "torch" in vision and "fastapi" in vision


def test_every_day_has_requirements_and_an_existing_smoke_target():
    for day in range(1, 6):
        assert cs.requirements_for_days([day])
        for f in cs.DAY_REQUIREMENTS[day]:
            assert (cs.REPO / f).is_file()
        assert (cs.REPO / cs.SMOKE[day][0]).is_dir()


@pytest.mark.parametrize(("text", "days"), [("all", [1, 2, 3, 4, 5]), ("1", [1]), ("1-4", [1, 2, 3, 4]), ("5", [5])])
def test_parse_days(text, days):
    assert cs.parse_days(text) == days


@pytest.mark.parametrize("bad", ["0", "6", "4-1", "x", "1-"])
def test_parse_days_rejects(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        cs.parse_days(bad)


def test_check_python():
    assert cs.check_python((3, 12, 7)).status == "PASS"
    assert cs.check_python((3, 11, 0)).status == "PASS"
    assert cs.check_python((3, 13, 1)).status == "PASS"
    assert cs.check_python((3, 10, 14)).status == "FAIL"
    assert cs.check_python((3, 14, 0)).status == "FAIL"


def test_port_in_use_is_a_warning():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    port = s.getsockname()[1]
    try:
        assert cs.check_port(port).status == "WARN"
    finally:
        s.close()


def test_missing_package_fails_with_the_install_command(monkeypatch):
    real = cs.md.version

    def fake(name):
        if name == "pytest":
            raise cs.md.PackageNotFoundError(name)
        return real(name)

    monkeypatch.setattr(cs.md, "version", fake)
    r = cs.check_packages(1)
    assert r.status == "FAIL" and "pytest missing" in r.detail and "requirements/dev.txt" in r.detail


def test_summary_exit_code():
    ok = [cs.Result("PASS", "a"), cs.Result("WARN", "b"), cs.Result("SKIP", "c")]
    assert cs.summary(ok)[0] == 0
    assert cs.summary(ok + [cs.Result("FAIL", "d")])[0] == 1


def test_main_exit_code_follows_required_items(monkeypatch, capsys):
    monkeypatch.setattr(cs, "run_checks", lambda *a, **k: [cs.Result("PASS", "x"), cs.Result("WARN", "y")])
    assert cs.main(["--day", "1"]) == 0
    monkeypatch.setattr(cs, "run_checks", lambda *a, **k: [cs.Result("FAIL", "x", "fix it")])
    assert cs.main([]) == 1
    out = capsys.readouterr().out
    assert "FAIL  x  fix it" in out and "RESULT: FAIL" in out


def test_smoke_test_ignores_pg_lab_target(monkeypatch):
    monkeypatch.setenv("PG_LAB_TARGET", "starter")
    env = cs._clean_env("tmp")
    assert "PG_LAB_TARGET" not in env and env["PG_STATE_DIR"].endswith(".state")


def test_day1_real_run():
    results = cs.run_checks([1], smoke=True)
    by_item = {r.item: r for r in results}
    assert by_item["Day 1 smoke test"].status == "PASS", by_item["Day 1 smoke test"].detail
    assert by_item["Reference data (data/world)"].status == "PASS"
