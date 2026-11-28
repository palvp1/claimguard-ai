from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.rag.policy_index import get_vector_store


# ==================================================
# 1. SEMANTIC POLICY RETRIEVAL
# ==================================================

def retrieve_policy_evidence(
    query,
    top_k=5,
    policy_id=None,
    store=None
):

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be positive.")

    if store is None:
        store = get_vector_store()

    filters = (
        {"policy_id": policy_id}
        if policy_id
        else None
    )

    results = store.similarity_search_with_score(
        query=query,
        k=top_k,
        filter=filters
    )

    evidence = []

    for rank, (document, distance) in enumerate(
        results,
        start=1
    ):

        evidence.append({
            "rank": rank,
            "policy_id":
                document.metadata["policy_id"],
            "service":
                document.metadata["service"],
            "procedure_code":
                document.metadata["procedure_code"],
            "section":
                document.metadata["section"],
            "source":
                document.metadata["source"],
            "distance": round(float(distance), 4),
            "content": document.page_content
        })

    return evidence


# ==================================================
# 2. RETRIEVAL DEMONSTRATION
# ==================================================

if __name__ == "__main__":

    queries = [
        "Lumbar spine MRI documentation requirements",
        "Brain MRI prior authorization policy",
        "Chest CT required supporting documents"
    ]

    store = get_vector_store()

    print("\n" + "=" * 60)
    print("CLAIMGUARD AI - SEMANTIC POLICY RETRIEVAL")
    print("=" * 60)

    all_results = []

    for query in queries:

        print(f"\nQUERY: {query}")
        print("-" * 60)

        evidence = retrieve_policy_evidence(
            query=query,
            top_k=3,
            store=store
        )

        for item in evidence:

            print(
                f"Rank {item['rank']} | "
                f"{item['policy_id']} | "
                f"{item['service']}"
            )

            print(f"Section: {item['section']}")
            print(f"Source: {item['source']}")
            print(f"Distance: {item['distance']}")
            print()

        all_results.append({
            "query": query,
            "evidence": evidence
        })

    report_dir = ROOT / "reports"

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        report_dir / "retrieval_demo.json"
    )

    output_path.write_text(
        json.dumps(all_results, indent=2),
        encoding="utf-8"
    )

    print("=" * 60)
    print("SEMANTIC RETRIEVAL COMPLETED")
    print(f"Report saved: {output_path}")
    print("=" * 60)
