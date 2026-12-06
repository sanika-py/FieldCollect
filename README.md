# FieldCollect

### Verification-First Loan Recovery Decision Support System

FieldCollect is a loan recovery decision-support platform designed for small banks, mid-size NBFCs, and digital lenders. It verifies payment records, reconciles transactions against lender ledgers, identifies discrepancies, and generates explainable recovery recommendations.

**Core Principle:** No recovery action should proceed based on an account position that has not been sufficiently verified.

---

## Problem Statement

Payment records and lender-side ledgers are not always synchronized. A borrower may have successfully paid an EMI while the lender's system still reports an outstanding balance.

This can result in:
- Incorrect overdue identification.
- Unnecessary recovery communication.
- Payment reconciliation delays.
- Duplicate or mismatched transactions.
- Limited transparency and auditability.

## Our Solution

FieldCollect introduces a verification and reconciliation layer before recovery operations.

It processes payment and lender records, validates transaction evidence, identifies discrepancies, and generates rule-based recommendations.

The platform supports human-reviewed recovery decisions rather than autonomous debt collection.

## Key Features

- **Borrower Management:** Centralized borrower profiles, loan information, EMI schedules and payment history.
- **Data Ingestion:** CSV/JSON imports, schema validation, normalization and duplicate detection.
- **Payment Verification:** Ten deterministic checks covering UTR, transaction status, duplicates, borrower matching, freshness and evidence sufficiency.
- **Reconciliation Engine:** Payment-to-ledger matching, amount comparison and discrepancy detection.
- **Exception Management:** Exception assignment, evidence-based resolution and status tracking.
- **Recommendation Engine:** Explainable, rule-based recovery recommendations with reason codes.
- **Recovery Workflow:** Case management, agent assignment, follow-ups and managerial approvals.
- **Audit Logging:** Append-only records of important system operations.

## System Architecture

FieldCollect uses a modular monolithic backend architecture.

```mermaid
flowchart TD
    A["Admin / Manager / Agent"]
    B["React Frontend"]
    C["FastAPI REST API"]
    D["Authentication & RBAC"]

    E["Borrower & Loan Services"]
    F["Import Service"]
    G["Verification Engine"]
    H["Reconciliation Engine"]
    I["Exception Management"]
    J["Recommendation Engine"]
    K["Recovery Workflow"]

    L["CSV / JSON Adapters"]
    M["Normalization"]
    N[("MongoDB")]
    O["Audit Logger"]

    A --> B --> C --> D

    D --> E
    D --> F
    D --> G
    D --> H
    D --> I
    D --> J
    D --> K

    F --> L --> M --> N
    E --> N
    G --> N
    G --> H
    H --> N
    H --> I
    I --> N
    H --> J
    J --> K
    K --> N

    D --> O
    F --> O
    G --> O
    H --> O
    I --> O
    J --> O
    K --> O
    O --> N
```

### End-to-End Workflow

```mermaid
flowchart TD
    A["Import Payment & Ledger Records"]
    B["Validate & Normalize"]
    C["Payment Verification"]
    D{"Verification Passed?"}
    E["Hold / Investigate"]
    F["Payment Reconciliation"]
    G{"Ledger Matched?"}
    H["Create Exception"]
    I["Resolve with Evidence"]
    J["Generate Recommendation"]
    K["Manager Approval"]
    L["Authorized Recovery Follow-up"]
    M["Audit & Monitoring"]

    A --> B --> C --> D
    D -->|No| E --> M
    D -->|Yes| F --> G
    G -->|No| H --> I --> J
    G -->|Yes| J
    J --> K --> L --> M
```

Recommendations do not constitute automatic recovery authorization.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Tailwind CSS 3, CRACO |
| Backend | Python 3.11, FastAPI, Pydantic |
| Database | MongoDB 7 |
| Authentication | JWT, HTTP-only cookies, bcrypt |
| API Communication | Axios, REST |
| Data Processing | CSV/JSON, deterministic validation |
| Visualization | Recharts, Lucide React |

Financial amounts are represented as integer paise to avoid floating-point precision errors.

## Security and Privacy

- JWT-based authentication.
- Role-based access control (Admin, Manager, Agent).
- Organization and agent-level data isolation.
- HTTP-only authentication cookies.
- Password hashing with bcrypt.
- Sensitive borrower information masking.
- Append-only audit events.

The current MVP uses synthetic demonstration data. Production deployment requires additional security, privacy and regulatory assessment.

## Installation

### Prerequisites

- Python 3.11
- Node.js and Yarn
- MongoDB 7
- Git

### 1. Clone Repository

```bash
git clone https://github.com/sanika-py/FieldCollect.git
cd FieldCollect
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the environment:

```bash
# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure `backend/.env`:

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=fieldcollect
CORS_ORIGINS=http://localhost:3000
JWT_SECRET=your_secure_random_secret
FRESHNESS_HOURS=24
DEMO_MODE=true
DEMO_ACCESS=true
COOKIE_SECURE=false
```

Start backend:

```bash
uvicorn server:app --reload --port 8001
```

### 3. Frontend Setup

```bash
cd frontend
yarn install
```

Configure `frontend/.env`:

```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

Start frontend:

```bash
yarn start
```

Frontend: `http://localhost:3000`

API documentation: `http://localhost:8001/docs`

## Testing

The latest documented isolated backend test run reports:

- 171 tests passed.
- 138 live-environment tests skipped.
- Authentication and authorization checks completed.
- Tenant isolation and access-control checks completed.
- Frontend validation across four viewport breakpoints.

Run backend tests:

```bash
cd backend
pytest
```

Build frontend:

```bash
cd frontend
yarn build
```

See `TASKS.md` and `test_result.md` for implementation and testing details.

## Current Implementation Status

**Implemented:**
- React frontend and FastAPI backend.
- Borrower and loan management.
- CSV/JSON sample data ingestion.
- Payment verification and reconciliation.
- Exception management.
- Rule-based recommendations.
- Recovery case management.
- Role-based authorization and audit logging.

**Remaining:**
- Production configuration and deployment.
- Live deployment validation.
- End-to-end institutional pilot scenarios.
- Final deployment documentation.

**Integration limitation:** Live bank, UPI, NACH and payment gateway integrations are not yet implemented. Current integrations use simulated sample-file adapters.

## Future Roadmap

1. **Institutional Integrations:** Authorized lender and payment-source adapters.
2. **Enterprise Readiness:** Stronger security, monitoring and data-retention controls.
3. **Scalability:** Performance optimization and reliable transaction processing.
4. **Advanced Analytics:** Explainable anomaly detection and improved discrepancy prioritization.

---

## Contributors

FieldCollect is developed collaboratively by:

- **Varun Chiplunkar**
- **Sanika Chougule**
- **Riya Amburle**
- **Mandar Dhopat**

The team works collectively on research, architecture, development, testing and product implementation.

---

## Disclaimer

FieldCollect is currently an MVP and decision-support platform. It is not a payment processor or autonomous debt collection system. Demonstration data is synthetic, and production adoption requires institutional integrations, security assessments and regulatory approvals.

---

**Repository:** [github.com/sanika-py/FieldCollect](https://github.com/sanika-py/FieldCollect)

**Version:** 0.7.0

**Built by the Jujutsu Tech Team.**
