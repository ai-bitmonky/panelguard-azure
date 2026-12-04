"""PanelGuard agents (Days 3-4).

    pg_agents.workflow       bounded investigation workflow (Microsoft Agent Framework graph + plain deterministic runner,
                             tool-calling agent variant, scenarios)  (Day 3 M3-M4, Day 4 M1)
    pg_agents.approval       approval requests bound to the proposal hash
    pg_agents.checkpoints    checkpoint store; resume lives in pg_agents.workflow.runner
    pg_agents.observability  trace report, failure dashboard, regression
    pg_agents.skills / a2a / guardrails   Skills, agent-to-agent collaboration, guardrails (Day 4 M2-M4)
Nothing is imported here on purpose: importing pg_agents stays cheap.
"""
