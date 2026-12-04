"""Thin OpenTelemetry wrapper. Offline default: one JSON line per finished span in ./.traces/<service>.jsonl.

    from pg_common.tracing import init_tracing, span
    init_tracing("pg-agents")                      # "jsonl" (default) | "console" | "memory" | "azure"
    with span("tool.get_inspection_history", station="EL-03") as s:
        s.set_attribute("rows", 12)

In Azure the "azure" exporter configures azure-monitor-opentelemetry (Application Insights) when the package is installed and
APPLICATIONINSIGHTS_CONNECTION_STRING is set; otherwise it warns and falls back to JSONL. Works with nested spans and asyncio
(context is carried by contextvars).
"""
from __future__ import annotations

import json
import re
import threading
import warnings
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from opentelemetry import trace as otel_trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor, SpanExporter, SpanExportResult

from .config import get_settings

# ----------------------------------------------------------------------------- redaction
_REDACTIONS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9\-._~+/]+=*"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)\b(AccountKey|SharedAccessKey|InstrumentationKey|ApiKey|Password|Pwd)=([^;\s]+)"), r"\1=[REDACTED]"),
    (re.compile(r"(?i)\b(api[_-]?key|secret|token|password|client[_-]?secret)(\s*[:=]\s*)([\"']?)[^\s\"',;]+\3"),
     r"\1\2\3[REDACTED]\3"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
]


def redact(text: Any) -> str:
    """Mask keys, bearer tokens, JWTs, connection-string secrets and e-mail addresses. Use before logging any free text."""
    s = str(text)
    for pat, repl in _REDACTIONS:
        s = pat.sub(repl, s)
    return s


# ----------------------------------------------------------------------------- exporters
def _safe(v: Any) -> Any:
    """Attribute value as it may be written out: strings (also inside lists) are redacted, numbers and booleans pass."""
    if isinstance(v, str):
        return redact(v)
    if isinstance(v, (bool, int, float)):
        return v
    return [redact(x) if isinstance(x, str) else x for x in v]


def _span_record(sp: ReadableSpan, service: str) -> dict:
    ctx = sp.get_span_context()
    parent = sp.parent
    dur = (sp.end_time - sp.start_time) / 1e6 if sp.end_time and sp.start_time else None
    return {
        "service": service,
        "name": sp.name,
        "trace_id": format(ctx.trace_id, "032x"),
        "span_id": format(ctx.span_id, "016x"),
        "parent_id": format(parent.span_id, "016x") if parent else None,
        "start_ns": sp.start_time,
        "duration_ms": round(dur, 3) if dur is not None else None,
        "status": sp.status.status_code.name,
        # redaction at the sink: whatever a caller put on the span, secrets never reach the trace file
        "attributes": {k: _safe(v) for k, v in (sp.attributes or {}).items()},
        "events": [{"name": e.name, "attributes": {k: _safe(v) for k, v in (e.attributes or {}).items()}} for e in sp.events],
    }


class JsonlSpanExporter(SpanExporter):
    def __init__(self, path: Path, service: str) -> None:
        self.path = Path(path)
        self.service = service
        self._lock = threading.Lock()

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self._lock, self.path.open("a", encoding="utf-8") as fh:
                for sp in spans:
                    fh.write(json.dumps(_span_record(sp, self.service), default=str) + "\n")
            return SpanExportResult.SUCCESS
        except OSError:
            return SpanExportResult.FAILURE

    def shutdown(self) -> None:
        pass


class MemorySpanExporter(SpanExporter):
    def __init__(self, service: str) -> None:
        self.service = service
        self.records: list[dict] = []

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        self.records.extend(_span_record(sp, self.service) for sp in spans)
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        pass


# ----------------------------------------------------------------------------- setup
_state: dict[str, Any] = {"provider": None, "service": None, "exporter": None, "memory": None, "path": None}
_init_lock = threading.Lock()


def init_tracing(service_name: str = "panelguard", exporter: str = "jsonl", trace_dir: str | None = None) -> TracerProvider:
    """(Re)configure tracing for this process. Returns the provider. Safe to call more than once."""
    with _init_lock:
        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        mode = exporter
        if mode == "azure":
            cs = get_settings().applicationinsights_connection_string
            try:
                from azure.monitor.opentelemetry import configure_azure_monitor  # type: ignore
            except ImportError:
                configure_azure_monitor = None
            if configure_azure_monitor and cs:
                configure_azure_monitor(connection_string=cs)
                provider = otel_trace.get_tracer_provider()  # the Azure distro installs its own global provider
                _state.update(provider=provider, service=service_name, exporter="azure", memory=None, path=None)
                return provider  # type: ignore[return-value]
            warnings.warn("azure exporter requested but azure-monitor-opentelemetry or the connection string is missing; "
                          "falling back to JSONL", RuntimeWarning, stacklevel=2)
            mode = "jsonl"
        mem = None
        path = None
        if mode == "console":
            provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        elif mode == "memory":
            mem = MemorySpanExporter(service_name)
            provider.add_span_processor(SimpleSpanProcessor(mem))
        else:
            mode = "jsonl"
            d = Path(trace_dir) if trace_dir else get_settings().trace_dir
            path = d / f"{service_name}.jsonl"
            provider.add_span_processor(SimpleSpanProcessor(JsonlSpanExporter(path, service_name)))
        _state.update(provider=provider, service=service_name, exporter=mode, memory=mem, path=path)
        return provider


def _tracer():
    if _state["provider"] is None:
        init_tracing()
    return _state["provider"].get_tracer("panelguard")


def _clean(v: Any) -> Any:
    if isinstance(v, str):
        return redact(v)
    if isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, (list, tuple)) and all(isinstance(x, (str, bool, int, float)) for x in v):
        return [redact(x) if isinstance(x, str) else x for x in v]
    return redact(json.dumps(v, default=str) if not isinstance(v, str) else v)


@contextmanager
def span(name: str, **attrs: Any) -> Iterator[Any]:
    """Start a span (child of the current one, if any). Exceptions are recorded and re-raised."""
    tracer = _tracer()
    with tracer.start_as_current_span(name, record_exception=True, set_status_on_exception=True) as sp:
        for k, v in attrs.items():
            if v is not None:
                sp.set_attribute(k, _clean(v))
        yield sp


def current_trace_id() -> str | None:
    ctx = otel_trace.get_current_span().get_span_context()
    return format(ctx.trace_id, "032x") if ctx and ctx.is_valid else None


def current_span_id() -> str | None:
    ctx = otel_trace.get_current_span().get_span_context()
    return format(ctx.span_id, "016x") if ctx and ctx.is_valid else None


def memory_spans() -> list[dict]:
    """Finished spans when init_tracing(..., exporter="memory") is active (tests)."""
    return list(_state["memory"].records) if _state["memory"] is not None else []


def trace_file() -> Path | None:
    return _state["path"]
