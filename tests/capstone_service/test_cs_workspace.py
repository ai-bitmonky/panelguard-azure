"""The participant workspace: skeletons report 'to do' (never a false FAIL), the stage pages match the single source,
the runner command line, the tools' messages, plain ASCII, no reference code, the world is unchanged."""
import contextlib
import importlib
import io
import json
import re
from pathlib import Path

import pytest

import capstone_service
from capstone_service.build._stages import STAGES

PKG = Path(capstone_service.__file__).resolve().parent
ROOT = PKG.parent


@pytest.mark.parametrize("stage", STAGES, ids=[s[0] for s in STAGES])
def test_skeleton_reports_todo(stage):
    mod = importlib.import_module(f"capstone_service.build.checks.{stage[2]}")
    from capstone_service.build.checks._common import run_checks

    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        code, results = run_checks(stage[0], "t", mod.MODULE, mod.CHECKS, [])
    assert code == 1
    assert all(r[1] in ("to do", "skip") for r in results), results


def test_stage_pages_match_single_source():
    from capstone_service.build import make_stage_pages
    from capstone_service.build.pipeline import s07_evaluate

    with contextlib.redirect_stdout(io.StringIO()):
        assert make_stage_pages.main(["--check"]) == 0
    doc = json.loads((PKG / "build" / "stages.json").read_text(encoding="utf-8"))
    assert [s["id"] for s in doc["stages"]] == [s[0] for s in STAGES]
    assert [s["roadmap_section"] for s in doc["stages"]] == [s[6] for s in STAGES]
    assert all(len(s["hints"]) == 3 and 8 <= len(s["likely_errors"]) <= 10 for s in doc["stages"])
    keys = {o["key"] for o in doc["runner_options"]}
    assert keys == set(s07_evaluate.DEFAULTS) - {"name"}
    assert set(s07_evaluate.CHOICES) <= keys


def test_runner_command_line(tmp_path):
    from capstone_service.build.pipeline.s07_evaluate import CHOICES, DEFAULTS
    from capstone_service.given import runner_cli

    got = {}

    def fake(settings, world, runs):
        got.update(settings)
        return {"name": settings["name"], "ftf": 0.5, "ftf_low": 0.4, "ftf_high": 0.6, "n": 64, "seconds": 1}

    with contextlib.redirect_stdout(io.StringIO()):
        runner_cli(fake, DEFAULTS, CHOICES, ["--name", "x", "--chunking", "structure", "--top-k", "8",
                                             "--retries", "2"])
    assert got["chunking"] == "structure" and got["top_k"] == 8 and got["retries"] == 2 and got["loop"] == "off"
    with pytest.raises(SystemExit):
        with contextlib.redirect_stderr(io.StringIO()):
            runner_cli(fake, DEFAULTS, CHOICES, ["--name", "y", "--retrieval", "magic"])


def test_check_setup_wrong_world(tmp_path):
    from capstone_service._ui import entry
    from capstone_service.build import check_setup

    (tmp_path / "world").mkdir()
    (tmp_path / "world" / "MANIFEST.json").write_text("{}")
    for path, expect in [(tmp_path / "nowhere", "does not exist"), (tmp_path, "folder above the world"),
                         (tmp_path / "world" / "x", "does not exist")]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = entry(check_setup.main, ["--world", str(path)])
        out = buf.getvalue()
        assert code == 2 and expect in out and "Traceback" not in out, out
        out.encode("ascii")


def test_world_is_unchanged():
    from capstone_service.worldgen.__main__ import main

    with contextlib.redirect_stdout(io.StringIO()):
        assert main(["--check"]) == 0


def test_participant_files_are_ascii_and_clean():
    banned = [r"\bgroup [A-D]\b", r"\bgroups? A[-–]D\b", "trainer", "answer key", "use_reference",
              r"\bday [1-5]\b", r"\bminutes?\b.*\bstep\b"]
    for f in PKG.rglob("*"):
        if f.suffix not in (".py", ".md", ".json", ".csv") or "__pycache__" in f.parts:
            continue
        text = f.read_text(encoding="utf-8")
        text.encode("ascii")
        if "worldgen" in f.parts or "world" in f.parts:
            continue
        for b in banned:
            assert not re.search(b, text, re.I), (f, b)
    assert not (PKG / "reference").exists()


def test_compare_and_crosscheck(tmp_path):
    from capstone_service.build import compare, crosscheck

    def run(name, tickets, **settings):
        d = tmp_path / name
        d.mkdir()
        r = {"name": name, "settings": {"chunking": "fixed", **settings}, "n": len(tickets),
             "ftf": sum(tickets.values()) / len(tickets), "ftf_low": 0.1, "ftf_high": 0.9, "tickets": tickets,
             "diagnosis": 0.5}
        (d / "result.json").write_text(json.dumps(r))
        rows = "ticket_id,ftf,got_root_cause,got_action,got_parts,want_root_cause,want_action,want_parts,violations\n"
        rows += "".join(f"{t},{int(v)},a,b,,a,b,,\n" for t, v in tickets.items())
        (d / "tickets.csv").write_text(rows)
        return d

    a = run("baseline", {"D-001": True, "D-002": False})
    b = run("structure", {"D-001": False, "D-002": True}, chunking="structure")
    c = run("again", {"D-001": True, "D-002": False})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        compare.main([str(a), str(b)])
    assert "fixed  (1): D-002" in buf.getvalue() and "broken (1): D-001" in buf.getvalue()
    with contextlib.redirect_stdout(io.StringIO()):
        assert crosscheck.main([str(a), str(c)]) == 0
        assert crosscheck.main([str(a), str(b)]) == 2


def test_results_page_needs_own_s8(tmp_path):
    from capstone_service._ui import entry
    from capstone_service.build import results_page

    d = tmp_path / "baseline"
    d.mkdir()
    (d / "result.json").write_text(json.dumps({"name": "baseline", "settings": {}, "n": 2, "ftf": 0.5,
                                               "ftf_low": 0.0, "ftf_high": 1.0, "tickets": {}}))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = entry(results_page.main, ["--runs", str(d), "--out", str(tmp_path / "r.md")])
    assert code == 2 and "fill_results_page is not written yet" in buf.getvalue()


def test_mcp_json_starts_the_four_servers():
    cfg = json.loads((ROOT / ".vscode" / "mcp.json").read_text(encoding="utf-8"))
    names = {k for k in cfg["servers"] if k.startswith("halden-")}
    assert names == {"halden-registry", "halden-telemetry", "halden-parts", "halden-workorders"}
    for k in names:
        args = cfg["servers"][k]["args"]
        assert args[:2] == ["-m", "capstone_service.build.pipeline.s05_tools"] and args[3] == k.split("-")[1]
