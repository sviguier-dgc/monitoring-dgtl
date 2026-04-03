from typing import Annotated

from pydantic import BaseModel


class ErrorOutputSchema(BaseModel):
    """Normalized cluster entry used by reporter output."""

    project: Annotated[str, "The project where the error occurred"]
    occurrence_count: Annotated[int, "The number of times this error occurred"]
    severity: Annotated[str, "The severity of the error (e.g., WARNING, ERROR)"]
    cause: Annotated[str, "The precise message of the error from the logs"]
    # interpretation: Annotated[
    #     str, "A concise interpretation of the error, ideally one line, that can be easily read in a report table"
    # ]
    link: Annotated[str, "A link to the last occurrence of this error in the GCP console"]


class ErrorClusterReport(BaseModel):
    """Container schema required by analyst output_schema."""

    clusters: list[ErrorOutputSchema]
