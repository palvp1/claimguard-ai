
# ClaimGuard AI

### Agentic AI for Healthcare Prior Authorization Intelligence

ClaimGuard AI is an end-to-end AI engineering portfolio project that assists human reviewers with administrative review of diagnostic imaging prior authorization requests.

The platform combines intelligent document processing, retrieval-augmented generation (RAG), multi-agent orchestration, deterministic validation, structured LLM outputs, and auditable human review.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4.1%20mini-black)
![LangGraph](https://img.shields.io/badge/LangGraph-Agentic%20AI-green)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED)
![Tests](https://img.shields.io/badge/Tests-201%20Passed-brightgreen)
![Evaluation](https://img.shields.io/badge/Synthetic%20Evaluation-50%2F50-brightgreen)

> Research and portfolio demonstration only. All member records, authorization requests, and insurance policies are synthetic. The system does not make autonomous coverage decisions or assess clinical necessity.

---

## 1. Project Overview

Healthcare prior authorization workflows require reviewers to verify member eligibility, examine submitted documentation, identify applicable insurance policies, and detect administrative discrepancies.

Manual review can be repetitive, time-consuming, and difficult to audit consistently.

ClaimGuard AI demonstrates how an agentic AI architecture can assist this process by combining language models with deterministic business rules, policy retrieval, and mandatory human oversight.

### Key Objectives

- Automate administrative document extraction.
- Verify member eligibility using structured databases.
- Retrieve relevant insurance policy evidence.
- Identify missing documentation and procedure-code discrepancies.
- Generate evidence-referenced AI review summaries.
- Maintain transparent and auditable review workflows.
- Preserve human control over final administrative dispositions.

---

## 2. Project Highlights

| Metric | Result |
|---|---:|
| Synthetic member records | 1,000 |
| Synthetic authorization cases | 200 |
| PDF administrative manifests | 200 |
| Fictional insurance policies | 10 |
| Indexed policy chunks | 60 |
| Core evaluation cases passed | 50/50 |
| Live AI evaluation cases passed | 50/50 |
| Automated tests passed | 201/201 |
| Mean AI processing latency | 5.082 seconds |
| Live evaluation LLM fallback rate | 0% |
| Overall statement coverage | 33% |
| Docker services running | 2 |

All evaluation metrics were measured using controlled synthetic data.

---

## 3. System Architecture

```mermaid
flowchart TD
    U[Streamlit User Interface] --> API[FastAPI Backend]

    API --> D[Document Intelligence Agent]

    PDF[PDF Authorization] --> D
    JSON[Structured JSON] --> D

    D --> E[Eligibility Agent]
    E --> DB[(SQLite Member Database)]

    E --> P[Policy Retrieval Agent]
    P --> V[(ChromaDB Vector Database)]

    POL[Fictional Insurance Policies] --> EMB[OpenAI Embeddings]
    EMB --> V

    P --> C[Compliance Agent]

    C --> R{Administrative Findings?}

    R -->|Yes| A[Requires Attention]
    R -->|No| B[Ready for Human Review]

    A --> S[AI Review Synthesis Agent]
    B --> S

    S --> L[GPT-4.1 mini]
    L --> S

    S --> H[Mandatory Human Review]

    H --> T[(Review Database and Audit Trail)]
    T --> U
```

---

## 4. Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Large Language Model | OpenAI GPT-4.1 mini |
| Agent Orchestration | LangGraph |
| LLM Integration | LangChain |
| Retrieval Architecture | Retrieval-Augmented Generation |
| Vector Database | ChromaDB |
| Embedding Model | text-embedding-3-small |
| Document Processing | PyMuPDF |
| Structured Validation | Pydantic |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Database | SQLite |
| Frontend | Streamlit |
| Data Visualization | Plotly |
| Data Processing | Pandas, NumPy |
| Testing | Pytest |
| Coverage Analysis | pytest-cov |
| Containerization | Docker |
| Service Orchestration | Docker Compose |
| Version Control | Git and GitHub |

---

## 5. Multi-Agent Architecture

ClaimGuard AI uses specialized workflow agents coordinated through LangGraph.

### 5.1 Document Intelligence Agent

Responsibilities:

- Extract text from PDF authorization manifests.
- Convert unstructured document text into structured authorization records.
- Generate schema-constrained LLM outputs.
- Validate extracted fields using Pydantic.
- Identify missing authorization fields.
- Record extraction latency and token usage.

Supported authorization fields include:

- Case ID
- Member ID
- Provider ID
- Requested service
- Procedure code
- Service date
- Submitted documentation

### 5.2 Eligibility Agent

Responsibilities:

- Query the SQLite member database.
- Verify member existence.
- Validate coverage against the requested service date.
- Identify active and inactive coverage.
- Return structured eligibility findings.

Eligibility verification uses deterministic database logic rather than relying on LLM predictions.

### 5.3 Policy Retrieval Agent

Responsibilities:

- Resolve the applicable fictional insurance policy.
- Retrieve relevant policy sections from ChromaDB.
- Identify required documentation.
- Validate submitted procedure codes against policy requirements.
- Return traceable policy evidence.

### 5.4 Compliance Agent

Responsibilities:

- Compare submitted documents against policy requirements.
- Detect missing documentation.
- Identify procedure-code discrepancies.
- Incorporate member eligibility findings.
- Calculate documentation completeness.
- Determine administrative review classification.

The compliance agent uses deterministic validation rules.

### 5.5 AI Review Synthesis Agent

Responsibilities:

- Generate an executive review summary.
- Explain verified administrative findings.
- Recommend appropriate next steps.
- Reference supporting evidence.
- Validate generated evidence reference identifiers.
- Use deterministic fallback when AI synthesis cannot be validated.

The LLM does not independently determine coverage eligibility or approve authorization requests.

### 5.6 Human Review

Responsibilities:

- Inspect AI-generated findings.
- Review supporting policy evidence.
- Record administrative disposition.
- Add reviewer notes.
- Maintain reviewer action history.
- Preserve audit events.

Final administrative disposition remains with a human reviewer.

---

## 6. LangGraph Workflow

```mermaid
flowchart LR
    START([Start]) --> DOC[Document Intelligence]
    DOC --> ELIG[Eligibility]
    ELIG --> POLICY[Policy Retrieval]
    POLICY --> COMP[Compliance]

    COMP --> ROUTE{Conditional Router}

    ROUTE -->|Issues Found| ATTENTION[Requires Attention]
    ROUTE -->|No Issues| READY[Ready for Human Review]

    ATTENTION --> REVIEW[Review Synthesis]
    READY --> REVIEW

    REVIEW --> HUMAN[Human Review Required]
    HUMAN --> END([Workflow Complete])
```

The workflow separates AI-assisted extraction and synthesis from deterministic administrative validation.

### Review Classifications

| Classification | Description |
|---|---|
| READY_FOR_HUMAN_REVIEW | No configured administrative discrepancies detected |
| REQUIRES_ATTENTION | One or more administrative discrepancies identified |
| PROCESSING_ERROR | Workflow execution could not be completed |

A documentation-complete authorization is ready for human review, not automatically approved.

---

## 7. Retrieval-Augmented Generation

The RAG pipeline provides relevant policy evidence to the review workflow.

```mermaid
flowchart LR
    A[Insurance Policy Documents] --> B[Section-Based Chunking]
    B --> C[OpenAI Embeddings]
    C --> D[(ChromaDB)]

    E[Authorization Request] --> F[Policy Resolution]
    F --> G[Semantic Retrieval]
    D --> G

    G --> H[Relevant Policy Evidence]
    H --> I[Compliance and Review Synthesis]
```

### Retrieval Features

- Section-based policy chunking.
- Persistent vector storage.
- Policy-specific metadata filtering.
- Semantic similarity retrieval.
- Policy identifier and source tracking.
- Evidence reference validation.

### Policy Knowledge Base

| Policy ID | Imaging Service | Procedure Code |
|---|---|---|
| MRI-001 | Lumbar Spine MRI | 72148 |
| MRI-002 | Brain MRI | 70551 |
| MRI-003 | Knee MRI | 73721 |
| MRI-004 | Cervical Spine MRI | 72141 |
| MRI-005 | Shoulder MRI | 73221 |
| CT-001 | Head CT | 70450 |
| CT-002 | Chest CT | 71250 |
| CT-003 | Abdominal CT | 74150 |
| CT-004 | Pelvic CT | 72192 |
| CT-005 | Sinus CT | 70486 |

All policy requirements are fictional and were created specifically for this demonstration.

---

## 8. Synthetic Dataset

The project includes a reproducible synthetic data generation pipeline.

| Dataset | Records |
|---|---:|
| Members | 1,000 |
| Active members | 864 |
| Inactive members | 136 |
| Authorization requests | 200 |
| PDF administrative manifests | 200 |
| Insurance policies | 10 |
| Indexed policy chunks | 60 |
| Labeled evaluation cases | 50 |

The fixed synthetic service-date reference is November 28, 2026.

### Authorization Scenarios

| Scenario | Total Cases | Evaluation Cases |
|---|---:|---:|
| Documentation Complete | 40 | 10 |
| Missing Documentation | 40 | 10 |
| Inactive Coverage | 40 | 10 |
| Procedure Mismatch | 40 | 10 |
| Multiple Issues | 40 | 10 |
| **Total** | **200** | **50** |

Ground-truth labels are maintained separately from application inputs.

---

## 9. AI Evaluation Framework

ClaimGuard AI includes two evaluation pipelines.

### 9.1 Core Evaluation

The core evaluation validates structured authorization inputs against expected outcomes.

Evaluation dimensions include:

- Member eligibility accuracy.
- Policy resolution accuracy.
- Semantic retrieval performance.
- Missing-document detection.
- Procedure mismatch detection.
- Review classification.
- Mandatory human review.

**Result: 50 out of 50 synthetic cases passed all configured checks.**

Evaluation artifact:

[Core Evaluation Report](reports/core_evaluation.json)

### 9.2 Live End-to-End AI Evaluation

The live evaluation processes PDF authorization manifests through the complete workflow using real OpenAI model calls.

It evaluates document extraction, eligibility, policy retrieval, compliance validation, AI synthesis, and human review requirements.

| Evaluation Metric | Observed Result |
|---|---:|
| Total evaluated cases | 50 |
| Successfully processed cases | 50 |
| Processing errors | 0 |
| All-check case pass rate | 100% |
| Structured extraction exact match | 100% |
| Extraction field accuracy | 100% |
| Eligibility accuracy | 100% |
| Policy resolution accuracy | 100% |
| Missing-document exact match | 100% |
| Missing-document precision | 100% |
| Missing-document recall | 100% |
| Missing-document F1 score | 1.00 |
| Procedure mismatch accuracy | 100% |
| Review classification accuracy | 100% |
| Synthesis status consistency | 100% |
| Live LLM synthesis success | 100% |
| Valid evidence reference IDs | 100% |
| Mandatory human review | 100% |
| Deterministic synthesis fallbacks | 0 |

### Scenario-Level Results

| Scenario | Passed | Pass Rate |
|---|---:|---:|
| Documentation Complete | 10/10 | 100% |
| Missing Documentation | 10/10 | 100% |
| Inactive Coverage | 10/10 | 100% |
| Procedure Mismatch | 10/10 | 100% |
| Multiple Issues | 10/10 | 100% |
| **Overall** | **50/50** | **100%** |

### Performance Metrics

| Metric | Observed Result |
|---|---:|
| Mean processing latency | 5.082 seconds |
| Median processing latency | 4.911 seconds |
| Minimum processing latency | 4.092 seconds |
| Maximum processing latency | 7.982 seconds |
| Total evaluation duration | 254.36 seconds |
| Reported input tokens | 101,191 |
| Reported output tokens | 13,100 |
| LLM synthesis fallback rate | 0% |

### Evaluation Interpretation

These results demonstrate performance on a controlled synthetic benchmark.

They do not establish real-world healthcare accuracy or clinical effectiveness.

The core and live evaluations use the same 50 labeled cases and should not be interpreted as 100 independent evaluation samples.

Evidence-reference validation checks identifier existence rather than semantic entailment.

Reported token totals may exclude embeddings, retries, and failed-call overhead.

---

## 10. Automated Testing

The project includes automated tests covering multiple application layers.

| Test Module | Tests Passed |
|---|---:|
| Schema Validation | 29 |
| Agent Validation | 115 |
| PDF Processing | 21 |
| Workflow Validation | 14 |
| API Validation | 22 |
| **Total** | **201** |

### Test Results

- Passed: 201
- Failed: 0
- Overall measured statement coverage: 33%

Testing includes:

- Pydantic schema validation.
- Eligibility verification.
- Missing-document detection.
- Procedure mismatch validation.
- PDF processing and input limits.
- Deterministic fallback behavior.
- Workflow input validation.
- Audit record verification.
- FastAPI endpoint validation.

Coverage and test independence remain areas for future improvement.

---

## 11. Application Features

### Overview Dashboard

- Total authorization reviews.
- Reviews requiring attention.
- Cases ready for human review.
- Inactive coverage findings.
- Documentation completeness.
- AI generation statistics.
- Review classification visualizations.

### New Authorization

Supports three input methods:

1. Synthetic demonstration cases.
2. PDF document upload.
3. Structured JSON submission.

### Review Workspace

Provides access to:

- AI executive summaries.
- Verified administrative findings.
- Recommended next steps.
- Documentation validation.
- Eligibility information.
- Policy evidence.
- Audit timelines.
- Raw JSON outputs.
- Human reviewer disposition.
- Review report download.

### Policy Explorer

Provides access to the fictional insurance policy knowledge base and documentation requirements.

### System Information

Displays application architecture and technology information.

---

## 12. Application Screenshots


## 12. Application Screenshots

### Overview Dashboard

Centralized authorization review metrics and administrative analytics.

![Overview Dashboard](screenshots/Overview%20Dashboard.png)

### New Authorization

Authorization submission, automated validation, and administrative findings.

![New Authorization](screenshots/New%20Authorization.png)

### Policy Evidence

Retrieved insurance policy sections and traceable supporting evidence.

![Policy Evidence](screenshots/Policy%20Evidence.png)

### Audit Timeline

Transparent multi-agent workflow execution and audit events.

![Audit Timeline](screenshots/Audit%20Timeline.png)

### Human Reviewer Disposition

Human-in-the-loop review, administrative disposition, and reviewer action history.

![Human Reviewer Disposition](screenshots/Human%20Reviewer%20Disposition.png)

---


---

## 13. Example Authorization Review

### Input

```json
{
  "case_id": "AUTH-2026-00002",
  "member_id": "MEM-00926",
  "service": "Lumbar Spine MRI",
  "procedure_code": "72148",
  "service_date": "2026-11-28"
}
```

The above is an abbreviated illustration, not a complete API request.

### Administrative Findings

| Validation | Result |
|---|---|
| Member eligibility | ACTIVE |
| Applicable policy | MRI-001 |
| Documentation completeness | 75% |
| Missing documentation | Clinical notes |
| Findings | 1 |
| Review status | REQUIRES_ATTENTION |
| AI generation method | LLM |
| Human review required | Yes |

### Supporting Evidence

MRI-001 — Section 3: Documentation Requirements.

### Recommended Action

Request the missing clinical notes from the submitting provider and route the authorization to a human reviewer for further evaluation.

---

## 14. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Application health check |
| GET | `/api/v1/dashboard` | Dashboard statistics |
| GET | `/api/v1/policies` | List insurance policies |
| GET | `/api/v1/policies/{policy_id}` | Retrieve policy details |
| GET | `/api/v1/eligibility/{member_id}` | Member eligibility lookup |
| POST | `/api/v1/reviews/pdf` | Submit PDF authorization |
| POST | `/api/v1/reviews/json` | Submit structured authorization |
| GET | `/api/v1/reviews` | List authorization reviews |
| GET | `/api/v1/reviews/{run_id}` | Retrieve review details |
| POST | `/api/v1/reviews/{run_id}/actions` | Record human reviewer action |
| GET | `/api/v1/demo/cases` | List synthetic demo cases |
| POST | `/api/v1/demo/cases/{case_id}/review` | Execute demo review |

Interactive API documentation is provided through FastAPI Swagger UI.

---

## 15. Project Structure

```text
claimguard-ai/
│
├── api/
│   └── main.py
│
├── src/
│   ├── agents/
│   │   ├── document_agent.py
│   │   ├── eligibility_agent.py
│   │   ├── policy_agent.py
│   │   ├── compliance_agent.py
│   │   └── review_agent.py
│   │
│   ├── rag/
│   │   ├── policy_index.py
│   │   └── policy_retriever.py
│   │
│   ├── schemas/
│   │   └── authorization.py
│   │
│   ├── services/
│   │   ├── pdf_processor.py
│   │   └── review_store.py
│   │
│   ├── generate_data.py
│   ├── workflow.py
│   ├── evaluate_core.py
│   ├── evaluate_live.py
│   ├── seed_reviews.py
│   └── verify_synthesis.py
│
├── data/
│   ├── policies/
│   ├── members/
│   ├── cases/
│   └── evaluation/
│
├── reports/
│   ├── core_evaluation.json
│   ├── live_evaluation.json
│   ├── live_evaluation_pilot_5.json
│   ├── document_extraction_demo.json
│   ├── retrieval_demo.json
│   ├── synthesis_verification.json
│   ├── workflow_demo.json
│   └── pytest_results.xml
│
├── tests/
│   ├── test_schemas.py
│   ├── test_agents.py
│   ├── test_pdf.py
│   ├── test_workflow.py
│   └── test_api.py
│
├── screenshots/
├── .streamlit/
│   └── config.toml
│
├── app.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-lock.txt
├── .dockerignore
├── .gitignore
├── .env.example
└── README.md
```

Generated databases and vector indexes are excluded from version control.

---

## 16. Local Installation

### Prerequisites

- Python
- Git
- OpenAI API key with available credits
- Docker Desktop for containerized deployment

The Docker environment uses Python 3.11.

### Step 1: Create Virtual Environment

Windows CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### Step 2: Install Dependencies

```cmd
python -m pip install -r requirements.txt
```

### Step 3: Configure Environment Variables

```cmd
copy .env.example .env
```

Update the `.env` file:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
CLAIMGUARD_API_URL=http://127.0.0.1:8000
```

Never commit API keys or the `.env` file to GitHub.

### Step 4: Generate Synthetic Data

For a fresh environment:

```cmd
python -m src.generate_data
```

Do not regenerate an existing working dataset without a backup.

### Step 5: Build the Policy Vector Index

```cmd
python -m src.rag.policy_index
```

Embedding generation requires OpenAI API access and may incur usage charges.

### Step 6: Start FastAPI

```cmd
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

### Step 7: Start Streamlit

Open a second terminal and activate the virtual environment.

```cmd
.venv\Scripts\activate
python -m streamlit run app.py
```

### Local Application URLs

| Service | URL |
|---|---|
| Streamlit Application | http://localhost:8501 |
| FastAPI Swagger UI | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

---

## 17. Docker Deployment

ClaimGuard AI supports a two-service Docker Compose architecture.

```mermaid
flowchart LR
    B[User Browser] -->|Port 8502| F[Streamlit Container]
    F -->|api:8000| A[FastAPI Container]
    C[API Client] -->|Port 8001| A

    A --> D[(SQLite Database)]
    A --> V[(ChromaDB Vector Store)]
    A --> O[OpenAI API]
    A --> R[Review Records and Reports]
```

### Build Docker Images

Ensure Docker Desktop is running and the `.env` file is configured.

```cmd
docker compose build
```

### Initialize a Fresh Environment

For an environment without initialized data and vector indexes:

```cmd
docker compose run --rm --no-deps api python -m src.generate_data
docker compose run --rm --no-deps api python -m src.rag.policy_index
```

### Start Containers

```cmd
docker compose up -d
```

### Verify Container Status

```cmd
docker compose ps
```

### Verify API Health

```cmd
curl http://127.0.0.1:8001/health
```

Expected response:

```json
{
  "status": "healthy",
  "service": "claimguard-api",
  "version": "1.0.0"
}
```

### Docker Application URLs

| Service | URL |
|---|---|
| Streamlit Application | http://localhost:8502 |
| FastAPI Swagger UI | http://localhost:8001/docs |
| Health Check | http://localhost:8001/health |

### Docker Services

| Container | Responsibility | Host Port |
|---|---|---:|
| claimguard-api | FastAPI and AI workflow | 8001 |
| claimguard-frontend | Streamlit application | 8502 |

The frontend communicates internally with the API using `http://api:8000`.

Data, reports, and the vector index are mounted from the host environment.

### View Logs

```cmd
docker compose logs --tail=80
```

### Stop Containers

```cmd
docker compose down
```

### Deployment Verification

The following were successfully verified:

- Docker image build.
- FastAPI container startup.
- API health check.
- Streamlit container startup.
- Frontend-to-backend connectivity.
- Live AI authorization review.
- Missing-document detection.
- Policy citation generation.
- Review accessibility in the workspace.

Fresh-clone initialization and persistence after container restart have not been independently verified.

Docker installs dependencies from `requirements.txt`. The lock file records the Windows development environment and is not a validated cross-platform dependency lock.

---

## 18. Running Evaluations

Ensure the synthetic dataset and policy vector index are initialized.

### Core Evaluation

```cmd
python -m src.evaluate_core
```

### Live AI Pilot Evaluation

```cmd
python -m src.evaluate_live --limit 5
```

### Full Live AI Evaluation

```cmd
python -m src.evaluate_live --limit 50
```

Live evaluations use the OpenAI API and may incur usage charges.

Running evaluations may overwrite existing evaluation reports.

---

## 19. Running Automated Tests

```cmd
python -m pytest tests
```

### Generate Coverage Report

```cmd
python -m pytest tests --cov=src --cov=api --cov-report=term-missing --cov-report=html --junitxml=reports/pytest_results.xml
```

Open the generated coverage report:

```text
htmlcov/index.html
```

Some tests depend on generated datasets, the local review database, or saved workflow artifacts.

---

## 20. Evaluation Artifacts

The repository includes evaluation and demonstration reports for inspection.

| Artifact | Description |
|---|---|
| [Core Evaluation](reports/core_evaluation.json) | Structured-input evaluation |
| [Live Evaluation](reports/live_evaluation.json) | Full 50-case live AI evaluation |
| [Pilot Evaluation](reports/live_evaluation_pilot_5.json) | Initial five-case live evaluation |
| [Document Extraction](reports/document_extraction_demo.json) | Structured PDF extraction demonstration |
| [Retrieval Evaluation](reports/retrieval_demo.json) | Semantic policy retrieval demonstration |
| [Synthesis Verification](reports/synthesis_verification.json) | LLM review synthesis verification |
| [Workflow Demonstration](reports/workflow_demo.json) | LangGraph execution and audit events |
| [Pytest Results](reports/pytest_results.xml) | Automated test execution results |

---

## 21. Responsible AI and Safety

ClaimGuard AI incorporates safeguards designed to demonstrate responsible AI engineering practices.

### Human-in-the-Loop

Every completed AI review requires human administrative disposition.

### Deterministic Validation

Eligibility, documentation completeness, procedure-code discrepancies, and administrative classification are determined through explicit validation logic.

### Evidence Traceability

Administrative findings include references to supporting policy sections or structured data sources.

### Structured Outputs

Pydantic schemas constrain extracted authorization records and generated review summaries.

### Fallback Mechanism

A deterministic review summary can be generated when LLM synthesis fails or cannot be validated.

### Auditability

Workflow execution events and human reviewer actions are recorded for inspection.

### Data Privacy

All project records are synthetic. No real patient information should be submitted.

---

## 22. Project Limitations

- The system uses fictional insurance policies and synthetic member records.
- Evaluation labels and validation rules originate from the same synthetic scenario design.
- PDF inputs are administrative manifests rather than complete clinical records.
- Real-world clinical document extraction has not been validated.
- Retrieval performance has not been established for arbitrary clinical language.
- Evidence identifier validation does not guarantee factual correctness of every generated statement.
- Automated test coverage is incomplete.
- Fresh-clone deployment has not been independently verified.
- Production authentication, authorization, security, and privacy controls are outside the current project scope.
- The application does not make autonomous approval or denial decisions.
- The project does not claim HIPAA compliance or production healthcare readiness.

---

## 23. Future Enhancements

Potential extensions include:

- Independent evaluation datasets.
- More diverse document formats and OCR support.
- Semantic evidence entailment evaluation.
- Expanded policy retrieval benchmarks.
- Increased automated test coverage.
- Role-based access control.
- Production-grade observability.
- Continuous integration and deployment pipelines.
- Cloud-native deployment.
- Model performance and cost monitoring.
- Enhanced security and privacy controls.

These enhancements are proposed future work and are not represented as implemented features.

---

## 24. Engineering Skills Demonstrated

### AI Engineering

- Agentic AI architecture
- Multi-agent workflow orchestration
- Large language model integration
- Structured model outputs
- Retrieval-augmented generation
- Prompt engineering
- Evidence-referenced generation
- Human-in-the-loop AI
- Deterministic fallback mechanisms

### Data Engineering

- Synthetic data generation
- Structured data validation
- SQLite database integration
- Document ingestion pipelines
- Embedding generation
- Vector database management

### Software Engineering

- Modular Python architecture
- REST API development
- Full-stack application integration
- Automated testing
- Error handling
- Audit logging
- Docker containerization

### AI Evaluation

- Ground-truth evaluation
- Precision, recall, and F1 measurement
- Scenario-based evaluation
- Structured extraction evaluation
- Latency measurement
- Token usage monitoring
- LLM fallback measurement

---

## 25. Project Purpose

ClaimGuard AI was built as an AI engineering portfolio project demonstrating the design, implementation, evaluation, and deployment of an agentic AI application.

The project emphasizes the integration of language models with deterministic business logic, structured data, evidence retrieval, and mandatory human oversight.

It demonstrates how AI systems can assist complex administrative workflows without transferring final decision-making authority to a language model.

---

**ClaimGuard AI — Agentic AI, Evidence-Referenced Intelligence, and Human-Centered Review.**
