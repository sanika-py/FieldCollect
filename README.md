**# FieldCollect

### Verification-First Loan Recovery Decision Support System

**FieldCollect** is a verification-first loan recovery decision-support platform designed for banks, Non-Banking Financial Companies (NBFCs), and digital lenders.

It helps financial institutions determine whether a loan account is genuinely overdue before recovery activity begins.

By validating payment records, reconciling transaction data with lender-side ledger entries, identifying discrepancies, and generating explainable recovery recommendations, FieldCollect aims to reduce incorrect recovery actions and improve transparency in the loan collection process.

> **Core Principle:** No recovery action should be recommended or initiated based on an account position that has not been sufficiently verified against available payment and lender records.

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [Our Solution](#our-solution)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [End-to-End Workflow](#end-to-end-workflow)
- [Recommendation Engine](#recommendation-engine)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Data Security and Privacy](#data-security-and-privacy)
- [Installation and Setup](#installation-and-setup)
- [Environment Configuration](#environment-configuration)
- [API Overview](#api-overview)
- [Testing](#testing)
- [Current Implementation Status](#current-implementation-status)
- [Limitations and Future Roadmap](#limitations-and-future-roadmap)
- [Disclaimer](#disclaimer)

---

## Problem Statement

Loan recovery operations depend on accurate account balances and timely payment information.

However, payment records and lender-side ledgers may not always be synchronized. A borrower might have completed a repayment while the corresponding transaction remains pending, unverified, or absent from the lender's ledger.

This creates several operational challenges:

- Incorrect identification of borrowers as overdue.
- Delayed reflection of successful payments.
- Inconsistencies between payment sources and lender records.
- Duplicate or mismatched transaction references.
- Recovery activity initiated without sufficient payment evidence.
- Limited traceability of decisions and exceptions.

FieldCollect addresses this problem by introducing a verification and reconciliation layer between payment data and recovery operations.

## Our Solution

FieldCollect processes available payment and lender records through a structured verification pipeline.

Instead of directly treating an overdue balance as sufficient evidence for recovery, the platform evaluates the quality, consistency, freshness, and completeness of available records.

The system then generates an explainable recommendation indicating whether the account should proceed to authorized follow-up, remain on hold, wait for confirmation, or undergo investigation.

FieldCollect is a decision-support platform. It does not independently execute financial transactions or automatically contact borrowers.

---

## Key Features

### 1. Borrower Management

- Centralized borrower directory.
- Borrower search and filtering.
- Loan account information.
- Borrower 360-degree profile.
- EMI schedules and payment history.
- Source-reported and lender-confirmed balance visibility.
- Assigned recovery agent information.

### 2. Payment Data Ingestion

- CSV and JSON file imports.
- Schema and field validation.
- Transaction normalization.
- Import job tracking.
- Duplicate transaction detection.
- Idempotent import handling.
- Rejected-record reporting.
- Preservation of original imported payloads.

**Current implementation:** Simulated sample-file integration. Live banking and payment-provider integrations are not implemented.

### 3. Payment Verification Engine

The verification engine evaluates incoming payment records using ten deterministic checks:

1. UTR format validation.
2. Payment source registration and status.
3. Payment transaction status.
4. Duplicate transaction detection.
5. Loan and borrower matching.
6. Source data freshness.
7. Evidence sufficiency.
8. Amount sanity validation.
9. Timestamp sanity validation.
10. Source availability.

Verification results are stored with their corresponding checks and audit events.

Possible outcomes include:

- VERIFIED
- PENDING_CONFIRMATION
- DUPLICATE
- STALE_DATA
- FAILED
- MANUAL_REVIEW
- UNVERIFIED

### 4. Payment Reconciliation Engine

The reconciliation engine compares payment-source transactions with lender-side ledger entries.

It evaluates:

- Transaction reference matching.
- Amount differences.
- Transaction date differences.
- Loan reference matching.
- Missing ledger entries.
- Duplicate payment references.
- Reversal and failed payment handling.
- Source freshness.
- Balance discrepancies.

The system uses exact and fuzzy matching strategies to identify potential corresponding records.

Reconciliation produces structured records and creates exceptions when discrepancies require investigation.

### 5. Exception Management

FieldCollect provides an exception management workflow for unresolved discrepancies.

Capabilities include:

- Exception identification.
- Exception categorization.
- Assignment to authorized personnel.
- Evidence-based resolution.
- Resolution notes.
- Exception status tracking.
- Audit event generation.

### 6. Explainable Recommendation Engine

The recommendation engine uses deterministic business rules to evaluate account conditions.

It considers:

- Payment verification status.
- Reconciliation results.
- Outstanding exceptions.
- Ledger synchronization.
- Pending payment confirmations.
- Promises to pay.
- Days Past Due (DPD).

The engine generates recommendations with reason codes, applicable rule versions, supporting evidence references, and conditions required for a decision to change.

### 7. Recovery Case Management

- Recovery case creation.
- Agent assignment.
- Follow-up scheduling.
- Case status management.
- Recovery activity tracking.
- Promise-to-pay recording.
- Escalation workflows.
- Managerial approval and override mechanisms.

Recovery activities are subject to the latest recommendation and authorization rules.

### 8. Audit and Monitoring

The platform maintains an append-only audit event history for important operations.

Recorded events include:

- Authentication activity.
- Data imports.
- Payment verification.
- Reconciliation.
- Exception creation and resolution.
- Recommendation decisions.
- Recovery case activities.

---

## System Architecture

FieldCollect follows a modular monolithic backend architecture.

The frontend communicates with a FastAPI application through REST APIs. Backend services are separated by business responsibility, while MongoDB provides persistent storage.

### Architecture Diagram

```mermaid
flowchart TD
    A["Admin / Manager / Recovery Agent"]
    B["React Frontend"]
    C["FastAPI REST API"]
    D["Authentication & RBAC"]

    E["Borrower and Loan Services"]
    F["Import Service"]
    G["Verification Engine"]
    H["Reconciliation Engine"]
    I["Exception Management"]
    J["Recommendation Engine"]
    K["Recovery Workflow"]

    L["CSV / JSON Sample Adapter"]
    M["Normalization"]
    N[("MongoDB")]
    O["Audit Logger"]

    A --> B
    B --> C
    C --> D

    D --> E
    D --> F
    D --> G
    D --> H
    D --> I
    D --> J
    D --> K

    F --> L
    L --> M
    M --> N

    E --> N
    G --> N
    G --> H
    H --> N
    H --> I
    I --> N
    H --> J
    J --> N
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

    E --> B
    G --> B
    H --> B
    I --> B
    J --> B
    K --> B
```

### Architectural Components

| Component | Responsibility |
|---|---|
| Frontend | User interface and operational dashboards |
| FastAPI | REST API and request handling |
| Authentication | Session management and identity validation |
| RBAC | Role and organization-level authorization |
| Import Service | Transaction file ingestion |
| Normalization | Standardization of incoming transaction records |
| Verification Engine | Payment evidence validation |
| Reconciliation Engine | Payment-to-ledger comparison |
| Exception Management | Discrepancy assignment and resolution |
| Recommendation Engine | Rule-based recovery decisions |
| Recovery Workflow | Case and recovery activity management |
| Audit Logger | Append-only operational event recording |
| MongoDB | Persistent application data storage |

---

## End-to-End Workflow

```mermaid
flowchart TD
    A["Import Payment and Ledger Records"]
    B["Validate File and Schema"]
    C["Normalize Transaction Data"]
    D["Store Imported Records"]
    E["Run Payment Verification"]
    F{"Verification Result"}
    G["Hold / Investigate / Wait"]
    H["Run Reconciliation"]
    I{"Ledger Matches?"}
    J["Create Exception"]
    K["Resolve Exception with Evidence"]
    L["Generate Recommendation"]
    M{"Manager Approval Required?"}
    N["Manager Review"]
    O["Authorized Recovery Follow-up"]
    P["Record Recovery Activity"]
    Q["Audit and Monitoring"]

    A --> B --> C --> D --> E --> F
    F -->|Insufficient or Failed| G
    F -->|Eligible for Further Processing| H
    H --> I
    I -->|No| J --> K --> L
    I -->|Yes| L
    L --> M
    M -->|Yes| N
    M -->|No| O
    N -->|Approved| O
    N -->|Rejected| G
    O --> P --> Q
    G --> Q
```

The workflow is verification-first. A recommendation is not equivalent to an automatic recovery authorization.

---

## Recommendation Engine

The recommendation engine evaluates account conditions through an ordered rule table.

| Recommendation | Meaning |
|---|---|
| PROCEED | Eligible for authorized follow-up |
| HOLD | Recovery activity is held pending reconciliation or exception resolution |
| WAIT | Awaiting payment confirmation or a pending promise-to-pay date |
| REVIEW | Manual review required |
| INVESTIGATE | Failed or duplicate payment requires investigation |
| REFRESH_DATA | Payment source data is stale |
| INSUFFICIENT_EVIDENCE | Required account or payment evidence is incomplete |

Recommendations contain:

- Rule identifier.
- Rule version.
- Reason codes.
- Supporting evidence references.
- Unresolved exceptions.
- Required change conditions.
- Approval requirements.

The recommendation engine is deterministic and rule-based, rather than an autonomous AI recovery agent.

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | Frontend application |
| Tailwind CSS 3 | Styling |
| CRACO | React build configuration |
| React Router | Application routing |
| Axios | API communication |
| TanStack React Query | Server-state management |
| Recharts | Data visualization |
| Radix UI | Interface components |
| Lucide React | Icons |

### Backend

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend language |
| FastAPI | REST API framework |
| Pydantic | Data validation and schemas |
| Motor | Asynchronous MongoDB access |
| PyMongo | MongoDB operations |
| PyJWT | JWT authentication |
| bcrypt | Password hashing |
| Uvicorn | ASGI server |
| Python Multipart | File upload handling |

### Database

| Technology | Purpose |
|---|---|
| MongoDB 7 | Primary database |
| MongoDB Indexes | Uniqueness and query optimization |
| Integer paise | Monetary precision |

**Monetary representation:** Financial values are stored as integer paise rather than floating-point rupee values to avoid precision errors.

---

## Project Structure

```text
FieldCollect/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py
│   │   │   ├── borrowers.py
│   │   │   ├── loans.py
│   │   │   ├── transactions.py
│   │   │   ├── verification.py
│   │   │   ├── reconciliation.py
│   │   │   ├── recovery.py
│   │   │   ├── dashboard.py
│   │   │   └── admin.py
│   │   │
│   │   ├── audit/
│   │   │   └── logger.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   ├── repository.py
│   │   │   ├── indexes.py
│   │   │   └── money.py
│   │   │
│   │   ├── integrations/
│   │   │   ├── base.py
│   │   │   ├── sample_file.py
│   │   │   └── email.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── verification/
│   │   ├── reconciliation/
│   │   ├── recommendations/
│   │   ├── recovery/
│   │   └── main.py
│   │
│   ├── database/
│   ├── scripts/
│   ├── tests/
│   ├── requirements.txt
│   └── server.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── context/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── utils/
│   │
│   ├── package.json
│   └── craco.config.js
│
├── tests/
├── test_reports/
├── memory/
├── plan/
├── brain.md
├── TASKS.md
├── test_result.md
└── README.md
```

---

## Data Security and Privacy

FieldCollect implements several application-level security controls.

### Authentication

- JWT-based authentication.
- HTTP-only session cookies.
- bcrypt password hashing.
- Login failure lockout.
- Session expiration.

### Authorization

The platform supports three primary roles:

| Role | Access |
|---|---|
| ADMIN | Administrative operations |
| MANAGER | Verification, reconciliation, approvals and team management |
| AGENT | Assigned borrower and recovery case operations |

Organization-level data isolation is enforced through tenant-scoped repository operations.

### Data Protection

- Sensitive borrower identifiers are masked in relevant API responses.
- Password hashes are excluded from public user responses.
- Environment variables are used for application secrets.
- Financial values use integer paise.
- Important operations generate audit events.

**Privacy boundary:** The current MVP uses synthetic demonstration data. Production handling of real borrower information requires additional security review, access governance, retention policies, operational controls and regulatory assessment.

---

## Installation and Setup

### Prerequisites

Install the following:

- Python 3.11
- Node.js and Yarn
- MongoDB 7
- Git

### 1. Clone the repository

```bash
git clone https://github.com/sanika-py/FieldCollect.git

cd FieldCollect
```

### 2. Backend setup

```bash
cd backend

python -m venv venv
```

Activate the virtual environment.

**
**
