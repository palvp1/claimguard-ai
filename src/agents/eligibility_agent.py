from pathlib import Path
from datetime import date
import sqlite3
import json

ROOT = Path(__file__).resolve().parents[2]

DB_PATH = (
    ROOT / "data" / "members" / "insurance.db"
)


def verify_eligibility(member_id, service_date):

    result = {
        "member_id": member_id,
        "status": "UNVERIFIED",
        "eligible": False,
        "plan_type": None,
        "coverage_start": None,
        "coverage_end": None,
        "reason": None,
        "source": "insurance.db:members"
    }

    if not member_id or not service_date:

        result["reason"] = (
            "Member ID or service date is missing."
        )

        return result

    if isinstance(service_date, str):

        try:
            service_date = date.fromisoformat(
                service_date
            )
        except ValueError:
            result["reason"] = "Invalid service date."
            return result

    if not DB_PATH.exists():

        raise FileNotFoundError(
            f"Insurance database not found: {DB_PATH}"
        )

    with sqlite3.connect(DB_PATH) as connection:

        connection.row_factory = sqlite3.Row

        member = connection.execute(
            """
            SELECT member_id,
                   plan_type,
                   coverage_status,
                   coverage_start,
                   coverage_end
            FROM members
            WHERE member_id = ?
            """,
            (member_id,)
        ).fetchone()

    if member is None:

        result["status"] = "MEMBER_NOT_FOUND"

        result["reason"] = (
            "Member does not exist in the database."
        )

        return result

    coverage_start = date.fromisoformat(
        member["coverage_start"]
    )

    coverage_end = date.fromisoformat(
        member["coverage_end"]
    )

    result.update({
        "plan_type": member["plan_type"],
        "coverage_start": coverage_start.isoformat(),
        "coverage_end": coverage_end.isoformat()
    })

    if (
        member["coverage_status"] == "ACTIVE"
        and coverage_start <= service_date <= coverage_end
    ):

        result["status"] = "ACTIVE"
        result["eligible"] = True

        result["reason"] = (
            "Active coverage verified for service date."
        )

    else:

        result["status"] = "INACTIVE"

        result["reason"] = (
            "Active coverage could not be confirmed "
            "for the requested service date."
        )

    return result


if __name__ == "__main__":

    print("=" * 60)
    print("CLAIMGUARD AI - ELIGIBILITY AGENT")
    print("=" * 60)

    cases = json.loads(
        (
            ROOT / "data" / "cases"
            / "authorization_cases.json"
        ).read_text(encoding="utf-8")
    )

    for case in cases[:5]:

        result = verify_eligibility(
            case["member_id"],
            case["service_date"]
        )

        print(f"\nCase: {case['case_id']}")
        print(json.dumps(result, indent=2))

    print("\nELIGIBILITY VERIFICATION COMPLETED")
