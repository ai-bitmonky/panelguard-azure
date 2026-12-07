"""The stage list used by status, the stage pages and the tests."""
STAGES = [  # (id, file, check module, title, required or optional, page folder, roadmap section)
    ("S1", "s01_ingest", "check_s01", "Ingest and chunk", "required", "01_ingest", "6.1"),
    ("S2", "s02_index", "check_s02", "Index", "required", "02_index", "6.2"),
    ("S3", "s03_retrieve", "check_s03", "Retrieve", "required", "03_retrieve", "6.3"),
    ("S4", "s04_answer", "check_s04", "Grounded answer", "required", "04_answer", "6.4"),
    ("S5", "s05_tools", "check_s05", "MCP servers and client", "required", "05_tools", "6.5"),
    ("S6", "s06_graph", "check_s06", "LangGraph workflow", "required", "06_graph", "6.6"),
    ("S7", "s07_evaluate", "check_s07", "Evaluation runner", "required", "07_evaluate", "6.7"),
    ("S8", "s08_final", "check_s08", "Final test and report", "required", "08_final", "6.8"),
    ("X1", "x1_observe", "check_x1", "Observability", "optional", "09_observe", "6.9"),
    ("X2", "x2_skill", "check_x2", "Skill: write the service report", "optional", "10_skill", "6.10"),
    ("X3", "x3_agents", "check_x3", "Agent to agent", "optional", "11_agents", "6.11"),
]


def find(stage: str):
    key = stage.strip().upper().replace("S0", "S")
    if key[:1] not in ("S", "X"):
        key = "S" + key
    for s in STAGES:
        if s[0] == key:
            return s
    return None
