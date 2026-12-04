"""Agent cards: the discovery document of each agent (name, capabilities with input/output schemas, tools, permissions,
limits, responsibilities). Our card is a superset of what we need for the lab; `to_a2a_card()` shows how it maps to an
Agent2Agent (A2A) protocol v1.0 AgentCard (fields checked against a2a-protocol.org/latest/specification on 2026-12-02:
required name, description, supportedInterfaces, version, capabilities, defaultInputModes, defaultOutputModes, skills).

Cards are DATA about another agent. A card never grants permission: the bus and the policy engine check permissions in code.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

CRITERIA_IN = {
    "type": "object", "additionalProperties": False, "required": ["question"],
    "properties": {"question": {"type": "string", "minLength": 5, "maxLength": 500},
                   "product_family": {"enum": ["mono", "poly", None]},
                   "revision_in_use": {"type": ["string", "null"], "pattern": "^[A-Z]$"}},
}
CRITERIA_OUT = {
    "type": "object", "additionalProperties": False,
    "required": ["answer", "citations", "abstained", "conflicts", "superseded_ignored"],
    "properties": {
        "answer": {"type": "string", "maxLength": 2000},
        "citations": {"type": "array", "maxItems": 8, "items": {
            "type": "object", "required": ["doc_id", "revision", "chunk_id", "quote"],
            "properties": {"doc_id": {"type": "string"}, "revision": {"type": "string"}, "section": {"type": "string"},
                           "chunk_id": {"type": "string"}, "quote": {"type": "string", "maxLength": 600}}}},
        "abstained": {"type": "boolean"},
        "abstain_reason": {"type": ["string", "null"]},
        "conflicts": {"type": "array", "items": {"type": "string"}},
        "superseded_ignored": {"type": "array", "items": {"type": "string"}},
        "usage": {"type": "object"},
    },
}
CASE_IN = {
    "type": "object", "additionalProperties": False, "required": ["case_id", "station_id", "product_variant"],
    "properties": {"case_id": {"type": "string"}, "station_id": {"type": "string", "pattern": "^EL-\\d{2}$"},
                   "product_variant": {"enum": ["mono", "poly"]}, "batch_id": {"type": ["string", "null"]},
                   "part_id": {"type": "string"}},
}


class Capability(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str
    input_schema: dict = Field(default_factory=dict)
    output_schema: dict = Field(default_factory=dict)


class AgentCard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    description: str
    version: str = "1.0.0"
    identity: str                                   # the agent's own (Entra-style) identity, e.g. agent.investigator
    capabilities: list[Capability] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)  # the ONLY tools this agent may call (enforced by its PolicyEngine)
    permissions: list[str] = Field(default_factory=list)   # authz actions it needs (documentation; authz decides)
    may_delegate_to: list[str] = Field(default_factory=list)
    owns: list[str] = Field(default_factory=list)   # responsibility: what this agent is accountable for
    does_not_own: list[str] = Field(default_factory=list)
    limits: dict[str, Any] = Field(default_factory=lambda: {"max_deadline_s": 10.0, "max_context_refs": 5,
                                                            "max_payload_chars": 4000})
    failure_conditions: list[str] = Field(default_factory=list)
    endpoint: str = "inproc://"                     # in-process here; an HTTPS JSON-RPC URL in production

    def capability(self, name: str) -> Optional[Capability]:
        return next((c for c in self.capabilities if c.name == name), None)

    def to_a2a_card(self) -> dict:
        """Shape of an A2A v1.0 AgentCard (illustrative mapping; validate against the a2a-sdk you deploy with)."""
        return {
            "name": self.name, "description": self.description, "version": self.version,
            "supportedInterfaces": [{"url": self.endpoint if self.endpoint != "inproc://" else
                                     f"https://<your-host>/a2a/{self.name}", "protocolBinding": "JSONRPC"}],
            "capabilities": {"streaming": False, "pushNotifications": False},
            "defaultInputModes": ["application/json", "text/plain"],
            "defaultOutputModes": ["application/json"],
            "skills": [{"id": c.name, "name": c.name, "description": c.description, "tags": ["panelguard"]}
                       for c in self.capabilities],
            "securitySchemes": {"entra": {"description": "Microsoft Entra ID bearer token (OAuth 2.0) - in the HTTP layer, "
                                                         "never inside a message"}},
        }


class CardRegistry:
    """Discovery: who can do what. In production: each agent serves its card (A2A well-known URI or a Foundry agent card
    path) and a catalogue such as Azure API Center lists the approved ones."""

    def __init__(self) -> None:
        self._cards: dict[str, AgentCard] = {}

    def add(self, card: AgentCard) -> None:
        self._cards[card.name] = card

    def get(self, name: str) -> Optional[AgentCard]:
        return self._cards.get(name)

    def find(self, capability: str) -> list[AgentCard]:
        return [c for c in self._cards.values() if c.capability(capability)]

    def all(self) -> list[AgentCard]:
        return list(self._cards.values())


INVESTIGATION_CARD = AgentCard(
    name="investigation-agent",
    description="Owns an inspection investigation case: collects operational evidence, delegates criteria questions, "
                "writes the conclusion and, when the evidence supports it, a work-order PROPOSAL for human approval.",
    identity="agent.investigator",
    capabilities=[Capability(name="investigate_case", description="Investigate why parts on a station/batch were rejected.",
                             input_schema=CASE_IN)],
    tools=["get_inspection_history", "get_maintenance_log", "get_station_telemetry", "false_reject_summary",
           "propose_work_order"],
    permissions=["history.read", "maintenance.read", "telemetry.read", "workorder.propose"],
    may_delegate_to=["knowledge-agent"],
    owns=["the case", "operational evidence (history, maintenance, telemetry)", "the final conclusion", "escalation"],
    does_not_own=["criteria interpretation (asks the knowledge agent)", "approval or execution of work orders (people)"],
    failure_conditions=["a tool fails after bounded retries", "the knowledge agent times out twice",
                        "the knowledge agent reports a conflict", "budget exhausted"],
)

KNOWLEDGE_CARD = AgentCard(
    name="knowledge-agent",
    description="Answers acceptance-criteria questions from the approved documents with citations, using the REQUESTING "
                "person's document rights. Reports revision conflicts instead of choosing. Cannot read operational data.",
    identity="agent.knowledge",
    capabilities=[Capability(name="answer_criteria_question", description="Answer a criteria question with citations.",
                             input_schema=CRITERIA_IN, output_schema=CRITERIA_OUT)],
    tools=["ask_knowledge"],
    permissions=["criteria.read"],
    owns=["criteria evidence: citations, revision status"],
    does_not_own=["the case", "the conclusion", "operational data", "any action"],
    limits={"max_deadline_s": 5.0, "max_context_refs": 5, "max_payload_chars": 4000},
    failure_conditions=["deadline passed", "no approved document answers", "requester not allowed to read the source"],
)
