"""S4 Grounded answer: an evidence packet within a token budget, an answer with a citation per claim, abstention."""
# YOUR FILE. Contract and spec: capstone_service/build/stages/04_answer/README.md and the roadmap, section 6.4.
# Check it: python -m capstone_service.build.checks.check_s04
from capstone_service.given import claim_supported, count_tokens, mark_untrusted

UNTRUSTED_TYPES = ("service_report",)


def build_packet(hits, budget=5000, prefer_current=False, guard=False) -> dict:
    """{"chunks": [...], "tokens": n, "dropped": [chunk ids]} from the hits, in order, within the budget."""
    raise NotImplementedError("S4 build_packet")


def make_case(ticket, machine, telemetry, history, packet, guard=False) -> dict:
    """The case file the reader gets: ticket, machine, telemetry, history, packet (outside text marked)."""
    raise NotImplementedError("S4 make_case")


def check_citations(answer, packet) -> list[str]:
    """One problem text per claim that cites a chunk outside the packet or a chunk that does not state it."""
    raise NotImplementedError("S4 check_citations")


def answer(case, reader) -> dict:
    """The reader's answer, keeping only the claims the packet supports."""
    raise NotImplementedError("S4 answer")


def should_abstain(a) -> bool:
    """True when the answer has no supported cause, or proposes a dispatch without a supported part."""
    raise NotImplementedError("S4 should_abstain")


def abstain(a) -> dict:
    """The answer turned into an abstention: not enough evidence."""
    raise NotImplementedError("S4 abstain")


def check_output(answer, max_quantity=2) -> tuple[dict, list[str]]:
    """The output guard: quantity above the limit set to 1; flag an answer that followed an instruction."""
    raise NotImplementedError("S4 check_output")
