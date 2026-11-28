from pathlib import Path
from contextlib import asynccontextmanager
from tempfile import TemporaryDirectory
from typing import Literal
import json
import logging
import shutil

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Query
)

from pydantic import BaseModel, Field

from src.workflow import run_review

from src.schemas.authorization import (
    AuthorizationRequest
)

from src.services.review_store import (
    initialize_database,
    save_review,
    list_reviews,
    get_review,
    record_reviewer_action,
    get_dashboard_stats
)

from src.rag.policy_index import (
    load_policy_catalog
)

from src.agents.eligibility_agent import (
    verify_eligibility
)

from datetime import date


ROOT = Path(__file__).resolve().parents[1]

MAX_UPLOAD_SIZE = 10 * 1024 * 1024

logger = logging.getLogger("claimguard")


# ==================================================
# 1. APPLICATION INITIALIZATION
# ==================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_database()

    yield


app = FastAPI(
    title="ClaimGuard AI API",
    description=(
        "Agentic AI healthcare insurance "
        "prior authorization review platform. "
        "Synthetic educational data only. "
        "No autonomous coverage decisions."
    ),
    version="1.0.0",
    lifespan=lifespan
)


# ==================================================
# 2. REQUEST SCHEMAS
# ==================================================

class ReviewerActionRequest(BaseModel):

    reviewer: str = Field(
        min_length=1,
        max_length=100
    )

    disposition: Literal[
        "REQUEST_ADDITIONAL_INFORMATION",
        "ESCALATE_FOR_REVIEW",
        "ADMINISTRATIVE_REVIEW_COMPLETE"
    ]

    notes: str = Field(
        min_length=1,
        max_length=2000
    )


# ==================================================
# 3. HEALTH AND SYSTEM ENDPOINTS
# ==================================================

@app.get("/")
def root():

    return {
        "application": "ClaimGuard AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
        "synthetic_data_only": True
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": "claimguard-api",
        "version": "1.0.0"
    }


# ==================================================
# 4. DASHBOARD ENDPOINT
# ==================================================

@app.get("/api/v1/dashboard")
def dashboard():

    return get_dashboard_stats()


# ==================================================
# 5. INSURANCE POLICY ENDPOINTS
# ==================================================

@app.get("/api/v1/policies")
def policies():

    catalog = load_policy_catalog()

    return {
        "total": len(catalog),
        "policies": catalog
    }


@app.get("/api/v1/policies/{policy_id}")
def policy_details(policy_id: str):

    catalog = load_policy_catalog()

    for policy in catalog:

        if policy["policy_id"] == policy_id:

            return policy

    raise HTTPException(
        status_code=404,
        detail="Policy not found."
    )


# ==================================================
# 6. ELIGIBILITY ENDPOINT
# ==================================================

@app.get("/api/v1/eligibility/{member_id}")
def eligibility(
    member_id: str,
    service_date: date
):

    return verify_eligibility(
        member_id,
        service_date
    )


# ==================================================
# 7. REVIEW EXECUTION HELPER
# ==================================================

def execute_review(
    file_path=None,
    authorization=None
):

    try:

        result = run_review(
            file_path=file_path,
            authorization=authorization
        )

        save_review(result)

    except Exception:

        logger.exception(
            "Review execution failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Review processing failed."
        )

    if result.get("error"):

        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "Authorization could not "
                    "be processed."
                ),
                "run_id": result["run_id"]
            }
        )

    return result


# ==================================================
# 8. PDF AUTHORIZATION REVIEW
# ==================================================

@app.post("/api/v1/reviews/pdf")
def review_pdf(
    file: UploadFile = File(...)
):

    filename = file.filename or ""

    if not filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    try:

        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)

        if size == 0:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        if size > MAX_UPLOAD_SIZE:

            raise HTTPException(
                status_code=413,
                detail="PDF exceeds 10 MB limit."
            )

        header = file.file.read(5)
        file.file.seek(0)

        if header != b"%PDF-":

            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        with TemporaryDirectory() as directory:

            # Use a controlled filename rather
            # than trusting the uploaded filename.

            path = Path(directory) / "authorization.pdf"

            with path.open("wb") as destination:

                shutil.copyfileobj(
                    file.file,
                    destination
                )

            return execute_review(
                file_path=path
            )

    finally:

        file.file.close()


# ==================================================
# 9. JSON AUTHORIZATION REVIEW
# ==================================================

@app.post("/api/v1/reviews/json")
def review_json(
    authorization: AuthorizationRequest
):

    return execute_review(
        authorization=authorization.model_dump(
            mode="json"
        )
    )


# ==================================================
# 10. REVIEW HISTORY
# ==================================================

@app.get("/api/v1/reviews")
def reviews(
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    )
):

    records = list_reviews(limit)

    return {
        "total": len(records),
        "reviews": records
    }


@app.get("/api/v1/reviews/{run_id}")
def review_details(run_id: str):

    result = get_review(run_id)

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Review not found."
        )

    return result


# ==================================================
# 11. HUMAN REVIEWER ACTIONS
# ==================================================

@app.post("/api/v1/reviews/{run_id}/actions")
def reviewer_action(
    run_id: str,
    action: ReviewerActionRequest
):

    if get_review(run_id) is None:

        raise HTTPException(
            status_code=404,
            detail="Review not found."
        )

    try:

        return record_reviewer_action(
            run_id=run_id,
            reviewer=action.reviewer,
            disposition=action.disposition,
            notes=action.notes
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# ==================================================
# 12. SYNTHETIC DEMONSTRATION CASES
# ==================================================

@app.get("/api/v1/demo/cases")
def demo_cases():

    path = (
        ROOT / "data" / "cases"
        / "authorization_cases.json"
    )

    cases = json.loads(
        path.read_text(encoding="utf-8")
    )

    return {
        "total": len(cases),
        "cases": cases
    }


@app.post("/api/v1/demo/cases/{case_id}/review")
def review_demo_case(case_id: str):

    path = (
        ROOT / "data" / "cases"
        / "authorization_cases.json"
    )

    cases = json.loads(
        path.read_text(encoding="utf-8")
    )

    case = next(
        (
            item for item in cases
            if item["case_id"] == case_id
        ),
        None
    )

    if case is None:

        raise HTTPException(
            status_code=404,
            detail="Demonstration case not found."
        )

    document_path = ROOT / case["document_path"]

    return execute_review(
        file_path=document_path
    )
