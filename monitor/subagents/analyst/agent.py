from google.adk.agents import LlmAgent

from .schema import ErrorClusterReport

ANALYST_PROMPT = """You are the analyst stage of a fixed monitoring pipeline.

Context:
- Monitoring context:
{monitoring_context_markdown}
- Raw collector findings:
{collector_findings}

Task:
- Parse collector_findings and cluster similar warnings/errors.
- Prefer JSON parsing first when collector_findings is JSON.
- If collector_findings is not valid JSON, use best-effort extraction from text.

Output requirements:
- Return an object with exactly one top-level field: clusters.
- clusters must be a list of objects following the output schema exactly.
- If collector_findings starts with COLLECTION_FAILED: or equals COLLECTION_NOT_EXECUTED,
  return {"clusters": []}.
- If no issues are present, return {"clusters": []}.

Normalization rules:
- project: use issue project, else use "Unknown Project".
- occurrence_count: integer >= 1, default 1 when missing.
- severity: normalize to WARNING or ERROR when possible; otherwise keep source value. Respect casing.
- cause: use the most specific message/signature text; do not paraphrase.
- link: use console_link/url/link when present, otherwise use "#".

Clustering rules:
- Group items by semantic similarity of cause/signature within the same project and severity.
- Sum occurrence_count for grouped items.
- Keep one representative link per cluster (latest item preferred).
"""

analyst_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="analyst_agent",
    description="Clusters collected GCP warning and error findings into grouped issues.",
    instruction=ANALYST_PROMPT,
    output_schema=ErrorClusterReport,
    output_key="analysis_clusters",
)
