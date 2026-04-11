from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import ValidationError

import monitor
from monitor.schema import MonitoringProjectConfig, MonitoringSettings, RunContext, TMAProjectsConfig


def _parse_iso_timestamp(timestamp: str) -> datetime:
    """Parse ISO 8601 timestamp string and ensure UTC timezone."""
    normalized = timestamp.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as e:
        raise ValueError(f"Invalid ISO 8601 timestamp: {timestamp}") from e

    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def get_timestamp() -> datetime:
    """Get the current timestamp in ISO format."""
    override = os.environ.get("OVERRIDE_TIMESTAMP", "")
    if override != "":
        return _parse_iso_timestamp(override)
    return datetime.now(timezone.utc)


def _get_project_root() -> Path:
    """Find the project root by locating the top-level 'monitor' package."""
    monitor_init_path = Path(monitor.__file__).resolve()
    return monitor_init_path.parent.parent


def _get_docs_path() -> Path:
    """Find the docs directory dynamically based on the project root."""
    return _get_project_root() / "docs"


def _load_yaml_file(file_path: Path) -> dict:
    """Load and validate YAML file exists and is valid."""
    if not file_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")

    try:
        with open(file_path) as f:
            data = yaml.safe_load(f)
            if data is None:
                raise ValueError(f"Empty YAML file: {file_path}")
            return data
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in {file_path}: {e}") from e


@lru_cache(maxsize=1)
def load_monitoring_project_configs() -> list[MonitoringProjectConfig]:
    """Load and validate TMA projects from docs/tma_projects.yaml using Pydantic."""
    docs_path = _get_docs_path()
    file_path = docs_path / "tma_projects.yaml"

    data = _load_yaml_file(file_path)

    try:
        config = TMAProjectsConfig.model_validate(data)
        return config.projects
    except ValidationError as e:
        raise ValueError(f"Invalid project configuration in {file_path}:\n{e}") from e


@lru_cache(maxsize=1)
def load_monitoring_settings() -> MonitoringSettings:
    """Load and validate monitoring settings from environment variables."""
    timezone = os.environ.get("MONITORING_TIMEZONE", "Europe/Paris")
    recipients_str = os.environ.get("MONITORING_REPORT_RECIPIENTS", "")

    report_recipients = []
    if recipients_str:
        report_recipients = [email.strip() for email in recipients_str.split(",") if email.strip()]

    try:
        return MonitoringSettings(timezone=timezone, report_recipients=report_recipients)
    except ValidationError as e:
        raise ValueError(f"Invalid monitoring configuration from environment variables:\n{e}") from e


def _build_monitoring_context_markdown(
    project_configs: list[MonitoringProjectConfig],
    settings: MonitoringSettings,
    lookback_text: str,
) -> str:
    """Build markdown context from project configurations and monitoring settings."""
    lines = [
        "# Monitoring Configuration",
        f'- Timezone: "{settings.timezone}"',
        f"- Report recipients: {settings.report_recipients}",
        "",
        "# Runtime Parameters",
        f"- Selected projects source: docs/tma_projects.yaml ({len(project_configs)} project(s))",
        f"- Lookback duration: {lookback_text}",
        "",
    ]

    for project_config in project_configs:
        lines.extend([f"# {project_config.name}"])
        lines.append("")
        if project_config.summary:
            lines.append(project_config.summary)
            lines.append("")

        if project_config.gcp_projects:
            lines.extend(["## GCP Projects"])
            for gcp_project in project_config.gcp_projects:
                lines.append(f"- {gcp_project}")
            lines.append("")

        if project_config.repositories:
            lines.extend(["## Repositories"])
            for repo in project_config.repositories:
                lines.append(f"- {repo}")
            lines.append("")

        if project_config.report_recipients:
            lines.extend(["## Report Recipients"])
            for recipient in project_config.report_recipients:
                lines.append(f"- {recipient}")
        lines.append("")

    return "\n".join(lines)


def build_run_context_from_docs(
    lookback_minutes: int,
    lookback_text: str,
    run_timestamp: datetime | None = None,
) -> RunContext:
    """Build the monitoring runtime context from YAML configs and a resolved timestamp."""
    if lookback_minutes <= 0:
        raise ValueError(f"lookback_minutes must be a positive integer, got: {lookback_minutes}")

    if run_timestamp is None:
        run_timestamp = get_timestamp()

    settings = load_monitoring_settings()
    project_configs = load_monitoring_project_configs()
    if not project_configs:
        raise ValueError("No projects found in docs/tma_projects.yaml.")

    all_gcp_projects = sorted({project for cfg in project_configs for project in cfg.gcp_projects})
    all_repositories = sorted({repo for cfg in project_configs for repo in cfg.repositories})
    project_recipients = [recipient for cfg in project_configs for recipient in cfg.report_recipients]
    recipients = settings.report_recipients or sorted(set(project_recipients))

    window_start = run_timestamp - timedelta(minutes=lookback_minutes)

    monitoring_context_markdown = _build_monitoring_context_markdown(project_configs, settings, lookback_text)

    return RunContext(
        gcp_projects=all_gcp_projects,
        repositories=all_repositories,
        timezone=settings.timezone,
        run_timestamp_iso=run_timestamp.isoformat(),
        report_window_start_iso=window_start.isoformat(),
        report_window_end_iso=run_timestamp.isoformat(),
        lookback_minutes=lookback_minutes,
        monitoring_context_markdown=monitoring_context_markdown,
        email_recipients=recipients,
        send_email_enabled=bool(recipients),
    )
