"""Redaction happens at the source (span()) and again at the sink (the exporter), so a secret never reaches a trace file."""
from pg_common import tracing


def test_span_attributes_are_redacted_at_source_and_sink():
    tracing.init_tracing("redaction-test", exporter="memory")
    secret = "sk-" + "A1b2C3d4E5f6G7h8I9j0"
    with tracing.span("tool.call", arg=f"key={secret}", tags=["ok", f"mail someone@example.com {secret}"]) as sp:
        sp.set_attribute("late", f"Bearer {secret}")          # set directly on the span, bypassing span()'s cleaning
        sp.add_event("note", {"text": f"token {secret}"})
    dump = str(tracing.memory_spans())
    assert secret not in dump
    assert "someone@example.com" not in dump
    assert "[REDACTED" in dump
