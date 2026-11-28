from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.review_agent import generate_review

report_path = ROOT / "reports" / "workflow_demo.json"

results = json.loads(
    report_path.read_text(encoding="utf-8")
)

print("=" * 65)
print("CLAIMGUARD AI - SYNTHESIS VERIFICATION")
print("=" * 65)

successful = 0
fallbacks = 0
total_input_tokens = 0
total_output_tokens = 0

for result in results:

    case_id = result["authorization"]["case_id"]

    print(f"\nCase: {case_id}")
    print("-" * 65)

    review = generate_review(
        result["authorization"],
        result["eligibility"],
        result["policy"],
        result["compliance"]
    )

    result["review"] = review

    method = review["generation_method"]

    if method == "LLM":
        successful += 1
    else:
        fallbacks += 1

    total_input_tokens += review.get(
        "input_tokens", 0
    )

    total_output_tokens += review.get(
        "output_tokens", 0
    )

    print("Generation method:", method)

    print(
        "Review status:",
        review["review_status"]
    )

    print(
        "Evidence references:",
        review["evidence_references"]
    )

    print(
        "Human review required:",
        review["human_review_required"]
    )

    print(
        "Synthesis attempts:",
        review.get("synthesis_attempts", "N/A")
    )

    print(
        "Summary:",
        review["executive_summary"]
    )

output_path = (
    ROOT / "reports" / "synthesis_verification.json"
)

output_path.write_text(
    json.dumps(results, indent=2),
    encoding="utf-8"
)

print("\n" + "=" * 65)
print("SYNTHESIS VERIFICATION COMPLETED")
print("=" * 65)

print("Cases evaluated:", len(results))
print("Successful LLM reviews:", successful)
print("Deterministic fallbacks:", fallbacks)

print(
    f"LLM success rate: "
    f"{successful / len(results) * 100:.2f}%"
)

print("Input tokens:", total_input_tokens)
print("Output tokens:", total_output_tokens)
print("Report saved:", output_path)
print("=" * 65)
