from pathlib import Path
import sys
import json
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.services.review_store import (
    initialize_database,
    save_review,
    get_dashboard_stats
)

initialize_database()

report_path = (
    ROOT / "reports"
    / "synthesis_verification.json"
)

results = json.loads(
    report_path.read_text(encoding="utf-8")
)

print("=" * 65)
print("CLAIMGUARD AI - REVIEW DATABASE SEEDING")
print("=" * 65)

for result in results:

    original_run_id = result["run_id"]

    result["run_id"] = str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"verified-replay:{original_run_id}"
        )
    )

    # Identify this as a component-level replay,
    # not a fresh end-to-end workflow execution.

    result["replayed_from_run_id"] = original_run_id

    result["processing_time_seconds"] = None

    result["audit_events"].append({
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "agent": "synthesis_verification",
        "status": "REPLAYED",
        "message": (
            "Verified synthesis imported from "
            "component-level retest."
        )
    })

    run_id = save_review(result)

    print(
        "Imported:",
        result["authorization"]["case_id"],
        "|",
        result["review"]["generation_method"]
    )

print("\nDASHBOARD STATISTICS")
print("-" * 65)

print(
    json.dumps(
        get_dashboard_stats(),
        indent=2
    )
)

print("\nDATABASE SEEDING COMPLETED")
