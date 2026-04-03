from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    """Runtime inputs extracted from the user request."""

    lookback_minutes: int = Field(description="Monitoring lookback window in minutes (must be > 0)")
    lookback_text: str = Field(description="Human-readable lookback label such as '2 days' or '30 minutes'")
