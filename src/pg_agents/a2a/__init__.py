"""Agent-to-agent collaboration (Day 4 M3): agent cards, a typed message bus, two agents, and the delegation comparison."""
from .agents import InvestigationAgent, KnowledgeAgent, build_collaboration, conflict_rule, deadline_rule, run_two_agent
from .bus import AgentFailure, AgentTimeout, DeliveryContext, MessageBus, SimClock
from .cards import INVESTIGATION_CARD, KNOWLEDGE_CARD, AgentCard, Capability, CardRegistry

__all__ = ["InvestigationAgent", "KnowledgeAgent", "build_collaboration", "conflict_rule", "deadline_rule", "run_two_agent",
           "AgentFailure", "AgentTimeout", "DeliveryContext", "MessageBus", "SimClock", "INVESTIGATION_CARD",
           "KNOWLEDGE_CARD", "AgentCard", "Capability", "CardRegistry"]
