"""Generate the stage pages build/stages/NN_name/README.md (and the index) from build/stages.json.

python -m capstone_service.build.make_stage_pages          (rewrite the pages)
python -m capstone_service.build.make_stage_pages --check  (exit 1 when a page differs from stages.json)

The full text of every stage is in the roadmap, section 6, generated from the same stages.json, so code, pages and
roadmap cannot drift apart.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "stages.json"


def page(s: dict, ladder: list) -> str:
    done = "\n".join(f"- [ ] {d}" for d in s["done"])
    steps = "\n".join(f"{i}. {w}" for i, w in enumerate(s["walkthrough"], 1))
    errors = "\n".join(f"| {e['you_see'].replace('|', '/')} | {e['cause'].replace('|', '/')} | "
                       f"{e['fix'].replace('|', '/')} |" for e in s["likely_errors"])
    hints = "\n".join(f"{i}. {h}" for i, h in enumerate(s["hints"], 1))
    stuck = "\n".join(f"{i}. {x.replace('SX', s['id']).replace('check_sx', s['check'])}"
                      for i, x in enumerate(ladder, 1))
    path = f"capstone_service/build/pipeline/{s['file']}" + ("/__init__.py" if s["file"] == "x2_skill" else ".py")
    return f"""# {s['id']} {s['title']}

Effort: {s['effort']}. {s['who']}. Your file: `{path}`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
{s['roadmap_section']} (Stage {s['id']} {s['title']}). This page is generated from `capstone_service/build/stages.json`.

{s['what']}

## Contract
{s['contract']}

## Toy example
{s['toy_example']}

## Spec
{s['spec']}

## Check
```bash
python -m capstone_service.build.checks.{s['check']}
python -m capstone_service.build.status --explain --stage {s['id']}
```

## Walkthrough (plain steps, no code)
{steps}

## Hints (one at a time)
{hints}

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
{errors}

## Done when
{done}
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
{s['copilot_prompt']}
```

## When you are stuck (in this order)
{stuck}
"""


def index(doc: dict) -> str:
    rows = "\n".join(f"| {s['id']} | [{s['title']}]({s['folder']}/README.md) | {s['effort']} | {s['who']} | "
                     f"`{s['check']}` |" for s in doc["stages"])
    return f"""# Stages

One page per stage, generated from `capstone_service/build/stages.json`. Build S1 to S8 in order; X1 to X3 are
optional. The full text of each stage is in the roadmap, section 6.

| Stage | Page | Effort | Required | Check |
|---|---|---|---|---|
{rows}

See where you are: `python -m capstone_service.build.status`
"""


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    doc = json.loads(SOURCE.read_text(encoding="utf-8"))
    pages = {HERE / "stages" / s["folder"] / "README.md": page(s, doc["stuck_ladder"]) for s in doc["stages"]}
    pages[HERE / "stages" / "README.md"] = index(doc)
    if "--check" in argv:
        differ = [str(p) for p, t in pages.items() if not p.is_file() or p.read_text(encoding="utf-8") != t]
        print("stage pages match stages.json" if not differ else "differ from stages.json: " + ", ".join(differ))
        return 1 if differ else 0
    for p, t in pages.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"wrote {len(doc['stages'])} stage pages and the index from {SOURCE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
