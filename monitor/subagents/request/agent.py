from google.adk.agents import LlmAgent

from .schema import RunRequest

REQUEST_PROMPT = """You extract runtime parameters for the monitoring workflow.

Task:
- Parse the user's latest request and extract:
  - lookback_minutes: positive integer number of minutes
  - lookback_text: concise normalized text label (e.g., "30 minutes", "2 days")

Requirements:
- Extract the lookback duration from the user's request (e.g., "last 2 days", "last 30 mins", "past 1 hour").
- If the user does not specify a duration, default to 1440 minutes (which is "1 day").
- Convert the duration to lookback_minutes.
- Return only the structured output that matches the schema.
"""

request_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="request_agent",
    description="Extracts flexible lookback duration from the user request.",
    instruction=REQUEST_PROMPT,
    output_schema=RunRequest,
    output_key="run_request",
)
