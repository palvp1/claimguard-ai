import os
import json

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv(
    "CLAIMGUARD_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="ClaimGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 20px;
}

[data-testid="stMetricValue"] {
    font-weight: 700;
    color: #0F766E;
}

[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}

.hero {
    background: linear-gradient(
        110deg, #134E4A, #0F766E
    );
    padding: 28px;
    border-radius: 14px;
    color: white;
    margin-bottom: 24px;
}

.hero h1 {
    color: white;
    margin: 0;
    font-size: 32px;
}

.hero p {
    color: #CCFBF1;
    margin: 8px 0 0 0;
}

.section-label {
    color: #64748B;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 1.5px;
}

.stButton > button {
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# 2. API CLIENT
# ==================================================

def api_request(
    method,
    endpoint,
    timeout=180,
    **kwargs
):

    try:

        response = httpx.request(
            method,
            f"{API_URL}{endpoint}",
            timeout=timeout,
            **kwargs
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPStatusError as error:

        try:
            detail = error.response.json()
        except Exception:
            detail = error.response.text

        st.error(
            f"API error "
            f"({error.response.status_code}): "
            f"{detail}"
        )

    except httpx.RequestError:

        st.error(
            "Cannot connect to the ClaimGuard API. "
            "Make sure FastAPI is running."
        )

    return None


def get_api(endpoint):
    return api_request(
        "GET",
        endpoint,
        timeout=15
    )


def format_label(value):

    if value is None:
        return "Not available"

    return str(value).replace("_", " ").title()


def display_hero(title, subtitle):

    # Only use trusted static strings here.

    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# 3. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.title("🛡️ ClaimGuard AI")

    st.caption(
        "HEALTHCARE INSURANCE INTELLIGENCE"
    )

    st.divider()

    health = get_api("/health")

    if health:
        st.success("API connected")
    else:
        st.warning("API unavailable")

    page = st.radio(
        "WORKSPACE",
        [
            "Overview",
            "New Authorization",
            "Review Workspace",
            "Policy Explorer",
            "System Information"
        ]
    )

    st.divider()

    st.caption("AI ENGINE")

    st.write("GPT-4.1 mini")
    st.write("LangGraph")
    st.write("ChromaDB")
    st.write("FastAPI + SQLite")

    st.divider()

    st.caption(
        "Synthetic data demonstration · v1.0"
    )

    st.caption(
        "Human review is mandatory. "
        "No autonomous coverage decisions."
    )


# ==================================================
# 4. OVERVIEW DASHBOARD
# ==================================================

if page == "Overview":

    display_hero(
        "Authorization Operations",
        "AI-assisted documentation review, "
        "eligibility verification and policy intelligence"
    )

    stats = get_api("/api/v1/dashboard")

    if stats is None:
        st.stop()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Reviews",
        stats["total_reviews"]
    )

    c2.metric(
        "Requires Attention",
        stats["requires_attention"]
    )

    c3.metric(
        "Ready for Review",
        stats["ready_for_review"]
    )

    c4.metric(
        "Documentation Completeness",
        f"{stats['average_completeness']:.1f}%"
    )

    st.write("")

    c1, c2, c3, c4 = st.columns(4)

    synthesis_count = (
        stats["llm_reviews"]
        + stats["fallback_reviews"]
    )

    llm_rate = (
        stats["llm_reviews"]
        / synthesis_count * 100
        if synthesis_count else 0
    )

    c1.metric(
        "LLM Synthesis Rate",
        f"{llm_rate:.1f}%"
    )

    c2.metric(
        "Inactive Coverage",
        stats["inactive_coverage"]
    )

    c3.metric(
        "Awaiting Human Review",
        stats["awaiting_human_review"]
    )

    c4.metric(
        "Administrative Reviews Closed",
        stats["completed_reviews"]
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Review Classification")

        chart_data = pd.DataFrame({
            "Status": [
                "Requires Attention",
                "Ready for Review"
            ],
            "Cases": [
                stats["requires_attention"],
                stats["ready_for_review"]
            ]
        })

        fig = px.pie(
            chart_data,
            names="Status",
            values="Cases",
            hole=0.68,
            color="Status",
            color_discrete_map={
                "Requires Attention": "#D97706",
                "Ready for Review": "#0F766E"
            }
        )

        fig.update_traces(
            textinfo="percent+value"
        )

        fig.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=20, b=20),
            legend=dict(
                orientation="h",
                y=-0.1
            ),
            paper_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        st.subheader("AI Synthesis Performance")

        performance = pd.DataFrame({
            "Method": [
                "Live LLM",
                "Deterministic Fallback"
            ],
            "Reviews": [
                stats["llm_reviews"],
                stats["fallback_reviews"]
            ]
        })

        fig = px.bar(
            performance,
            x="Method",
            y="Reviews",
            color="Method",
            color_discrete_sequence=[
                "#0F766E",
                "#94A3B8"
            ],
            text="Reviews"
        )

        fig.update_layout(
            height=340,
            showlegend=False,
            margin=dict(l=10, r=10, t=20, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.divider()

    st.subheader("Recent Authorization Reviews")

    records = get_api(
        "/api/v1/reviews?limit=100"
    )

    if records and records["reviews"]:

        df = pd.DataFrame(
            records["reviews"]
        )

        columns = [
            "case_id",
            "service",
            "eligibility_status",
            "review_status",
            "completeness",
            "generation_method",
            "workflow_status"
        ]

        st.dataframe(
            df[columns],
            hide_index=True,
            use_container_width=True,
            column_config={
                "case_id": "Authorization ID",
                "service": "Requested Service",
                "eligibility_status": "Eligibility",
                "review_status": "AI Findings",
                "completeness":
                    st.column_config.ProgressColumn(
                        "Completeness",
                        min_value=0,
                        max_value=100,
                        format="%.0f%%"
                    ),
                "generation_method": "AI Method",
                "workflow_status": "Review Status"
            }
        )

    st.info(
        "All records and insurance policies are "
        "fictional. Review classifications are "
        "administrative findings, not coverage decisions."
    )


# ==================================================
# 5. REUSABLE REVIEW RESULT
# ==================================================

def render_review(result):

    authorization = result.get(
        "authorization", {}
    )

    eligibility = result.get(
        "eligibility", {}
    )

    policy = result.get("policy", {})

    compliance = result.get(
        "compliance", {}
    )

    review = result.get("review", {})

    if result.get("error"):

        st.error(
            "This review encountered a processing error."
        )

        st.write(result["error"])

        return

    st.subheader(
        authorization.get(
            "case_id", "Authorization Review"
        )
    )

    st.caption(
        authorization.get("service", "")
    )

    if compliance.get(
        "review_status"
    ) == "REQUIRES_ATTENTION":

        st.warning(
            "Requires Attention — "
            "administrative discrepancies identified."
        )

    else:

        st.success(
            "Documentation checks complete — "
            "human review remains mandatory."
        )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Eligibility",
        eligibility.get("status", "Unknown")
    )

    completeness = compliance.get(
        "documentation_completeness"
    )

    c2.metric(
        "Completeness",
        f"{completeness:.0f}%"
        if completeness is not None
        else "N/A"
    )

    c3.metric(
        "Findings",
        compliance.get("finding_count", 0)
    )

    c4.metric(
        "Policy",
        policy.get("policy_id") or "Unresolved"
    )

    tabs = st.tabs([
        "AI Review",
        "Documentation",
        "Eligibility",
        "Policy Evidence",
        "Audit Timeline",
        "Raw JSON"
    ])

    with tabs[0]:

        st.subheader("AI Executive Summary")

        st.write(
            review.get(
                "executive_summary",
                "No summary available."
            )
        )

        st.caption(
            "Generation method: "
            + format_label(
                review.get("generation_method")
            )
        )

        st.subheader("Verified Findings")

        findings = compliance.get(
            "findings", []
        )

        if not findings:

            st.success(
                "No administrative discrepancies "
                "identified by the implemented checks."
            )

        for finding in findings:

            message = (
                f"{format_label(finding['type'])}: "
                f"{finding['description']}"
            )

            if finding["severity"] == "HIGH":
                st.error(message)
            else:
                st.warning(message)

            st.caption(
                f"Source: {finding.get('source')} "
                f"| {finding.get('section', '')}"
            )

        st.subheader("Recommended Next Steps")

        for step in review.get(
            "recommended_next_steps", []
        ):
            st.write("•", step)

        st.info(
            "Final administrative disposition "
            "must be recorded by a human reviewer."
        )

    with tabs[1]:

        st.subheader("Documentation Checklist")

        submitted = set(
            compliance.get(
                "submitted_documents", []
            )
        )

        required = compliance.get(
            "required_documents", []
        )

        for document in required:

            if document in submitted:

                st.success(
                    "✓ " + format_label(document)
                )

            else:

                st.warning(
                    "Missing: "
                    + format_label(document)
                )

        st.subheader("Extracted Authorization")

        st.json(authorization)

    with tabs[2]:

        st.subheader("Member Coverage Verification")

        st.write(
            eligibility.get("reason", "")
        )

        st.json(eligibility)

    with tabs[3]:

        st.subheader("Retrieved Policy Evidence")

        st.caption(
            "Source documents retrieved from "
            "the fictional policy knowledge base."
        )

        for reference in review.get(
            "evidence_references", []
        ):

            evidence = review.get(
                "evidence", {}
            ).get(reference, {})

            source = evidence.get(
                "source", "Unknown"
            )

            with st.expander(
                f"{reference} — {source}"
            ):

                st.caption(
                    evidence.get("section", "")
                )

                content = evidence.get("content")

                if isinstance(content, dict):
                    st.json(content)
                else:
                    st.write(content)

        st.subheader("All Retrieved Policy Sections")

        for evidence in policy.get(
            "evidence", []
        ):

            with st.expander(
                f"{evidence['policy_id']} | "
                f"{evidence['section']}"
            ):

                st.caption(
                    f"Source: {evidence['source']} "
                    f"| Distance: {evidence['distance']}"
                )

                st.write(evidence["content"])

    with tabs[4]:

        st.subheader("Workflow Audit Trail")

        for event in result.get(
            "audit_events", []
        ):

            with st.container(border=True):

                st.write(
                    "**"
                    + format_label(event["agent"])
                    + "**"
                )

                st.caption(
                    f"{event['timestamp']} | "
                    f"{event['status']}"
                )

                st.write(event["message"])

        st.subheader("Reviewer Action History")

        actions = result.get(
            "reviewer_actions", []
        )

        if actions:
            st.dataframe(
                pd.DataFrame(actions),
                hide_index=True,
                use_container_width=True
            )
        else:
            st.caption(
                "No reviewer actions recorded."
            )

    with tabs[5]:

        st.json(result)

    st.download_button(
        "Download Review Report",
        data=json.dumps(
            result,
            indent=2,
            default=str
        ),
        file_name=(
            authorization.get(
                "case_id", "review"
            ) + "_report.json"
        ),
        mime="application/json",
        key=f"download_{result['run_id']}"
    )


# ==================================================
# 6. NEW AUTHORIZATION
# ==================================================

if page == "New Authorization":

    display_hero(
        "New Authorization",
        "Submit a synthetic authorization for "
        "AI-assisted administrative review"
    )

    mode = st.radio(
        "Input method",
        [
            "Synthetic Demo Case",
            "Upload PDF",
            "Structured JSON"
        ],
        horizontal=True
    )

    result = None

    if mode == "Synthetic Demo Case":

        response = get_api(
            "/api/v1/demo/cases"
        )

        if response:

            cases = response["cases"]

            options = {
                (
                    f"{case['case_id']} — "
                    f"{case['service']}"
                ): case
                for case in cases
            }

            selected = st.selectbox(
                "Select Authorization",
                list(options)
            )

            case = options[selected]

            with st.expander(
                "View submitted case"
            ):
                st.json(case)

            if st.button(
                "Run AI Authorization Review",
                type="primary"
            ):

                with st.spinner(
                    "Executing LangGraph AI workflow..."
                ):

                    result = api_request(
                        "POST",
                        "/api/v1/demo/cases/"
                        + case["case_id"]
                        + "/review"
                    )

    elif mode == "Upload PDF":

        st.warning(
            "Upload fictional demonstration "
            "documents only. Do not upload "
            "real patient information."
        )

        uploaded = st.file_uploader(
            "Authorization PDF",
            type=["pdf"]
        )

        confirmed = st.checkbox(
            "I confirm this document contains "
            "only synthetic information."
        )

        if st.button(
            "Analyze PDF",
            type="primary",
            disabled=not uploaded or not confirmed
        ):

            with st.spinner(
                "Extracting and reviewing document..."
            ):

                result = api_request(
                    "POST",
                    "/api/v1/reviews/pdf",
                    files={
                        "file": (
                            uploaded.name,
                            uploaded.getvalue(),
                            "application/pdf"
                        )
                    }
                )

    else:

        example = {
            "case_id": "DEMO-JSON-001",
            "member_id": "MEM-00355",
            "provider_id": "PROV-021",
            "service": "Chest CT",
            "procedure_code": "71250",
            "service_date": "2026-11-28",
            "submitted_documents": [
                "provider_order",
                "clinical_notes",
                "diagnosis_documentation",
                "imaging_justification"
            ]
        }

        raw_json = st.text_area(
            "Synthetic Authorization JSON",
            value=json.dumps(example, indent=2),
            height=350
        )

        if st.button(
            "Analyze JSON",
            type="primary"
        ):

            try:

                payload = json.loads(raw_json)

                with st.spinner(
                    "Executing AI review..."
                ):

                    result = api_request(
                        "POST",
                        "/api/v1/reviews/json",
                        json=payload
                    )

            except json.JSONDecodeError:

                st.error("Invalid JSON format.")

    if result:

        st.session_state["latest_review"] = result

    if st.session_state.get("latest_review"):

        st.divider()

        st.caption("Most recently processed review")

        render_review(
            st.session_state["latest_review"]
        )


# ==================================================
# 7. REVIEW WORKSPACE
# ==================================================

if page == "Review Workspace":

    display_hero(
        "Human Review Workspace",
        "Inspect AI findings, verify evidence "
        "and record administrative dispositions"
    )

    response = get_api(
        "/api/v1/reviews?limit=1000"
    )

    if not response or not response["reviews"]:

        st.info("No saved reviews available.")
        st.stop()

    records = response["reviews"]

    filter_status = st.selectbox(
        "Filter review classification",
        [
            "All",
            "REQUIRES_ATTENTION",
            "READY_FOR_HUMAN_REVIEW"
        ]
    )

    if filter_status != "All":

        records = [
            record for record in records
            if record["review_status"]
            == filter_status
        ]

    if not records:

        st.info("No matching reviews.")
        st.stop()

    options = {
        (
            f"{record['case_id']} | "
            f"{record['service']} | "
            f"{record['run_id'][:8]}"
        ): record["run_id"]
        for record in records
    }

    selected = st.selectbox(
        "Select Saved Review",
        list(options)
    )

    run_id = options[selected]

    result = get_api(
        f"/api/v1/reviews/{run_id}"
    )

    if result:

        render_review(result)

        st.divider()

        st.subheader(
            "Human Reviewer Disposition"
        )

        current_status = result.get(
            "workflow_status"
        )

        st.write(
            "Current status:",
            format_label(current_status)
        )

        if current_status in [
            "ADMINISTRATIVE_REVIEW_COMPLETE",
            "PROCESSING_ERROR"
        ]:

            st.info(
                "Reviewer actions are unavailable "
                "for this workflow status."
            )

        else:

            with st.form(
                f"reviewer_form_{run_id}"
            ):

                reviewer = st.text_input(
                    "Reviewer Name",
                    max_chars=100
                )

                disposition = st.selectbox(
                    "Administrative Action",
                    [
                        "REQUEST_ADDITIONAL_INFORMATION",
                        "ESCALATE_FOR_REVIEW",
                        "ADMINISTRATIVE_REVIEW_COMPLETE"
                    ],
                    format_func=format_label
                )

                notes = st.text_area(
                    "Reviewer Notes",
                    max_chars=2000
                )

                submitted = st.form_submit_button(
                    "Record Reviewer Action",
                    type="primary"
                )

                if submitted:

                    if (
                        not reviewer.strip()
                        or not notes.strip()
                    ):

                        st.error(
                            "Reviewer name and "
                            "notes are required."
                        )

                    else:

                        updated = api_request(
                            "POST",
                            f"/api/v1/reviews/"
                            f"{run_id}/actions",
                            json={
                                "reviewer": reviewer,
                                "disposition": disposition,
                                "notes": notes
                            }
                        )

                        if updated:

                            st.success(
                                "Reviewer action recorded."
                            )

                            st.rerun()


# ==================================================
# 8. POLICY EXPLORER
# ==================================================

if page == "Policy Explorer":

    display_hero(
        "Insurance Policy Explorer",
        "Explore the fictional diagnostic imaging "
        "policy knowledge base"
    )

    response = get_api("/api/v1/policies")

    if response:

        policies = response["policies"]

        st.metric(
            "Indexed Insurance Policies",
            len(policies)
        )

        search = st.text_input(
            "Search by policy, service or procedure code"
        )

        for policy in policies:

            searchable = (
                f"{policy['policy_id']} "
                f"{policy['service']} "
                f"{policy['procedure_code']}"
            ).lower()

            if search.lower() not in searchable:
                continue

            with st.expander(
                f"{policy['policy_id']} — "
                f"{policy['service']}"
            ):

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Procedure Code",
                    policy["procedure_code"]
                )

                c2.metric(
                    "Version",
                    policy["version"]
                )

                c3.metric(
                    "Required Documents",
                    len(
                        policy["required_documents"]
                    )
                )

                st.caption(
                    "Effective date: "
                    + policy["effective_date"]
                )

                for document in policy[
                    "required_documents"
                ]:

                    st.write(
                        "•", format_label(document)
                    )

                st.info(
                    "Fictional demonstration policy. "
                    "Not a real coverage guideline."
                )


# ==================================================
# 9. SYSTEM INFORMATION
# ==================================================

if page == "System Information":

    display_hero(
        "System Architecture",
        "AI engineering, orchestration "
        "and responsible review controls"
    )

    architecture = """
    digraph {
        rankdir=TB;
        node [shape=box, style="rounded,filled",
              fillcolor="#F0FDFA",
              color="#0F766E"];

        "Streamlit" -> "FastAPI";
        "FastAPI" -> "LangGraph";
        "LangGraph" -> "Document Intelligence";
        "Document Intelligence" -> "Eligibility";
        "Eligibility" -> "Policy Retrieval";
        "Policy Retrieval" -> "Compliance";
        "Compliance" -> "Conditional Router";
        "Conditional Router" -> "Review Synthesis";
        "Review Synthesis" -> "Human Review";
        "Human Review" -> "Audit Database";

        "Document Intelligence" -> "OpenAI";
        "Policy Retrieval" -> "ChromaDB";
        "Eligibility" -> "SQLite";
    }
    """

    st.graphviz_chart(architecture)

    st.subheader("Technology Stack")

    stack = pd.DataFrame([
        ["LLM", "GPT-4.1 mini"],
        ["Embeddings", "text-embedding-3-small"],
        ["Orchestration", "LangGraph"],
        ["RAG", "LangChain + ChromaDB"],
        ["Document Processing", "PyMuPDF"],
        ["Structured Validation", "Pydantic"],
        ["Backend", "FastAPI"],
        ["Database", "SQLite"],
        ["Frontend", "Streamlit"],
        ["Visualization", "Plotly"]
    ], columns=["Layer", "Technology"])

    st.dataframe(
        stack,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Responsible AI Controls")

    st.write(
        "• Deterministic eligibility and compliance checks"
    )
    st.write("• Evidence reference validation")
    st.write("• Deterministic synthesis fallback")
    st.write("• Mandatory human review")
    st.write("• Persistent audit events")
    st.write("• Synthetic information only")

    st.warning(
        "Educational prototype. Not production-ready, "
        "not a clinical decision system and not "
        "a HIPAA compliance certification."
    )


st.divider()

st.caption(
    "ClaimGuard AI v1.0 | "
    "Agentic AI Healthcare Insurance Intelligence | "
    "Synthetic Data Demonstration"
)
