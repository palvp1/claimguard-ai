from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rag.policy_index import load_policy_catalog

from src.rag.policy_retriever import (
    retrieve_policy_evidence
)


def resolve_policy(service, procedure_code, store=None):

    result = {
        "status": "UNRESOLVED",
        "policy_id": None,
        "service": service,
        "submitted_procedure_code": procedure_code,
        "expected_procedure_code": None,
        "procedure_mismatch": None,
        "required_documents": [],
        "evidence": [],
        "reason": None
    }

    if not service:

        result["reason"] = (
            "Requested service is missing."
        )

        return result

    catalog = load_policy_catalog()

    matches = [
        policy for policy in catalog
        if policy["service"].strip().casefold()
        == service.strip().casefold()
    ]

    if len(matches) != 1:

        result["reason"] = (
            "A unique applicable policy "
            "could not be established."
        )

        return result

    policy = matches[0]

    evidence = retrieve_policy_evidence(
        query=(
            f"{service} documentation requirements, "
            "member eligibility, review workflow "
            "and human oversight"
        ),
        top_k=6,
        policy_id=policy["policy_id"],
        store=store
    )

    if not evidence:

        result["reason"] = (
            "No supporting policy evidence retrieved."
        )

        return result

    mismatch = (
        procedure_code != policy["procedure_code"]
        if procedure_code
        else None
    )

    result.update({
        "status": "RESOLVED",
        "policy_id": policy["policy_id"],
        "expected_procedure_code":
            policy["procedure_code"],
        "procedure_mismatch": mismatch,
        "required_documents":
            policy["required_documents"],
        "evidence": evidence,
        "reason": (
            "Policy resolved using requested service "
            "and verified policy catalog."
        )
    })

    return result


if __name__ == "__main__":

    print("=" * 60)
    print("CLAIMGUARD AI - POLICY AGENT")
    print("=" * 60)

    samples = [
        ("Chest CT", "71250"),
        ("Lumbar Spine MRI", "72148"),
        ("Abdominal CT", "70551")
    ]

    for service, code in samples:

        result = resolve_policy(service, code)

        summary = {
            key: value
            for key, value in result.items()
            if key != "evidence"
        }

        summary["evidence_count"] = len(
            result["evidence"]
        )

        print(json.dumps(summary, indent=2))

    print("\nPOLICY RESOLUTION COMPLETED")
