from datetime import date

import pytest
from pydantic import ValidationError

from src.schemas.authorization import AuthorizationRequest


@pytest.fixture
def valid_authorization():
    return {
        "case_id": "AUTH-TEST-001",
        "member_id": "MEM-TEST-001",
        "provider_id": "PROV-001",
        "service": "Lumbar Spine MRI",
        "procedure_code": "72148",
        "service_date": "2026-11-28",
        "submitted_documents": [
            "provider_order",
            "clinical_notes",
            "diagnosis_documentation",
            "prior_treatment_summary"
        ]
    }


def test_valid_authorization(valid_authorization):
    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert result.case_id == "AUTH-TEST-001"
    assert result.service == "Lumbar Spine MRI"


def test_service_date_parsing(valid_authorization):
    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert result.service_date == date(2026, 11, 28)


def test_procedure_code_preserved(valid_authorization):
    valid_authorization["procedure_code"] = "00123"

    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert result.procedure_code == "00123"


def test_empty_document_list(valid_authorization):
    valid_authorization["submitted_documents"] = []

    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert result.submitted_documents == []


def test_complete_document_list(valid_authorization):
    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert len(result.submitted_documents) == 4


@pytest.mark.parametrize(
    "field",
    [
        "case_id",
        "member_id",
        "provider_id",
        "service",
        "procedure_code",
        "service_date",
        "submitted_documents"
    ]
)
def test_required_fields(valid_authorization, field):
    valid_authorization.pop(field)

    with pytest.raises(ValidationError):
        AuthorizationRequest.model_validate(
            valid_authorization
        )


@pytest.mark.parametrize(
    "field",
    [
        "case_id",
        "member_id",
        "provider_id",
        "service",
        "procedure_code",
        "service_date"
    ]
)
def test_nullable_extraction_fields(
    valid_authorization,
    field
):
    valid_authorization[field] = None

    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    assert getattr(result, field) is None


@pytest.mark.parametrize(
    "invalid_date",
    [
        "not-a-date",
        "2026-13-01",
        "2026-02-30"
    ]
)
def test_invalid_service_date(
    valid_authorization,
    invalid_date
):
    valid_authorization["service_date"] = invalid_date

    with pytest.raises(ValidationError):
        AuthorizationRequest.model_validate(
            valid_authorization
        )


@pytest.mark.parametrize(
    "invalid_documents",
    [
        "clinical_notes",
        123,
        None,
        {"document": "clinical_notes"}
    ]
)
def test_invalid_document_list(
    valid_authorization,
    invalid_documents
):
    valid_authorization[
        "submitted_documents"
    ] = invalid_documents

    with pytest.raises(ValidationError):
        AuthorizationRequest.model_validate(
            valid_authorization
        )


def test_invalid_document_item(valid_authorization):
    valid_authorization["submitted_documents"] = [
        "provider_order",
        {"invalid": True}
    ]

    with pytest.raises(ValidationError):
        AuthorizationRequest.model_validate(
            valid_authorization
        )


def test_unexpected_field_rejected(valid_authorization):
    valid_authorization["unexpected_field"] = "invalid"

    with pytest.raises(ValidationError):
        AuthorizationRequest.model_validate(
            valid_authorization
        )


def test_json_serialization(valid_authorization):
    result = AuthorizationRequest.model_validate(
        valid_authorization
    )

    serialized = result.model_dump(mode="json")

    assert serialized["service_date"] == "2026-11-28"
    assert serialized == valid_authorization


def test_json_roundtrip(valid_authorization):
    original = AuthorizationRequest.model_validate(
        valid_authorization
    )

    restored = AuthorizationRequest.model_validate_json(
        original.model_dump_json()
    )

    assert original == restored
