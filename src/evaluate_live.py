from pathlib import Path
import sys
import json
import time
import argparse
from collections import defaultdict
from statistics import mean, median

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score
)

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.workflow import run_review
from src.schemas.authorization import AuthorizationRequest


# ==================================================
# 1. CONFIGURATION
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "--limit",
    type=int,
    default=50
)

args = parser.parse_args()


def load_json(path):
    return json.loads(
        path.read_text(encoding="utf-8")
    )


labels = load_json(
    ROOT / "data/evaluation/evaluation_cases.json"
)

cases = load_json(
    ROOT / "data/cases/authorization_cases.json"
)

case_lookup = {
    case["case_id"]: case
    for case in cases
}

# Interleave scenarios so a small pilot
# includes every scenario.

groups = defaultdict(list)

for label in labels:
    groups[label["scenario"]].append(label)

ordered_labels = []

for index in range(
    max(len(group) for group in groups.values())
):
    for group in groups.values():
        if index < len(group):
            ordered_labels.append(group[index])

labels = ordered_labels[:max(1, args.limit)]

results = []
missing_true = []
missing_pred = []

start_time = time.perf_counter()

report_name = (
    "live_evaluation.json"
    if len(labels) == 50
    else f"live_evaluation_pilot_{len(labels)}.json"
)

report_path = ROOT / "reports" / report_name

report_path.parent.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# 2. LIVE PIPELINE EVALUATION
# ==================================================

print("=" * 70)
print("CLAIMGUARD AI - LIVE AI EVALUATION")
print("=" * 70)
print("Cases:", len(labels))
print("Input: Synthetic PDF documents")
print("Model: Live configured OpenAI model")
print("=" * 70)

for index, label in enumerate(labels, start=1):

    case_id = label["case_id"]
    case = case_lookup[case_id]

    pdf_path = ROOT / case["document_path"]

    case_start = time.perf_counter()

    try:

        expected = AuthorizationRequest(
            **{
                key: value
                for key, value in case.items()
                if key in AuthorizationRequest.model_fields
            }
        ).model_dump(mode="json")

        result = run_review(
            file_path=str(pdf_path)
        )

        if (
            result.get("workflow_status")
            != "AWAITING_HUMAN_REVIEW"
        ):
            raise RuntimeError(
                result.get("error")
                or "Workflow did not reach human review."
            )

        authorization = result["authorization"]
        extraction = result.get("extraction", {})
        eligibility = result["eligibility"]
        policy = result["policy"]
        compliance = result["compliance"]
        review = result["review"]

        # Validate extracted authorization schema.

        validated = AuthorizationRequest.model_validate(
            authorization
        ).model_dump(mode="json")

        # Compare individual extracted fields.

        field_checks = {}

        for field, expected_value in expected.items():

            predicted_value = validated.get(field)

            if field == "submitted_documents":

                field_checks[field] = (
                    set(expected_value)
                    == set(predicted_value or [])
                )

            else:

                field_checks[field] = (
                    expected_value == predicted_value
                )

        expected_missing = set(
            label["expected_missing_documents"]
        )

        predicted_missing = set(
            compliance["missing_documents"]
        )

        document_types = (
            set(policy.get("required_documents", []))
            | expected_missing
            | predicted_missing
        )

        for document in sorted(document_types):

            missing_true.append(
                int(document in expected_missing)
            )

            missing_pred.append(
                int(document in predicted_missing)
            )

        # Validate reference IDs against available evidence.
        # This does not prove semantic citation correctness.

        references = review.get(
            "evidence_references", []
        )

        available_evidence = review.get(
            "evidence", {}
        )

        valid_reference_count = sum(
            reference in available_evidence
            for reference in references
        )

        checks = {

            "structured_output_valid": True,

            "extraction_exact_match":
                all(field_checks.values()),

            "eligibility_correct": (
                eligibility["status"]
                == label["expected_eligibility"]
            ),

            "policy_correct": (
                policy["policy_id"]
                == label["expected_policy_id"]
            ),

            "missing_documents_correct": (
                expected_missing
                == predicted_missing
            ),

            "procedure_mismatch_correct": (
                policy["procedure_mismatch"]
                == label["expected_procedure_mismatch"]
            ),

            "review_status_correct": (
                compliance["review_status"]
                == label["expected_review_status"]
            ),

            "synthesis_status_consistent": (
                review.get("review_status")
                == compliance["review_status"]
            ),

            "llm_synthesis_success": (
                review.get("generation_method")
                == "LLM"
            ),

            "evidence_references_valid": (
                bool(references)
                and valid_reference_count
                == len(references)
            ),

            "human_review_required": (
                compliance.get("human_review_required")
                is True
                and review.get("human_review_required")
                is True
            )
        }

        record = {

            "case_id": case_id,

            "scenario": label["scenario"],

            "expected": label,

            "extracted_authorization": validated,

            "field_checks": field_checks,

            "checks": checks,

            "all_checks_passed": all(
                checks.values()
            ),

            "generation_method": review.get(
                "generation_method"
            ),

            "evidence_reference_count":
                len(references),

            "valid_reference_count":
                valid_reference_count,

            "predicted": {

                "eligibility":
                    eligibility["status"],

                "policy_id":
                    policy["policy_id"],

                "missing_documents":
                    sorted(predicted_missing),

                "procedure_mismatch":
                    policy["procedure_mismatch"],

                "review_status":
                    compliance["review_status"]
            },

            "executive_summary": review.get(
                "executive_summary"
            ),

            "input_tokens": (
                (extraction.get("input_tokens") or 0)
                + (review.get("input_tokens") or 0)
            ),

            "output_tokens": (
                (extraction.get("output_tokens") or 0)
                + (review.get("output_tokens") or 0)
            ),

            "processing_time_seconds": round(
                time.perf_counter() - case_start,
                3
            )
        }

        results.append(record)

        status = (
            "PASS"
            if record["all_checks_passed"]
            else "FAIL"
        )

        print(
            f"[{index:02d}/{len(labels)}] "
            f"{case_id} | "
            f"{label['scenario']} | "
            f"{status} | "
            f"{record['processing_time_seconds']}s"
        )

        if status == "FAIL":

            print(
                "  Failed checks:",
                [
                    key
                    for key, value in checks.items()
                    if not value
                ]
            )

    except Exception as error:

        results.append({

            "case_id": case_id,

            "scenario": label["scenario"],

            "error": str(error),

            "checks": {},

            "field_checks": {},

            "all_checks_passed": False,

            "processing_time_seconds": round(
                time.perf_counter() - case_start,
                3
            )
        })

        print(
            f"[{index:02d}/{len(labels)}] "
            f"{case_id} | ERROR: {error}"
        )

    # Save incremental progress.

    report_path.write_text(
        json.dumps(
            {
                "status": "IN_PROGRESS",
                "completed_cases": len(results),
                "planned_cases": len(labels),
                "case_results": results
            },
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )


# ==================================================
# 3. AGGREGATE PERFORMANCE METRICS
# ==================================================

total = len(labels)

successful = [
    record
    for record in results
    if "error" not in record
]


def percentage(value):
    return round(value * 100, 2)


def check_accuracy(name):

    return percentage(
        sum(
            record["checks"].get(name, False)
            for record in results
        ) / total
    )


correct_fields = sum(
    sum(record["field_checks"].values())
    for record in results
)

total_fields = (
    total * len(AuthorizationRequest.model_fields)
)

reference_count = sum(
    record.get("evidence_reference_count", 0)
    for record in results
)

valid_references = sum(
    record.get("valid_reference_count", 0)
    for record in results
)

latencies = sorted(
    record["processing_time_seconds"]
    for record in successful
)

metrics = {

    "evaluation_cases": total,

    "successfully_processed": len(successful),

    "processing_errors": total - len(successful),

    "document_extraction_field_accuracy":
        percentage(correct_fields / total_fields),

    "document_extraction_exact_match":
        check_accuracy("extraction_exact_match"),

    "structured_output_success":
        check_accuracy("structured_output_valid"),

    "eligibility_accuracy":
        check_accuracy("eligibility_correct"),

    "policy_resolution_accuracy":
        check_accuracy("policy_correct"),

    "missing_document_exact_match":
        check_accuracy("missing_documents_correct"),

    "missing_document_precision":
        percentage(
            precision_score(
                missing_true,
                missing_pred,
                zero_division=0
            )
        ) if missing_true else None,

    "missing_document_recall":
        percentage(
            recall_score(
                missing_true,
                missing_pred,
                zero_division=0
            )
        ) if missing_true else None,

    "missing_document_f1":
        percentage(
            f1_score(
                missing_true,
                missing_pred,
                zero_division=0
            )
        ) if missing_true else None,

    "procedure_mismatch_accuracy":
        check_accuracy("procedure_mismatch_correct"),

    "review_classification_accuracy":
        check_accuracy("review_status_correct"),

    "synthesis_status_consistency":
        check_accuracy("synthesis_status_consistent"),

    "llm_synthesis_success_rate":
        check_accuracy("llm_synthesis_success"),

    "deterministic_fallback_count":
        sum(
            record.get("generation_method")
            == "DETERMINISTIC_FALLBACK"
            for record in results
        ),

    "evidence_reference_id_validity":
        percentage(
            valid_references / reference_count
        ) if reference_count else None,

    "cases_with_valid_evidence_references":
        check_accuracy("evidence_references_valid"),

    "human_review_requirement_rate":
        check_accuracy("human_review_required"),

    "all_checks_pass_rate":
        percentage(
            sum(
                record["all_checks_passed"]
                for record in results
            ) / total
        ),

    "average_latency_seconds":
        round(mean(latencies), 3)
        if latencies else None,

    "median_latency_seconds":
        round(median(latencies), 3)
        if latencies else None,

    "total_input_tokens":
        sum(
            record.get("input_tokens", 0)
            for record in results
        ),

    "total_output_tokens":
        sum(
            record.get("output_tokens", 0)
            for record in results
        ),

    "total_evaluation_time_seconds":
        round(time.perf_counter() - start_time, 2)
}


# ==================================================
# 4. SCENARIO PERFORMANCE
# ==================================================

scenario_metrics = {}

for scenario in groups:

    records = [
        record
        for record in results
        if record["scenario"] == scenario
    ]

    if not records:
        continue

    passed = sum(
        record["all_checks_passed"]
        for record in records
    )

    scenario_metrics[scenario] = {

        "cases": len(records),

        "passed": passed,

        "failed": len(records) - passed,

        "pass_rate":
            percentage(passed / len(records))
    }


# ==================================================
# 5. SAVE FINAL REPORT
# ==================================================

report = {

    "status": "COMPLETED",

    "evaluation_type":
        "Live PDF-to-human-review evaluation",

    "synthetic_data_only": True,

    "metrics": metrics,

    "scenario_metrics": scenario_metrics,

    "limitations": [

        "Evaluation uses synthetic PDF manifests.",

        "Policies and member records are fictional.",

        "Evidence reference validity checks IDs, "
        "not semantic entailment.",

        "Missing-document F1 is calculated on "
        "successfully processed cases.",

        "Token totals reflect reported usage and "
        "may exclude retries, failed calls and embeddings.",

        "Results do not establish clinical accuracy "
        "or production healthcare readiness."
    ],

    "case_results": results
}

report_path.write_text(
    json.dumps(report, indent=2, default=str),
    encoding="utf-8"
)

print("\n" + "=" * 70)
print("LIVE AI EVALUATION RESULTS")
print("=" * 70)

print(json.dumps(metrics, indent=2))

print("\nSCENARIO PERFORMANCE")

print(json.dumps(scenario_metrics, indent=2))

print("\nReport saved:", report_path)

print("=" * 70)
