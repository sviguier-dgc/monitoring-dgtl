from __future__ import annotations

from datetime import datetime

# Reporter-owned outbound communication settings.
EMAIL_LANGUAGE = "fr"
EMAIL_SUBJECT_PREFIX = "[Monitoring]"

REPORTER_LANGUAGE_POLICY = (
    "Default language policy: French only for end-user email content. "
    "Keep error/sentinel markers unchanged when they are technical signals."
)

REPORTER_TABLE_HEADERS_FR = ["Projet", "Occurrences", "Type d'erreur", "Cause", "Lien"]


def build_email_subject_fr(lookback_text: str, local_window_end: datetime) -> str:
    """Build the French monitoring email subject line."""
    return (
        f"{EMAIL_SUBJECT_PREFIX} Surveillance multi-projets - alertes/erreurs "
        f"sur les {lookback_text} dernieres "
        f"jusqu'au {local_window_end.strftime('%Y-%m-%d %H:%M %Z')}"
    )
