"""Observability bootstrap.

Trace every node, tool call, and token; track per-run cost and latency. Wire this in
at process start (API and worker). Two common options shown — enable what you use.
"""
from app.core.config import get_settings


def init_tracing(service_name: str) -> None:
    s = get_settings()

    # --- OpenTelemetry (vendor-neutral, exports to any OTLP collector) ---
    if s.otel_endpoint:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=s.otel_endpoint)))
        trace.set_tracer_provider(provider)

    # --- LangFuse (LLM-native traces, cost + token accounting) ---
    # Pass the returned handler into graph config callbacks:
    #   cfg = {"callbacks": [langfuse_handler], "configurable": {...}}


def langfuse_handler():
    s = get_settings()
    if not s.langfuse_secret_key:
        return None
    from langfuse.callback import CallbackHandler
    return CallbackHandler(public_key=s.langfuse_public_key,
                           secret_key=s.langfuse_secret_key)
