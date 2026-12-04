# Tested installs

Each file is the `pip freeze` of a brand-new virtual environment in which the repository's tests were run and passed
on 2 December 2026 (Linux x86-64). Use one as a constraints file to reproduce that exact set:

```bash
pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt -c requirements/tested/py312-days1to4.txt
```

| File | Python | Installed | Tests run |
|---|---|---|---|
| `py311-days1to4.txt` | 3.11 | `dev.txt` + `rag.txt` + `agents.txt` | Days 1-4 labs and their unit tests |
| `py312-days1to4.txt` | 3.12 | same | same |
| `py313-days1to4.txt` | 3.13 | same | same |
| `py312-all.txt` (when present) | 3.12 | the above + `vision.txt` | the whole suite, Day 5 included |

Python 3.10 is not supported: the Microsoft Agent Framework and current FastAPI need 3.11 or newer.

## Use by `scripts/offline_packages.py`

`download` uses the matching file here as a constraints file (`--constraints auto`). Example: Python 3.12, all days uses
`py312-all.txt`. These files are Linux `pip freeze` files. Some pinned versions have no wheel for another system.
In that case the script downloads again without constraints and writes this into `MANIFEST.txt`.
Found on 3 December 2026 (Python 3.12):

| Target | Tested versions used? | Reason |
|---|---|---|
| Windows | yes | — |
| macOS Apple silicon, macOS 14 or newer | yes | — |
| macOS Apple silicon, `--macos-version 12.0` | no | torch 2.15 needs macOS 14; pip takes torch 2.11.0 and onnxruntime 1.19.2 |
| macOS Intel, Days 1-4 | no | cryptography 50.0.2 has no Intel Mac wheel; pip takes cryptography 48.0.1 |
| macOS Intel, all days | not possible | torch has no Intel Mac wheel newer than 2.2.2; `vision.txt` needs 2.4 or newer |
| Linux, Days 1-4 | yes | — |

No package needed to be built from source. Every package has a wheel for Windows and macOS Apple silicon (all days),
and for Linux and macOS Intel (Days 1-4; Linux Day 5 was not downloaded). Windows and macOS installs were not tested here. Only the downloads for them were tested.
