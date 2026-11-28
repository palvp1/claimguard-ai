from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import json

ROOT = Path(__file__).resolve().parents[2]

DB_PATH = ROOT / "data" / "review_management.db"

ALLOWED_DISPOSITIONS = {
    "REQUEST_ADDITIONAL_INFORMATION",
    "ESCALATE_FOR_REVIEW",
    "ADMINISTRATIVE_REVIEW_COMPLETE"
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


# ==================================================
# 1. DATABASE INITIALIZATION
# ==================================================

def initialize_database():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with sqlite3.connect(DB_PATH) as connection:

        connection.executescript("""
            CREATE TABLE IF NOT EXISTS reviews (
                run_id TEXT PRIMARY KEY,
                case_id TEXT,
                service TEXT,
                eligibility_status TEXT,
                review_status TEXT,
                workflow_status TEXT NOT NULL,
                finding_count INTEGER,
                completeness REAL,
                generation_method TEXT,
                processing_time REAL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                result_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                agent TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT NOT NULL,
                FOREIGN KEY (run_id)
                    REFERENCES reviews(run_id)
            );

            CREATE TABLE IF NOT EXISTS reviewer_actions (
                action_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                disposition TEXT NOT NULL,
                notes TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (run_id)
                    REFERENCES reviews(run_id)
            );

            CREATE INDEX IF NOT EXISTS idx_review_case
            ON reviews(case_id);

            CREATE INDEX IF NOT EXISTS idx_audit_run
            ON audit_events(run_id);

            CREATE INDEX IF NOT EXISTS idx_action_run
            ON reviewer_actions(run_id);
        """)


# ==================================================
# 2. SAVE WORKFLOW RESULTS
# ==================================================

def save_review(result):

    initialize_database()

    authorization = result.get("authorization", {})
    eligibility = result.get("eligibility", {})
    compliance = result.get("compliance", {})
    review = result.get("review", {})

    now = utc_now()

    with sqlite3.connect(DB_PATH) as connection:

        cursor = connection.execute("""
            INSERT INTO reviews (
                run_id,
                case_id,
                service,
                eligibility_status,
                review_status,
                workflow_status,
                finding_count,
                completeness,
                generation_method,
                processing_time,
                created_at,
                updated_at,
                result_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO NOTHING
        """, (
            result["run_id"],
            authorization.get("case_id"),
            authorization.get("service"),
            eligibility.get("status"),
            compliance.get("review_status"),
            result["workflow_status"],
            compliance.get("finding_count"),
            compliance.get("documentation_completeness"),
            review.get("generation_method"),
            result.get("processing_time_seconds"),
            now,
            now,
            json.dumps(result, default=str)
        ))

        if cursor.rowcount == 0:
            return result["run_id"]

        for event in result.get("audit_events", []):

            connection.execute("""
                INSERT INTO audit_events (
                    run_id,
                    timestamp,
                    agent,
                    status,
                    message
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                result["run_id"],
                event["timestamp"],
                event["agent"],
                event["status"],
                event["message"]
            ))

    return result["run_id"]


# ==================================================
# 3. LIST SAVED REVIEWS
# ==================================================

def list_reviews(limit=100):

    initialize_database()

    limit = max(1, min(int(limit), 1000))

    with sqlite3.connect(DB_PATH) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT
                run_id,
                case_id,
                service,
                eligibility_status,
                review_status,
                workflow_status,
                finding_count,
                completeness,
                generation_method,
                processing_time,
                created_at,
                updated_at
            FROM reviews
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]


# ==================================================
# 4. RETRIEVE COMPLETE REVIEW
# ==================================================

def get_review(run_id):

    initialize_database()

    with sqlite3.connect(DB_PATH) as connection:

        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT *
            FROM reviews
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        if row is None:
            return None

        result = json.loads(row["result_json"])

        result["workflow_status"] = (
            row["workflow_status"]
        )

        events = connection.execute("""
            SELECT timestamp, agent, status, message
            FROM audit_events
            WHERE run_id = ?
            ORDER BY event_id
        """, (run_id,)).fetchall()

        actions = connection.execute("""
            SELECT reviewer, disposition,
                   notes, timestamp
            FROM reviewer_actions
            WHERE run_id = ?
            ORDER BY action_id
        """, (run_id,)).fetchall()

    result["audit_events"] = [
        dict(event) for event in events
    ]

    result["reviewer_actions"] = [
        dict(action) for action in actions
    ]

    return result


# ==================================================
# 5. HUMAN REVIEWER ACTIONS
# ==================================================

def record_reviewer_action(
    run_id,
    reviewer,
    disposition,
    notes=""
):

    initialize_database()

    reviewer = reviewer.strip()
    notes = notes.strip()

    if not reviewer:
        raise ValueError(
            "Reviewer name is required."
        )

    if disposition not in ALLOWED_DISPOSITIONS:
        raise ValueError(
            "Unsupported reviewer disposition."
        )

    if not notes:
        raise ValueError(
            "Reviewer notes are required."
        )

    now = utc_now()

    with sqlite3.connect(DB_PATH) as connection:

        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute("""
            SELECT workflow_status
            FROM reviews
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        if existing is None:
            raise ValueError("Review not found.")

        if existing[0] == "PROCESSING_ERROR":
            raise ValueError(
                "Failed reviews require investigation."
            )

        if existing[0] == "ADMINISTRATIVE_REVIEW_COMPLETE":
            raise ValueError(
                "Administrative review is already closed."
            )

        connection.execute("""
            INSERT INTO reviewer_actions (
                run_id,
                reviewer,
                disposition,
                notes,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            run_id,
            reviewer,
            disposition,
            notes,
            now
        ))

        connection.execute("""
            UPDATE reviews
            SET workflow_status = ?,
                updated_at = ?
            WHERE run_id = ?
        """, (
            disposition,
            now,
            run_id
        ))

        connection.execute("""
            INSERT INTO audit_events (
                run_id,
                timestamp,
                agent,
                status,
                message
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            run_id,
            now,
            "human_reviewer",
            disposition,
            f"Administrative action recorded by {reviewer}."
        ))

    return get_review(run_id)


# ==================================================
# 6. DASHBOARD STATISTICS
# ==================================================

def get_dashboard_stats():

    initialize_database()

    with sqlite3.connect(DB_PATH) as connection:

        connection.row_factory = sqlite3.Row

        row = connection.execute("""
            SELECT
                COUNT(*) AS total_reviews,

                SUM(
                    CASE WHEN review_status =
                    'REQUIRES_ATTENTION'
                    THEN 1 ELSE 0 END
                ) AS requires_attention,

                SUM(
                    CASE WHEN review_status =
                    'READY_FOR_HUMAN_REVIEW'
                    THEN 1 ELSE 0 END
                ) AS ready_for_review,

                SUM(
                    CASE WHEN eligibility_status =
                    'INACTIVE'
                    THEN 1 ELSE 0 END
                ) AS inactive_coverage,

                SUM(
                    CASE WHEN workflow_status =
                    'AWAITING_HUMAN_REVIEW'
                    THEN 1 ELSE 0 END
                ) AS awaiting_human_review,

                SUM(
                    CASE WHEN generation_method = 'LLM'
                    THEN 1 ELSE 0 END
                ) AS llm_reviews,

                SUM(
                    CASE WHEN generation_method =
                    'DETERMINISTIC_FALLBACK'
                    THEN 1 ELSE 0 END
                ) AS fallback_reviews,

                SUM(
                    CASE WHEN workflow_status =
                    'ADMINISTRATIVE_REVIEW_COMPLETE'
                    THEN 1 ELSE 0 END
                ) AS completed_reviews,

                AVG(completeness)
                    AS average_completeness,

                AVG(processing_time)
                    AS average_processing_time

            FROM reviews
        """).fetchone()

    return {
        key: round(value, 2)
        if isinstance(value, float)
        else value if value is not None else 0
        for key, value in dict(row).items()
    }


# ==================================================
# 7. DATABASE DEMONSTRATION
# ==================================================

if __name__ == "__main__":

    initialize_database()

    print("=" * 65)
    print("CLAIMGUARD AI - REVIEW MANAGEMENT")
    print("=" * 65)

    print("Database initialized:")
    print(DB_PATH)

    print("\nDashboard statistics:")
    print(
        json.dumps(
            get_dashboard_stats(),
            indent=2
        )
    )

    print("\nREVIEW DATABASE READY")
