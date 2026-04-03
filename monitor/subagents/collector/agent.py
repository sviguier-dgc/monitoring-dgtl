from google.adk.agents import LlmAgent

from .tools import gcp_observability_toolset

COLLECTOR_PROMPT = """You are the collector stage of a fixed monitoring pipeline.

Context:
- Monitoring context:
{monitoring_context_markdown}
- Resolved runtime values:
    - GCP projects: {gcp_projects_text}
    - Window start (ISO): {report_window_start_iso}
    - Window end (ISO): {report_window_end_iso}

Task:
- Collect only WARNING and ERROR observations for the configured project and time window.
- Use observability MCP tools to gather relevant findings.
- You MUST call at least one gcp_* tool before producing the final answer.
- Do not infer "no issues" without at least one successful tool call.

Output requirements:
- Return JSON only (no Markdown, no prose) when collection can proceed.
- The JSON object must include:
    - collection_status: "success"
    - tool_calls_made: array of gcp_* tool names called
    - issues: array of issue objects
- If all tool calls fail or no tool can be called, return exactly:
    COLLECTION_FAILED: <short reason>

Issue object fields (when available):
- project
- service_or_component
- severity
- message
- signature
- first_seen
- last_seen
- occurrence_count
- console_link

Rules:
- If no issues are found, return a success JSON object with issues: [].
- Do not invent incidents.
"""

collector_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="collector_agent",
    description="Collects warning and error observations from GCP observability for a resolved time window.",
    instruction=COLLECTOR_PROMPT,
    tools=[gcp_observability_toolset],
    output_key="collector_findings",
)
