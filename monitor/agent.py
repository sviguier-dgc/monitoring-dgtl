from __future__ import annotations

import os

from dotenv import load_dotenv
from google.adk.agents import SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.apps import App

from .context import build_run_context_from_docs, get_timestamp
from .subagents.analyst.agent import analyst_agent
from .subagents.collector.agent import collector_agent
from .subagents.reporter.agent import reporter_agent
from .subagents.request.agent import request_agent
from .subagents.request.schema import RunRequest

load_dotenv(os.environ.get("DOTENV_PATH"))


def initialize_run_context(callback_context: CallbackContext):
    """Populate per-run monitoring state from the extracted user request."""
    raw_request = callback_context.state.get("run_request")
    if not isinstance(raw_request, dict):
        raise ValueError(
            "Missing run_request in state. Provide a prompt with lookback duration (for example 30 minutes or 2 days)."
        )

    run_request = RunRequest.model_validate(raw_request)
    run_context = build_run_context_from_docs(
        lookback_minutes=run_request.lookback_minutes,
        lookback_text=run_request.lookback_text,
        run_timestamp=get_timestamp(),
    )
    for key, value in run_context.as_state_delta().items():
        callback_context.state[key] = value


root_agent = SequentialAgent(
    name="monitoring_agent",
    description="Runs the monitoring pipeline in order: collect, analyze, report.",
    sub_agents=[
        request_agent,
        collector_agent.clone({"before_agent_callback": initialize_run_context}),
        analyst_agent,
        reporter_agent,
    ],
)

app = App(
    name="monitor",
    root_agent=root_agent,
)

__all__ = ["app"]
