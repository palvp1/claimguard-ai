from pathlib import Path
import sys
import json
import time
from collections import defaultdict

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.eligibility_agent import (
    verify_eligibility
)

from src.agents.policy_agent import (
    resolve_policy
)

from src.agents.compliance_agent import (
    check_compliance
)

from src.rag.policy_index import (
    get_vector_store,
    load_policy_catalog
)

from src.rag.policy_retriever import (
    retrieve_policy_evidence
)

from src.schemas.authorization import (
    AuthorizationRequest
)


# ==================================================
# 1. LOAD EVALUATION DATA
# ==================================================

def load_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


labels = load_json(
    ROOT / "data" / "evaluation"
    / "evaluation_cases.json"
)

cases = load_json(
    ROOT / "data" / "cases"
    / "authorization_cases.json"
)

case_lookup = {
    case["case_id"]: case
    for case in cases
}

catalog = load_policy_catalog()

document_types = sorted({
    document
    for policy in catalog
    for document in policy["required_documents"]
})

store = get_vector_store()

results = []

scenario_results = defaultdict(list)

missing_true = []
missing_pred = []

start_time = time.perf_counter()


# ==================================================
# 2. EXECUTE EVALUATION
# ==================================================

print("=" * 70)
print("CLAIMGUARD AI - CORE EVALUATION")
print("=" * 70)

for index, label in enumerate(labels, start=1):

    case_id = label["case_id"]

    case = case_lookup[case_id]

    authorization = AuthorizationRequest(
        **{
            key: value
            for key, value in case.items()
            if key in AuthorizationRequest.model_fields
        }
    ).model_dump(mode="json")

    try:

        # Deterministic eligibility verification

        eligibility = verify_eligibility(
            authorization["member_id"],
            authorization["service_date"]
        )

        # Policy resolution

        policy = resolve_policy(
            authorization["service"],
            authorization["procedure_code"],
            store=store
        )

        # Independent, unfiltered semantic retrieval.
        # Do not pass the expected policy ID.

        query = (
            f"Prior authorization requirements "
            f"for {authorization['service']}. "
            f"Required clinical documentation "
            f"and eligibility requirements."
        )

        retrieved = retrieve_policy_evidence(
            query,
            top_k=5,
            store=store
        )

        retrieved_policy_ids = [
            item["policy_id"]
            for item in retrieved
        ]

        # Deterministic compliance validation

        compliance = check_compliance(
            authorization,
            eligibility,
            policy
        )

        expected_missing = set(
            label["expected_missing_documents"]
        )

        predicted_missing = set(
            compliance["missing_documents"]
        )

        # Evaluate each possible missing document.

        all_documents = sorted(
            set(document_types)
            | expected_missing
            | predicted_missing
        )

        for document in all_documents:

            missing_true.append(
                int(document in expected_missing)
            )

            missing_pred.append(
                int(document in predicted_missing)
            )

        checks = {

            "eligibility_correct": (
                eligibility["status"]
                == label["expected_eligibility"]
            ),

            "policy_correct": (
                policy["policy_id"]
                == label["expected_policy_id"]
            ),

            "retrieval_top1_correct": (
                bool(retrieved_policy_ids)
                and retrieved_policy_ids[0]
                == label["expected_policy_id"]
            ),

            "retrieval_top5_correct": (
                label["expected_policy_id"]
                in retrieved_policy_ids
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

            "human_review_required": (
                compliance["human_review_required"]
                is True
            )
        }

        result = {
            "case_id": case_id,
            "scenario": label["scenario"],
            "expected": label,
            "predicted": {
                "eligibility": eligibility["status"],
                "policy_id": policy["policy_id"],
                "missing_documents":
                    sorted(predicted_missing),
                "procedure_mismatch":
                    policy["procedure_mismatch"],
                "review_status":
                    compliance["review_status"],
                "retrieved_policy_ids":
                    retrieved_policy_ids
            },
            "checks": checks,
            "all_checks_passed": all(checks.values())
        }

        results.append(result)

        scenario_results[
            label["scenario"]
        ].append(result)

        status = (
            "PASS"
            if result["all_checks_passed"]
            else "FAIL"
        )

        print(
            f"[{index:02d}/{len(labels)}] "
            f"{case_id} | "
            f"{label['scenario']} | "
            f"{status}"
        )

        if status == "FAIL":

            failed = [
                key
                for key, value in checks.items()
                if not value
            ]

            print("   Failed checks:", failed)

    except Exception as error:

        result = {
            "case_id": case_id,
            "scenario": label["scenario"],
            "error": str(error),
            "checks": {},
            "all_checks_passed": False
        }

        results.append(result)

        scenario_results[
            label["scenario"]
        ].append(result)

        print(
            f"[{index:02d}/{len(labels)}] "
            f"{case_id} | ERROR: {error}"
        )


# ==================================================
# 3. CALCULATE METRICS
# ==================================================

total = len(labels)

successful = [
    result
    for result in results
    if "error" not in result
]


def percentage(value):

    return round(value * 100, 2)


def check_accuracy(check_name):

    return percentage(
        sum(
            result["checks"].get(
                check_name, False
            )
            for result in results
        ) / total
    )


metrics = {

    "evaluation_cases": total,

    "successfully_processed": len(successful),

    "processing_errors": total - len(successful),

    "eligibility_accuracy":
        check_accuracy("eligibility_correct"),

    "policy_resolution_accuracy":
        check_accuracy("policy_correct"),

    "policy_retrieval_recall_at_1":
        check_accuracy("retrieval_top1_correct"),

    "policy_retrieval_recall_at_5":
        check_accuracy("retrieval_top5_correct"),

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
        check_accuracy(
            "procedure_mismatch_correct"
        ),

    "review_classification_accuracy":
        check_accuracy(
            "review_status_correct"
        ),

    "human_review_requirement_rate":
        check_accuracy(
            "human_review_required"
        ),

    "all_checks_pass_rate":
        percentage(
            sum(
                result["all_checks_passed"]
                for result in results
            ) / total
        ),

    "processing_time_seconds":
        round(
            time.perf_counter() - start_time,
            2
        )
}


# ==================================================
# 4. SCENARIO-LEVEL PERFORMANCE
# ==================================================

scenario_metrics = {}

for scenario, records in scenario_results.items():

    passed = sum(
        record["all_checks_passed"]
        for record in records
    )

    scenario_metrics[scenario] = {
        "cases": len(records),
        "passed": passed,
        "failed": len(records) - passed,
        "pass_rate": percentage(
            passed / len(records)
        )
    }


# ==================================================
# 5. SAVE EVALUATION REPORT
# ==================================================

report = {

    "evaluation_type":
        "Structured input core validation "
        "and semantic policy retrieval",

    "synthetic_data_only": True,

    "limitations": [
        "Does not evaluate PDF extraction.",
        "Does not evaluate LLM synthesis.",
        "Missing-document precision, recall and F1 "
        "are calculated on successfully processed cases.",
        "Retrieval queries use the submitted service "
        "name, not the expected policy ID.",
        "Synthetic evaluation does not establish "
        "real-world healthcare performance."
    ],

    "metrics": metrics,

    "scenario_metrics": scenario_metrics,

    "case_results": results
}

report_path = (
    ROOT / "reports" / "core_evaluation.json"
)

report_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

report_path.write_text(
    json.dumps(report, indent=2, default=str),
    encoding="utf-8"
)


# ==================================================
# 6. PRINT FINAL RESULTS
# ==================================================

print("\n" + "=" * 70)
print("CORE EVALUATION RESULTS")
print("=" * 70)

print(json.dumps(metrics, indent=2))

print("\nSCENARIO PERFORMANCE")

print(
    json.dumps(
        scenario_metrics,
        indent=2
    )
)

print("\nReport saved:", report_path)

print("=" * 70)
