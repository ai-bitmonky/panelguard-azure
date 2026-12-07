# Stages

One page per stage, generated from `capstone_service/build/stages.json`. Build S1 to S8 in order; X1 to X3 are
optional. The full text of each stage is in the roadmap, section 6.

| Stage | Page | Effort | Required | Check |
|---|---|---|---|---|
| S1 | [Ingest and chunk](01_ingest/README.md) | long | Required | `check_s01` |
| S2 | [Index](02_index/README.md) | medium | Required | `check_s02` |
| S3 | [Retrieve](03_retrieve/README.md) | medium | Required | `check_s03` |
| S4 | [Grounded answer](04_answer/README.md) | medium | Required | `check_s04` |
| S5 | [MCP servers and client](05_tools/README.md) | long | Required | `check_s05` |
| S6 | [LangGraph workflow](06_graph/README.md) | long | Required | `check_s06` |
| S7 | [Evaluation runner](07_evaluate/README.md) | long | Required | `check_s07` |
| S8 | [Final test and report](08_final/README.md) | short | Required | `check_s08` |
| X1 | [Observability](09_observe/README.md) | medium | Optional | `check_x1` |
| X2 | [Skill: write the service report](10_skill/README.md) | short | Optional | `check_x2` |
| X3 | [Agent to agent](11_agents/README.md) | medium | Optional | `check_x3` |

See where you are: `python -m capstone_service.build.status`
