from pathlib import Path
from typing import TypedDict
from datetime import datetime, timezone
import sys
import json
import time
import uuid

from langgraph.graph import (
    StateGraph,
    START,
    END
)

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.document_agent import (
    extract_authorization
)

from src.agents.eligibility_agent import (
    verify_eligibility
)

from src.agents.policy_agent import (
    resolve_policy
)

from src.agents.compliance_agent import (
    check_compliance
)

from src.agents.review_agent import (
    generate_review
)

from src.schemas.authorization import (
    AuthorizationRequest
)


# ==================================================
# 1. SHARED WORKFLOW STATE
# ==================================================

class ReviewState(TypedDict, total=False):

    run_id: str
    file_path: str
    input_type: str

    authorization: dict
    extraction: dict
    eligibility: dict
    policy: dict
    compliance: dict
    review: dict

    audit_events: list[dict]

    workflow_status: str
    error: str | None

    processing_time_seconds: float


# ==================================================
# 2. AUDIT EVENTS
# ==================================================

def audit(state, agent, status, message):

    event = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "agent": agent,
        "status": status,
        "message": message
    }

    return [
        *state.get("audit_events", []),
        event
    ]


# ==================================================
# 3. DOCUMENT INTELLIGENCE NODE
# ==================================================

def document_node(state):

    try:

        if state["input_type"] == "PDF":

            result = extract_authorization(
                state["file_path"]
            )

            authorization = (
                result.authorization.model_dump(
                    mode="json"
                )
            )

            extraction = result.model_dump(
                mode="json"
            )

        else:

            authorization = (
                AuthorizationRequest.model_validate(
                    state["authorization"]
                ).model_dump(mode="json")
            )

            extraction = {
                "extraction_method":
                    "VALIDATED_JSON",
                "input_tokens": 0,
                "output_tokens": 0
            }

        return {
            "authorization": authorization,
            "extraction": extraction,
            "error": None,
            "audit_events": audit(
                state,
                "document_intelligence",
                "SUCCESS",
                "Authorization fields extracted "
                "and validated."
            )
        }

    except Exception as error:

        return {
            "error": str(error),
            "audit_events": audit(
                state,
                "document_intelligence",
                "FAILED",
                type(error).__name__
            )
        }


# ==================================================
# 4. ELIGIBILITY NODE
# ==================================================

def eligibility_node(state):

    try:

        authorization = state["authorization"]

        result = verify_eligibility(
            authorization["member_id"],
            authorization["service_date"]
        )

        return {
            "eligibility": result,
            "error": None,
            "audit_events": audit(
                state,
                "eligibility_verification",
                "SUCCESS",
                result["status"]
            )
        }

    except Exception as error:

        return {
            "error": str(error),
            "audit_events": audit(
                state,
                "eligibility_verification",
                "FAILED",
                type(error).__name__
            )
        }


# ==================================================
# 5. POLICY RETRIEVAL NODE
# ==================================================

def policy_node(state):

    try:

        authorization = state["authorization"]

        result = resolve_policy(
            authorization["service"],
            authorization["procedure_code"]
        )

        return {
            "policy": result,
            "error": None,
            "audit_events": audit(
                state,
                "policy_retrieval",
                "SUCCESS",
                (
                    f"Policy status: "
                    f"{result['status']}; "
                    f"Policy ID: "
                    f"{result['policy_id']}"
                )
            )
        }

    except Exception as error:

        return {
            "error": str(error),
            "audit_events": audit(
                state,
                "policy_retrieval",
                "FAILED",
                type(error).__name__
            )
        }


# ==================================================
# 6. COMPLIANCE NODE
# ==================================================

def compliance_node(state):

    try:

        result = check_compliance(
            state["authorization"],
            state["eligibility"],
            state["policy"]
        )

        return {
            "compliance": result,
            "error": None,
            "audit_events": audit(
                state,
                "compliance_validation",
                "SUCCESS",
                (
                    f"{result['finding_count']} "
                    "findings identified."
                )
            )
        }

    except Exception as error:

        return {
            "error": str(error),
            "audit_events": audit(
                state,
                "compliance_validation",
                "FAILED",
                type(error).__name__
            )
        }


# ==================================================
# 7. CONDITIONAL REVIEW NODES
# ==================================================

def attention_node(state):

    return {
        "audit_events": audit(
            state,
            "conditional_router",
            "ROUTED",
            "Authorization requires attention."
        )
    }


def ready_node(state):

    return {
        "audit_events": audit(
            state,
            "conditional_router",
            "ROUTED",
            "Documentation checks complete."
        )
    }


# ==================================================
# 8. REVIEW SYNTHESIS NODE
# ==================================================

def review_node(state):

    result = generate_review(
        state["authorization"],
        state["eligibility"],
        state["policy"],
        state["compliance"]
    )

    return {
        "review": result,
        "audit_events": audit(
            state,
            "review_synthesis",
            "SUCCESS",
            result["generation_method"]
        )
    }


# ==================================================
# 9. HUMAN REVIEW HANDOFF
# ==================================================

def human_review_node(state):

    return {
        "workflow_status":
            "AWAITING_HUMAN_REVIEW",

        "audit_events": audit(
            state,
            "human_review_handoff",
            "PENDING",
            "No autonomous coverage decision made."
        )
    }


def error_node(state):

    return {
        "workflow_status":
            "PROCESSING_ERROR",

        "audit_events": audit(
            state,
            "error_handler",
            "FAILED",
            "Processing stopped. "
            "Manual investigation required."
        )
    }


# ==================================================
# 10. CONDITIONAL ROUTING
# ==================================================

def route_error(state):

    return (
        "error"
        if state.get("error")
        else "continue"
    )


def route_compliance(state):

    if state.get("error"):
        return "error"

    if (
        state["compliance"]["review_status"]
        == "REQUIRES_ATTENTION"
    ):
        return "attention"

    return "ready"


# ==================================================
# 11. BUILD LANGGRAPH
# ==================================================

def build_workflow():

    graph = StateGraph(ReviewState)

    graph.add_node(
        "document", document_node
    )

    graph.add_node(
        "eligibility", eligibility_node
    )

    graph.add_node(
        "policy", policy_node
    )

    graph.add_node(
        "compliance", compliance_node
    )

    graph.add_node(
        "attention", attention_node
    )

    graph.add_node(
        "ready", ready_node
    )

    graph.add_node(
        "review", review_node
    )

    graph.add_node(
        "human_review", human_review_node
    )

    graph.add_node(
        "error", error_node
    )

    graph.add_edge(START, "document")

    graph.add_conditional_edges(
        "document",
        route_error,
        {
            "continue": "eligibility",
            "error": "error"
        }
    )

    graph.add_conditional_edges(
        "eligibility",
        route_error,
        {
            "continue": "policy",
            "error": "error"
        }
    )

    graph.add_conditional_edges(
        "policy",
        route_error,
        {
            "continue": "compliance",
            "error": "error"
        }
    )

    graph.add_conditional_edges(
        "compliance",
        route_compliance,
        {
            "attention": "attention",
            "ready": "ready",
            "error": "error"
        }
    )

    graph.add_edge("attention", "review")
    graph.add_edge("ready", "review")
    graph.add_edge("review", "human_review")

    graph.add_edge("human_review", END)
    graph.add_edge("error", END)

    return graph.compile()


WORKFLOW = build_workflow()


# ==================================================
# 12. EXECUTION INTERFACE
# ==================================================

def run_review(file_path=None, authorization=None):

    if (
        (file_path is None)
        == (authorization is None)
    ):
        raise ValueError(
            "Provide exactly one PDF or JSON input."
        )

    start = time.perf_counter()

    initial_state = {
        "run_id": str(uuid.uuid4()),

        "input_type": (
            "PDF" if file_path else "JSON"
        ),

        "audit_events": [],
        "workflow_status": "PROCESSING",
        "error": None
    }

    if file_path:
        initial_state["file_path"] = str(file_path)
    else:
        initial_state["authorization"] = authorization

    result = WORKFLOW.invoke(initial_state)

    result["processing_time_seconds"] = round(
        time.perf_counter() - start,
        3
    )

    return result


# ==================================================
# 13. END-TO-END DEMONSTRATION
# ==================================================

if __name__ == "__main__":

    print("\n" + "=" * 65)
    print("CLAIMGUARD AI - LANGGRAPH WORKFLOW")
    print("=" * 65)

    document_dir = (
        ROOT / "data" / "cases" / "documents"
    )

    results = []

    for index in range(1, 6):

        filename = f"AUTH-2026-{index:05d}.pdf"

        print(f"\nProcessing: {filename}")
        print("-" * 65)

        result = run_review(
            file_path=document_dir / filename
        )

        results.append(result)

        if result.get("error"):

            print("ERROR:", result["error"])
            continue

        print(
            "Service:",
            result["authorization"]["service"]
        )

        print(
            "Eligibility:",
            result["eligibility"]["status"]
        )

        print(
            "Policy:",
            result["policy"]["policy_id"]
        )

        print(
            "Procedure mismatch:",
            result["policy"]["procedure_mismatch"]
        )

        print(
            "Missing documents:",
            result["compliance"]["missing_documents"]
        )

        print(
            "Completeness:",
            result["compliance"][
                "documentation_completeness"
            ]
        )

        print(
            "Review status:",
            result["compliance"]["review_status"]
        )

        print(
            "Workflow status:",
            result["workflow_status"]
        )

        print(
            "Generation method:",
            result["review"]["generation_method"]
        )

        print(
            "Processing time:",
            result["processing_time_seconds"],
            "seconds"
        )

        print(
            "Audit events:",
            len(result["audit_events"])
        )

        print(
            "\nAI SUMMARY:",
            result["review"]["executive_summary"]
        )

    report_dir = ROOT / "reports"

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        report_dir / "workflow_demo.json"
    )

    output_path.write_text(
        json.dumps(
            results,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    successful = sum(
        result["workflow_status"]
        == "AWAITING_HUMAN_REVIEW"
        for result in results
    )

    print("\n" + "=" * 65)
    print("WORKFLOW DEMONSTRATION COMPLETED")
    print(f"Cases processed: {len(results)}")
    print(f"Successful handoffs: {successful}")
    print(f"Processing errors: {len(results)-successful}")
    print(f"Report saved: {output_path}")
    print("=" * 65)
