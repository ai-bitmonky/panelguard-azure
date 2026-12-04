"""Bounded investigation workflow (use case 4).

Engines (same steps, same budget, same approval gate):
    plain  - run_deterministic(case): the framework-free sequence           (pg_agents.workflow.runner)
    maf    - run_graph(case): Microsoft Agent Framework graph workflow      (pg_agents.workflow.maf_graph)
    agent  - run_agent(case): tool-calling agent bounded by the runner      (pg_agents.workflow.agent_variant)

    python -m pg_agents.workflow run el03_false_rejects [--engine plain|maf|agent] [--agent] [--approve-as mp.vikram]
"""
from .api import (
                  ENGINES,
                  approve_case,
                  compare_engines,
                  format_table,
                  resume_case,
                  run_crash_and_resume,
                  run_scenario,
                  work_order_lines,
)
from .runner import apply_approval, execute_step, load_state, resume, run_deterministic
from .scenarios import SCENARIOS, get_scenario
from .state import WorkflowState
from .steps import STEP_ORDER, Deps, SimulatedCrash

__all__ = ["ENGINES", "SCENARIOS", "STEP_ORDER", "Deps", "SimulatedCrash", "WorkflowState", "apply_approval",
           "approve_case", "compare_engines", "execute_step", "format_table", "get_scenario", "load_state", "resume",
           "resume_case", "run_crash_and_resume", "run_deterministic", "run_scenario", "work_order_lines"]
