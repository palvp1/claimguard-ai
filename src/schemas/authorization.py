from datetime import date

from pydantic import BaseModel, Field, ConfigDict


class AuthorizationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    case_id: str | None = Field(
        description="Prior authorization identifier"
    )

    member_id: str | None = Field(
        description="Insurance member identifier"
    )

    provider_id: str | None = Field(
        description="Healthcare provider identifier"
    )

    service: str | None = Field(
        description="Requested diagnostic imaging service"
    )

    procedure_code: str | None = Field(
        description="Requested procedure code"
    )

    service_date: date | None = Field(
        description="Requested service date"
    )

    submitted_documents: list[str] = Field(
        description=(
            "Supporting document names in snake_case"
        )
    )


class ExtractionResult(BaseModel):

    authorization: AuthorizationRequest

    source_file: str

    page_count: int

    extraction_method: str

    model_used: str

    processing_time_seconds: float

    missing_fields: list[str]

    input_tokens: int = 0

    output_tokens: int = 0

    warnings: list[str] = Field(
        default_factory=list
    )
