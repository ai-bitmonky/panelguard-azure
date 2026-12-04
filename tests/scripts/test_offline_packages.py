"""Unit tests for scripts/offline_packages.py (no network, no pip calls)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "offline_packages.py"
_spec = importlib.util.spec_from_file_location("offline_packages", _PATH)
op = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(op)


def test_platform_tags_per_os():
    assert op.platform_tags("windows") == ["win_amd64"]
    assert op.platform_tags("macos-arm") == ["macosx_14_0_arm64"]
    assert op.platform_tags("macos-intel") == ["macosx_12_0_x86_64"]
    assert op.platform_tags("macos-arm", "12.0") == ["macosx_12_0_arm64"]
    linux = op.platform_tags("linux", glibc="2.28")
    assert linux[0] == "manylinux_2_28_x86_64" and "manylinux_2_17_x86_64" in linux
    assert linux[-1] == "manylinux2014_x86_64"


@pytest.mark.parametrize("bad", [("macos-arm", "fourteen", "2.28"), ("linux", None, "2.5"), ("linux", None, "3.1")])
def test_platform_tags_reject_bad_values(bad):
    with pytest.raises(op.UserError):
        op.platform_tags(*bad)


def test_marker_environment_is_the_target_not_this_machine():
    win = op.marker_environment("windows", "3.11")
    assert win["sys_platform"] == "win32" and win["platform_system"] == "Windows" and win["os_name"] == "nt"
    assert win["python_version"] == "3.11" and win["python_full_version"] == "3.11.0"
    mac = op.marker_environment("macos-arm", "3.12.7")
    assert mac["sys_platform"] == "darwin" and mac["platform_machine"] == "arm64"
    assert mac["python_version"] == "3.12" and mac["python_full_version"] == "3.12.7"


def test_parse_arguments():
    a = op.build_parser().parse_args(["download", "--os", "linux", "--days", "1-4"])
    assert (a.os, a.python, a.days, a.dest, a.torch_cpu_index) == ("linux", "3.12", "1-4", "wheelhouse", None)
    a = op.build_parser().parse_args(["download", "--os", "linux", "--no-torch-cpu-index"])
    assert a.torch_cpu_index is False
    a = op.build_parser().parse_args(["install", "--from", "x"])
    assert a.from_ == "x"
    with pytest.raises(SystemExit):
        op.build_parser().parse_args(["download", "--os", "solaris"])
    with pytest.raises(op.UserError):
        op.parse_python("3")


def test_missing_packages_reads_both_pip_error_forms():
    old = ("ERROR: Could not find a version that satisfies the requirement torch<3,>=2.4 (from versions: 2.2.2)\n"
           "ERROR: No matching distribution found for torch<3,>=2.4\n")
    assert op.missing_packages(old) == ["torch<3,>=2.4"]
    new = ("Additionally, some packages in these conflicts have no matching distributions available for your "
           "environment:\n    cryptography\n\nTo fix this you could try to:\n")
    assert op.missing_packages(new) == ["cryptography"]


def test_constraints_and_build_requirements_come_from_the_repo():
    assert op.default_constraints("3.12", "1-4").name == "py312-days1to4.txt"
    assert op.default_constraints("3.12", "all").name in ("py312-all.txt", "py312-days1to4.txt")
    assert op.default_constraints("3.9", "1-4") is None
    assert any(r.startswith("setuptools") for r in op.build_requirements())


def test_install_commands_never_use_the_network(tmp_path):
    cmds = op.install_commands(tmp_path, vision=False)
    assert all("--no-index" in c for c in cmds)
    assert "requirements/vision.txt" not in cmds[0]
    assert cmds[1][-2:] == ["-e", "."]
    assert "requirements/vision.txt" in op.install_commands(tmp_path, vision=True)[0]
