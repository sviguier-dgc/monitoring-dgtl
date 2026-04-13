from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel, EmailStr, Field, computed_field


class MonitoringProjectConfig(BaseModel):
    name: str
    summary: str = ""
    gcp_projects: list[str] = Field(default_factory=list)
    repositories: list[str] = Field(default_factory=list)
    report_recipients: list[EmailStr] = Field(default_factory=list)


class MonitoringSettings(BaseModel):
    timezone: str = "Europe/Paris"
    report_recipients: list[EmailStr] = Field(default_factory=list)


class TMAProjectsConfig(BaseModel):
    """Container for all TMA projects from tma_projects.yaml."""

    projects: list[MonitoringProjectConfig] = Field(default_factory=list)


class RunContext(BaseModel):
    gcp_projects: list[str] = Field(default_factory=list)
    repositories: list[str] = Field(default_factory=list)
    timezone: str = "Europe/Paris"
    run_timestamp_iso: str
    report_window_start_iso: str
    report_window_end_iso: str
    lookback_minutes: int = 24 * 60
    monitoring_context_markdown: str = ""
    email_recipients: list[EmailStr] = Field(default_factory=list)
    email_subject: str = ""
    send_email_enabled: bool = False

    @staticmethod
    def _to_local_iso(timestamp_iso: str, timezone_name: str) -> str:
        normalized = timestamp_iso.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        return parsed.astimezone(ZoneInfo(timezone_name)).isoformat()

    @computed_field(return_type=str)
    @property
    def gcp_projects_text(self) -> str:
        return ", ".join(self.gcp_projects)

    @computed_field(return_type=str)
    @property
    def repositories_text(self) -> str:
        return ", ".join(self.repositories)

    @computed_field(return_type=str)
    @property
    def report_window_start_local(self) -> str:
        return self._to_local_iso(self.report_window_start_iso, self.timezone)

    @computed_field(return_type=str)
    @property
    def report_window_end_local(self) -> str:
        return self._to_local_iso(self.report_window_end_iso, self.timezone)

    @computed_field(return_type=str)
    @property
    def email_recipients_text(self) -> str:
        return ", ".join(self.email_recipients) if self.email_recipients else "not configured"

    @computed_field(return_type=str)
    @property
    def lookback_text(self) -> str:
        minutes = self.lookback_minutes
        if minutes % (24 * 60) == 0:
            days = minutes // (24 * 60)
            unit = "day" if days == 1 else "days"
            return f"{days} {unit}"
        if minutes % 60 == 0:
            hours = minutes // 60
            unit = "hour" if hours == 1 else "hours"
            return f"{hours} {unit}"
        unit = "minute" if minutes == 1 else "minutes"
        return f"{minutes} {unit}"

    def as_state_delta(self) -> dict[str, Any]:
        state = self.model_dump(mode="json")
        state["run_context"] = self.model_dump_json(indent=2)
        # Pre-seed pipeline handoff keys so prompt templating never fails on first run.
        state["collector_findings"] = "COLLECTION_NOT_EXECUTED"
        state["analysis_clusters"] = {"clusters": []}
        state["final_report"] = ""
        return state
