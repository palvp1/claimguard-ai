from pathlib import Path
from datetime import date, timedelta
import random
import json
import sqlite3

import pandas as pd

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

POLICIES = DATA / "policies"
MEMBERS = DATA / "members"
CASES = DATA / "cases"
EVALUATION = DATA / "evaluation"
DOCUMENTS = CASES / "documents"

for folder in [
    POLICIES, MEMBERS, CASES,
    EVALUATION, DOCUMENTS
]:
    folder.mkdir(parents=True, exist_ok=True)

random.seed(42)

REFERENCE_DATE = date(2026, 11, 28)

N_MEMBERS = 1000
N_CASES = 200


# ==================================================
# 2. FICTIONAL INSURANCE POLICIES
# ==================================================

services = [
    ("MRI-001", "Lumbar Spine MRI", "72148"),
    ("MRI-002", "Brain MRI", "70551"),
    ("MRI-003", "Knee MRI", "73721"),
    ("MRI-004", "Cervical Spine MRI", "72141"),
    ("MRI-005", "Shoulder MRI", "73221"),
    ("CT-001", "Head CT", "70450"),
    ("CT-002", "Chest CT", "71250"),
    ("CT-003", "Abdominal CT", "74150"),
    ("CT-004", "Pelvic CT", "72192"),
    ("CT-005", "Sinus CT", "70486")
]

policies = []

for policy_id, service, code in services:

    requirements = [
        "provider_order",
        "clinical_notes",
        "diagnosis_documentation"
    ]

    if policy_id.startswith("MRI"):
        requirements.append(
            "prior_treatment_summary"
        )
    else:
        requirements.append(
            "imaging_justification"
        )

    policy = {
        "policy_id": policy_id,
        "service": service,
        "procedure_code": code,
        "version": "1.0",
        "effective_date": "2026-01-01",
        "required_documents": requirements,
        "synthetic": True
    }

    policies.append(policy)

    policy_text = f"""
CLAIMGUARD AI - FICTIONAL INSURANCE POLICY

Policy ID: {policy_id}
Service: {service}
Procedure Code: {code}
Version: 1.0
Effective Date: 2026-01-01

SECTION 1: PURPOSE

This fictional policy demonstrates
prior authorization documentation review
for {service}.

SECTION 2: MEMBER ELIGIBILITY

The member must have active coverage
on the requested service date.

Inactive or unverified coverage must
be routed for human review.

SECTION 3: DOCUMENTATION REQUIREMENTS

The following documents are required
for this synthetic workflow:

"""

    for index, requirement in enumerate(
        requirements, start=1
    ):
        policy_text += (
            f"3.{index} "
            f"{requirement.replace('_', ' ').title()}\n"
        )

    policy_text += """

SECTION 4: REVIEW WORKFLOW

Missing documentation must be identified
and communicated to a human reviewer.

A procedure code mismatch must be flagged
for manual investigation.

Documentation completeness does not
establish medical necessity or guarantee
insurance coverage.

SECTION 5: HUMAN OVERSIGHT

The AI system must not independently
approve or deny medical services.

DISCLAIMER

This is a fictional educational policy.
It is not a real insurance coverage policy
or clinical guideline.
"""

    (POLICIES / f"{policy_id}.txt").write_text(
        policy_text,
        encoding="utf-8"
    )

with open(
    POLICIES / "policy_catalog.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(policies, file, indent=2)


# ==================================================
# 3. SYNTHETIC INSURANCE MEMBERS
# ==================================================

members = []

for i in range(1, N_MEMBERS + 1):

    active = random.random() < 0.85

    start_date = (
        REFERENCE_DATE - timedelta(days=365)
    )

    end_date = (
        REFERENCE_DATE + timedelta(days=180)
        if active
        else REFERENCE_DATE - timedelta(days=30)
    )

    members.append({
        "member_id": f"MEM-{i:05d}",
        "member_name": f"Synthetic Member {i:05d}",
        "age": random.randint(18, 85),
        "plan_type": random.choice([
            "Demo PPO",
            "Demo HMO",
            "Demo EPO"
        ]),
        "coverage_status": (
            "ACTIVE" if active else "INACTIVE"
        ),
        "coverage_start": start_date.isoformat(),
        "coverage_end": end_date.isoformat(),
        "synthetic": True
    })

member_df = pd.DataFrame(members)

member_df.to_csv(
    MEMBERS / "insurance_members.csv",
    index=False
)

db_path = MEMBERS / "insurance.db"

with sqlite3.connect(db_path) as connection:

    member_df.to_sql(
        "members",
        connection,
        if_exists="replace",
        index=False
    )

    connection.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS
        idx_member_id
        ON members(member_id)
        """
    )


# ==================================================
# 4. PDF DOCUMENT GENERATOR
# ==================================================

styles = getSampleStyleSheet()


def create_clinical_pdf(case, path):

    document = SimpleDocTemplate(
        str(path),
        pagesize=letter
    )

    story = [
        Paragraph(
            "SYNTHETIC PRIOR AUTHORIZATION",
            styles["Title"]
        ),
        Spacer(1, 15),
        Paragraph(
            "Fictional educational record. "
            "Not real patient information.",
            styles["Normal"]
        ),
        Spacer(1, 15)
    ]

    fields = {
        "Authorization ID": case["case_id"],
        "Member ID": case["member_id"],
        "Provider ID": case["provider_id"],
        "Requested Service": case["service"],
        "Procedure Code": case["procedure_code"],
        "Service Date": case["service_date"]
    }

    for label, value in fields.items():

        story.append(
            Paragraph(
                f"<b>{label}:</b> {value}",
                styles["Normal"]
            )
        )

        story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            "Submitted Supporting Documentation",
            styles["Heading2"]
        )
    )

    for item in case["submitted_documents"]:

        story.append(
            Paragraph(
                f"- {item.replace('_', ' ').title()}",
                styles["Normal"]
            )
        )

        story.append(Spacer(1, 5))

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "This document contains simulated "
            "administrative information only. "
            "It does not establish clinical necessity.",
            styles["Normal"]
        )
    )

    document.build(story)


# ==================================================
# 5. AUTHORIZATION CASE GENERATION
# ==================================================

active_members = [
    member for member in members
    if member["coverage_status"] == "ACTIVE"
]

inactive_members = [
    member for member in members
    if member["coverage_status"] == "INACTIVE"
]

scenarios = [
    "DOCUMENTATION_COMPLETE",
    "MISSING_DOCUMENTATION",
    "INACTIVE_COVERAGE",
    "PROCEDURE_MISMATCH",
    "MULTIPLE_ISSUES"
]

cases = []
labels = []

for i in range(1, N_CASES + 1):

    scenario = scenarios[
        (i - 1) % len(scenarios)
    ]

    policy = random.choice(policies)

    if scenario in [
        "INACTIVE_COVERAGE",
        "MULTIPLE_ISSUES"
    ]:
        member = random.choice(inactive_members)
    else:
        member = random.choice(active_members)

    required = policy["required_documents"].copy()
    submitted = required.copy()

    if scenario in [
        "MISSING_DOCUMENTATION",
        "MULTIPLE_ISSUES"
    ]:

        missing_item = random.choice(submitted)
        submitted.remove(missing_item)

    procedure_code = policy["procedure_code"]

    if scenario == "PROCEDURE_MISMATCH":

        alternative_codes = [
            p["procedure_code"]
            for p in policies
            if p["procedure_code"] != procedure_code
        ]

        procedure_code = random.choice(
            alternative_codes
        )

    case_id = f"AUTH-2026-{i:05d}"

    case = {
        "case_id": case_id,
        "member_id": member["member_id"],
        "provider_id": (
            f"PROV-{random.randint(1, 30):03d}"
        ),
        "service": policy["service"],
        "procedure_code": procedure_code,
        "service_date": REFERENCE_DATE.isoformat(),
        "submitted_documents": submitted,
        "document_path": (
            f"data/cases/documents/{case_id}.pdf"
        ),
        "synthetic": True
    }

    missing = sorted(
        set(required) - set(submitted)
    )

    label = {
        "case_id": case_id,
        "scenario": scenario,
        "expected_policy_id": policy["policy_id"],
        "expected_eligibility": (
            member["coverage_status"]
        ),
        "expected_missing_documents": missing,
        "expected_procedure_mismatch": (
            procedure_code
            != policy["procedure_code"]
        ),
        "expected_review_status": (
            "READY_FOR_HUMAN_REVIEW"
            if scenario == "DOCUMENTATION_COMPLETE"
            else "REQUIRES_ATTENTION"
        )
    }

    cases.append(case)
    labels.append(label)

    create_clinical_pdf(
        case,
        DOCUMENTS / f"{case_id}.pdf"
    )


# ==================================================
# 6. SAVE AUTHORIZATION DATA
# ==================================================

with open(
    CASES / "authorization_cases.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(cases, file, indent=2)

case_df = pd.DataFrame(cases)

case_df["submitted_documents"] = (
    case_df["submitted_documents"]
    .apply(json.dumps)
)

case_df.to_csv(
    CASES / "authorization_cases.csv",
    index=False
)

with sqlite3.connect(db_path) as connection:

    case_df.to_sql(
        "authorization_cases",
        connection,
        if_exists="replace",
        index=False
    )


# ==================================================
# 7. EVALUATION DATASET
# ==================================================

# Separate expected results from application inputs.
# Select 10 cases per scenario.

evaluation_labels = []

for scenario in scenarios:

    matching = [
        label for label in labels
        if label["scenario"] == scenario
    ]

    evaluation_labels.extend(
        random.sample(matching, 10)
    )

with open(
    EVALUATION / "evaluation_cases.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        evaluation_labels,
        file,
        indent=2
    )

with open(
    EVALUATION / "ground_truth.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(labels, file, indent=2)


# ==================================================
# 8. GENERATION SUMMARY
# ==================================================

print("\n" + "=" * 60)
print("CLAIMGUARD AI - SYNTHETIC DATA GENERATION")
print("=" * 60)

print(f"Insurance members: {len(members):,}")
print(f"Active members: {len(active_members):,}")
print(f"Inactive members: {len(inactive_members):,}")
print(f"Fictional policies: {len(policies)}")
print(f"Authorization cases: {len(cases)}")
print(f"Clinical PDF documents: {len(cases)}")
print(f"Evaluation cases: {len(evaluation_labels)}")

print("\nAUTHORIZATION SCENARIOS")
print("-" * 60)

print(
    pd.DataFrame(labels)["scenario"]
    .value_counts()
    .to_string()
)

print("\nSQLite database:")
print(db_path)

print("\nAll records and policies are fictional.")
print("No real patient information is used.")

print("\n" + "=" * 60)
print("DATA GENERATION COMPLETED SUCCESSFULLY")
print("=" * 60)
