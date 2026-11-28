import pytest

from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"

    assert data["service"] == "claimguard-api"


def test_dashboard_endpoint():

    response = client.get(
        "/api/v1/dashboard"
    )

    assert response.status_code == 200

    data = response.json()

    required_fields = [
        "total_reviews",
        "requires_attention",
        "ready_for_review",
        "inactive_coverage",
        "awaiting_human_review",
        "llm_reviews",
        "fallback_reviews",
        "completed_reviews",
        "average_completeness",
        "average_processing_time"
    ]

    for field in required_fields:
        assert field in data

        assert data[field] >= 0

    assert 0 <= data["average_completeness"] <= 100


def test_policy_catalog_endpoint():

    response = client.get(
        "/api/v1/policies"
    )

    assert response.status_code == 200

    assert response.json()


@pytest.mark.parametrize(
    "policy_id",
    [
        "MRI-001",
        "MRI-002",
        "MRI-003",
        "MRI-004",
        "MRI-005",
        "CT-001",
        "CT-002",
        "CT-003",
        "CT-004",
        "CT-005"
    ]
)
def test_policy_details_endpoint(policy_id):

    response = client.get(
        f"/api/v1/policies/{policy_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["policy_id"] == policy_id

    assert data["synthetic"] is True

    assert len(data["required_documents"]) == 4

    assert len(data["procedure_code"]) == 5


def test_unknown_policy():

    response = client.get(
        "/api/v1/policies/INVALID-999"
    )

    assert response.status_code == 404


def test_review_list_endpoint():

    response = client.get(
        "/api/v1/reviews"
    )

    assert response.status_code == 200


def test_unknown_review():

    response = client.get(
        "/api/v1/reviews/nonexistent-run"
    )

    assert response.status_code == 404


def test_demo_cases_endpoint():

    response = client.get(
        "/api/v1/demo/cases"
    )

    assert response.status_code == 200

    assert response.json()


def test_unknown_demo_case():

    response = client.post(
        "/api/v1/demo/cases/INVALID-999/review"
    )

    assert response.status_code == 404


def test_invalid_json_authorization():

    response = client.post(
        "/api/v1/reviews/json",
        json={}
    )

    assert response.status_code == 422


def test_missing_pdf_upload():

    response = client.post(
        "/api/v1/reviews/pdf"
    )

    assert response.status_code == 422


def test_unknown_endpoint():

    response = client.get(
        "/api/v1/nonexistent"
    )

    assert response.status_code == 404
