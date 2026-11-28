import json


def check_compliance(
    authorization,
    eligibility,
    policy
):

    findings = []

    submitted = set(
        authorization.get("submitted_documents", [])
    )

    required = set(
        policy.get("required_documents", [])
    )

    policy_resolved = (
        policy.get("status") == "RESOLVED"
    )

    missing = (
        sorted(required - submitted)
        if policy_resolved
        else []
    )

    if eligibility.get("status") != "ACTIVE":

        findings.append({
            "type": "ELIGIBILITY_ISSUE",
            "severity": "HIGH",
            "description": eligibility.get("reason"),
            "source": "insurance.db:members"
        })

    if not policy_resolved:

        findings.append({
            "type": "POLICY_UNRESOLVED",
            "severity": "HIGH",
            "description": policy.get("reason"),
            "source": "policy_catalog.json"
        })

    if policy.get("procedure_mismatch") is True:

        findings.append({
            "type": "PROCEDURE_CODE_MISMATCH",
            "severity": "HIGH",
            "description": (
                f"Submitted code "
                f"{authorization.get('procedure_code')} "
                f"does not match expected code "
                f"{policy.get('expected_procedure_code')}."
            ),
            "source": policy.get("policy_id"),
            "section": "SECTION 4: REVIEW WORKFLOW"
        })

    for document in missing:

        findings.append({
            "type": "MISSING_DOCUMENTATION",
            "severity": "MEDIUM",
            "description": (
                f"Required document missing: {document}"
            ),
            "source": policy.get("policy_id"),
            "section": (
                "SECTION 3: DOCUMENTATION REQUIREMENTS"
            )
        })

    required_fields = [
        "case_id",
        "member_id",
        "provider_id",
        "service",
        "procedure_code",
        "service_date"
    ]

    missing_fields = [
        field for field in required_fields
        if not authorization.get(field)
    ]

    for field in missing_fields:

        findings.append({
            "type": "MISSING_AUTHORIZATION_FIELD",
            "severity": "HIGH",
            "description": f"Missing field: {field}",
            "source": "authorization_document"
        })

    completeness = (
        round(
            len(required & submitted)
            / len(required) * 100,
            2
        )
        if policy_resolved and required
        else None
    )

    return {
        "review_status": (
            "REQUIRES_ATTENTION"
            if findings
            else "READY_FOR_HUMAN_REVIEW"
        ),
        "documentation_completeness": completeness,
        "required_documents": sorted(required),
        "submitted_documents": sorted(submitted),
        "missing_documents": missing,
        "missing_fields": missing_fields,
        "findings": findings,
        "finding_count": len(findings),
        "human_review_required": True,
        "disclaimer": (
            "Administrative documentation review only. "
            "Not a coverage or medical necessity decision."
        )
    }


if __name__ == "__main__":

    authorization = {
        "case_id": "DEMO-001",
        "member_id": "MEM-00001",
        "provider_id": "PROV-001",
        "service": "Lumbar Spine MRI",
        "procedure_code": "72148",
        "service_date": "2026-11-28",
        "submitted_documents": [
            "provider_order",
            "diagnosis_documentation",
            "prior_treatment_summary"
        ]
    }

    eligibility = {
        "status": "ACTIVE"
    }

    policy = {
        "status": "RESOLVED",
        "policy_id": "MRI-001",
        "procedure_mismatch": False,
        "required_documents": [
            "provider_order",
            "clinical_notes",
            "diagnosis_documentation",
            "prior_treatment_summary"
        ]
    }

    result = check_compliance(
        authorization,
        eligibility,
        policy
    )

    print(json.dumps(result, indent=2))
