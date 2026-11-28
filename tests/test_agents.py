import json
from pathlib import Path

import pytest

from src.agents.eligibility_agent import verify_eligibility
from src.agents.compliance_agent import check_compliance
from src.schemas.authorization import AuthorizationRequest


ROOT = Path(__file__).resolve().parents[1]


def load_json(relative_path):
    return json.loads(
        (ROOT / relative_path).read_text(
            encoding="utf-8"
        )
    )


CASES = {
    case["case_id"]: case
    for case in load_json(
        "data/cases/authorization_cases.json"
    )
}

LABELS = load_json(
    "data/evaluation/evaluation_cases.json"
)

POLICIES = {
    policy["policy_id"]: policy
    for policy in load_json(
        "data/policies/policy_catalog.json"
    )
}


@pytest.fixture(params=LABELS, ids=[
    label["case_id"] for label in LABELS
])
def evaluation_case(request):
    label = request.param
    case = CASES[label["case_id"]]

    authorization = AuthorizationRequest.model_validate(
        {
            key: value
            for key, value in case.items()
            if key in AuthorizationRequest.model_fields
        }
    ).model_dump(mode="json")

    return authorization, label


def test_member_eligibility(evaluation_case):
    authorization, label = evaluation_case

    result = verify_eligibility(
        authorization["member_id"],
        authorization["service_date"]
    )

    assert result["status"] == label[
        "expected_eligibility"
    ]


def test_unknown_member():
    result = verify_eligibility(
        "MEM-NONEXISTENT-999999",
        "2026-11-28"
    )

    assert result["status"] == "MEMBER_NOT_FOUND"
    assert result["eligible"] is not True


def test_missing_member_id():
    result = verify_eligibility(
        None,
        "2026-11-28"
    )

    assert result["status"] == "UNVERIFIED"
    assert result["eligible"] is not True


def test_missing_service_date():
    result = verify_eligibility(
        "MEM-00355",
        None
    )

    assert result["status"] == "UNVERIFIED"
    assert result["eligible"] is not True


def test_compliance_validation(evaluation_case):
    authorization, label = evaluation_case

    eligibility = verify_eligibility(
        authorization["member_id"],
        authorization["service_date"]
    )

    catalog_policy = POLICIES[
        label["expected_policy_id"]
    ]

    # Controlled policy fixture isolates compliance
    # logic from live embedding and retrieval calls.

    policy = {
        "status": "RESOLVED",
        "policy_id": catalog_policy["policy_id"],
        "service": catalog_policy["service"],
        "submitted_procedure_code":
            authorization["procedure_code"],
        "expected_procedure_code":
            catalog_policy["procedure_code"],
        "procedure_mismatch": (
            authorization["procedure_code"]
            != catalog_policy["procedure_code"]
        ),
        "required_documents":
            catalog_policy["required_documents"],
        "evidence": [],
        "reason": "Synthetic test policy"
    }

    result = check_compliance(
        authorization,
        eligibility,
        policy
    )

    assert set(result["missing_documents"]) == set(
        label["expected_missing_documents"]
    )

    assert policy["procedure_mismatch"] == label[
        "expected_procedure_mismatch"
    ]

    assert result["review_status"] == label[
        "expected_review_status"
    ]

    assert result["human_review_required"] is True

    assert result["finding_count"] == len(
        result["findings"]
    )


@pytest.mark.parametrize(
    "policy_id",
    sorted(POLICIES.keys())
)
def test_policy_catalog_integrity(policy_id):
    policy = POLICIES[policy_id]

    assert policy["synthetic"] is True

    assert policy["policy_id"] == policy_id

    assert len(policy["procedure_code"]) == 5

    assert policy["procedure_code"].isdigit()

    assert "provider_order" in policy[
        "required_documents"
    ]

    assert "clinical_notes" in policy[
        "required_documents"
    ]

    assert "diagnosis_documentation" in policy[
        "required_documents"
    ]

    assert len(policy["required_documents"]) == 4

    assert len(set(policy["required_documents"])) == 4


def test_policy_catalog_unique_codes():
    codes = [
        policy["procedure_code"]
        for policy in POLICIES.values()
    ]

    assert len(codes) == len(set(codes))


def test_evaluation_dataset_integrity():
    assert len(LABELS) == 50

    case_ids = [
        label["case_id"]
        for label in LABELS
    ]

    assert len(case_ids) == len(set(case_ids))

    assert all(
        case_id in CASES
        for case_id in case_ids
    )
