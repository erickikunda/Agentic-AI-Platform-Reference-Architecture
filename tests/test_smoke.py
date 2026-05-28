"""Smoke tests: config loads, schemas validate, routing logic is sane."""
from app.core.config import get_settings
from app.schemas.models import AgentState, RunRequest


def test_settings_load():
    s = get_settings()
    assert s.graph_recursion_limit > 0
    assert s.llm_max_concurrency > 0


def test_run_request_validation():
    req = RunRequest(thread_id="t1", message="hello")
    assert req.stream is True


def test_state_reducers_default():
    st = AgentState()
    assert st.messages == [] and st.step_count == 0


def test_routing_step_cap():
    from app.graph.builder import _should_continue
    from langgraph.graph import END
    st = AgentState(step_count=999)
    st.messages = [type("M", (), {"tool_calls": [{"x": 1}]})()]
    assert _should_continue(st) == END   # cap overrides pending tool calls
