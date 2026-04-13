import os

from dotenv import load_dotenv
from pydantic import EmailStr, Field, TypeAdapter, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env into os.environ for dependencies that rely on os.getenv (like google-adk)
load_dotenv(os.environ.get("DOTENV_PATH"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.getenv("DOTENV_PATH", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = Field(default="dev")
    port: int = Field(default=8080)

    gmail_user: EmailStr
    gmail_password: str

    override_timestamp: str = Field(default="")
    monitoring_timezone: str = Field(default="Europe/Paris")
    monitoring_report_recipients_raw: str = Field(default="", alias="MONITORING_REPORT_RECIPIENTS")

    @property
    def monitoring_report_recipients(self) -> list[EmailStr]:
        v = self.monitoring_report_recipients_raw
        if not v.strip():
            return []
        raw_list = list(dict.fromkeys(email.strip() for email in v.split(",") if email.strip()))
        return TypeAdapter(list[EmailStr]).validate_python(raw_list)

    @model_validator(mode="after")
    def _validate_emails_on_startup(self):
        # Access the property to trigger validation during startup
        _ = self.monitoring_report_recipients
        return self


settings = Settings()
