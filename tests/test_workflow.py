import json
from pathlib import Path
from unittest.mock import patch

import pytest

from src.workflow import run_review
from src.agents.review_agent import generate_review


ROOT = Path(__file__).resolve().parents[1]

REPORT = ROOT / "reports" / "workflow_demo.json"

CASES = json.loads(
    REPORT.read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "record",
    CASES,
    ids=[
        record["authorization"]["case_id"]
        for record in CASES
    ]
)
def test_deterministic_fallback(record):

    # Simulate an unavailable OpenAI service.

    with patch(
        "src.agents.review_agent.OpenAI",
        side_effect=RuntimeError(
            "Simulated API outage"
        )
    ):

        result = generate_review(
            record["authorization"],
            record["eligibility"],
            record["policy"],
            record["compliance"]
        )

    assert result["generation_method"] == (
        "DETERMINISTIC_FALLBACK"
    )

    assert result["human_review_required"] is True

    assert result["review_status"] == (
        record["compliance"]["review_status"]
    )

    assert result["executive_summary"]

    assert result["recommended_next_steps"]

    assert result["evidence_references"]

    assert all(
        reference in result["evidence"]
        for reference in result["evidence_references"]
    )


def test_workflow_requires_input():

    with pytest.raises(ValueError):
        run_review()


def test_workflow_rejects_multiple_inputs():

    with pytest.raises(ValueError):
        run_review(
            file_path="example.pdf",
            authorization=CASES[0]["authorization"]
        )


def test_missing_pdf_workflow():

    result = run_review(
        file_path=str(
            ROOT / "nonexistent_document.pdf"
        )
    )

    assert result["workflow_status"] == (
        "PROCESSING_ERROR"
    )

    assert result.get("error")


@pytest.mark.parametrize(
    "record",
    CASES,
    ids=[
        record["authorization"]["case_id"]
        for record in CASES
    ]
)
def test_saved_workflow_audit(record):

    assert record["workflow_status"] == (
        "AWAITING_HUMAN_REVIEW"
    )

    assert record["compliance"][
        "human_review_required"
    ] is True

    assert record["review"][
        "human_review_required"
    ] is True

    assert len(record["audit_events"]) >= 7

    assert record["run_id"]


def test_unique_workflow_run_ids():

    run_ids = [
        record["run_id"]
        for record in CASES
    ]

    assert len(run_ids) == len(set(run_ids))
