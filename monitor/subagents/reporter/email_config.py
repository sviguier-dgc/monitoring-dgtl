from __future__ import annotations

# Reporter-owned outbound communication settings.
EMAIL_LANGUAGE = "fr"
EMAIL_SUBJECT_PREFIX = "[Monitoring]"

REPORTER_LANGUAGE_POLICY = (
    "Default language policy: French only for end-user email content. "
    "Keep error/sentinel markers unchanged when they are technical signals."
)

REPORTER_SUBJECT_POLICY = (
    "Generate the email subject in natural French. "
    f"Start it with exactly '{EMAIL_SUBJECT_PREFIX}'. "
    "Keep it concise, idiomatic, and professional. "
    "Do not mix English and French. "
    "Do not mirror raw ISO timestamps or awkward literal translations."
)

REPORTER_TABLE_HEADERS_FR = ["Projet", "Occurrences", "Type d'erreur", "Cause", "Lien"]
