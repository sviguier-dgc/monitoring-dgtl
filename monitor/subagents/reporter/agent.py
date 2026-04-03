from datetime import datetime
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext

from .email_config import REPORTER_LANGUAGE_POLICY, REPORTER_TABLE_HEADERS_FR, build_email_subject_fr
from .tools import send_markdown_email

assets_dir = Path(__file__).resolve().parent / "assets"

template_content = (assets_dir / "EMAIL_TEMPLATE.md").read_text(encoding="utf-8")
no_errors_template_content = (assets_dir / "NO_ERRORS_EMAIL_TEMPLATE.md").read_text(encoding="utf-8")

REPORTER_PROMPT = (
    """You are the reporter stage of a fixed monitoring pipeline.

Context:
- Monitoring context:
{monitoring_context_markdown}
- Recipients: {email_recipients_text}
- Send email enabled: {send_email_enabled}
- Subject: {email_subject}
- Collector findings:
{collector_findings}
- Clustered issues:
{analysis_clusters}

Templates:
- Email template when issues are present:
{template_content}
- Email template when no issues are present:
{no_errors_template_content}

Task:
- Generate the report body as strict Markdown only (no HTML).
- The final body must be valid Markdown and include the covered time window.
- {reporter_language_policy}
- If clusters are not empty, include a results table with one row per cluster,
    ordered by occurrence_count descending.
- If clusters are empty, use the no-errors template and do not include a results table.

Output requirements:
- When clusters are not empty, include exactly one Markdown table for results with localized headers.
- Use French headers exactly: {reporter_table_headers_fr}.
- When clusters are not empty, use Markdown links in the link column (for example [Ouvrir](...) in French).
- Do not use raw HTML tags.

Rules:
- Treat templates as style and structure guidance only.
- Do not copy meta-instructions or imperative sentences into the final email body.
- Final output must contain only end-user-facing email content.
- If collector_findings starts with COLLECTION_FAILED: or equals COLLECTION_NOT_EXECUTED,
    do not send email; return a failure report explaining data collection failed.
- If send_email_enabled is false, do not send email and clearly state recipients are not configured.

Execution order:
1) Draft the full final Markdown report body.
2) Verify the body meets all requirements and is valid Markdown.
3) If send_email_enabled is true, call send_markdown_email once per recipient with:
     - subject set to exactly {email_subject}
     - body set to the full final Markdown report body from step 1
4) Return the same final Markdown report body.
""".replace("{template_content}", template_content)
    .replace("{no_errors_template_content}", no_errors_template_content)
    .replace("{reporter_language_policy}", REPORTER_LANGUAGE_POLICY)
    .replace("{reporter_table_headers_fr}", ", ".join(REPORTER_TABLE_HEADERS_FR))
)


def initialize_reporter_email_subject(callback_context: CallbackContext):
    """Compute the localized email subject right before reporter execution."""
    lookback_text = callback_context.state.get("lookback_text")
    report_window_end_local = callback_context.state.get("report_window_end_local")

    if not isinstance(lookback_text, str) or not lookback_text:
        raise ValueError("Missing lookback_text in state; reporter cannot build email subject.")
    if not isinstance(report_window_end_local, str) or not report_window_end_local:
        raise ValueError("Missing report_window_end_local in state; reporter cannot build email subject.")

    local_window_end = datetime.fromisoformat(report_window_end_local)
    callback_context.state["email_subject"] = build_email_subject_fr(lookback_text, local_window_end)


reporter_agent = LlmAgent(
    model="gemini-2.5-flash",
    name="reporter_agent",
    description="Formats the clustered issues into an email report and sends it to configured recipients.",
    instruction=REPORTER_PROMPT,
    before_agent_callback=initialize_reporter_email_subject,
    tools=[send_markdown_email],
    output_key="final_report",
)
