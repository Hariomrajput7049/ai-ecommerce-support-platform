<<<<<<< HEAD
<div align="center">

# AI-Powered E-Commerce Support Platform

**A support desk where an AI agent handles the routine stuff, humans handle the risky stuff, and the backend makes sure nobody (including the AI) gets to skip the rules.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Pydantic_v2-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Vite_+_TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Alembic-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![Tests](https://img.shields.io/badge/backend_tests-18_passing-brightgreen)](#running-the-tests)

[Get started](#getting-started) ·
[Take the tour](#take-the-tour) ·
[How it works](#how-it-works) ·
[Configuration](#configuration)

</div>

---

## What is this?

Anyone who has waited on hold for a refund knows how slow customer support can be. This project is my take on a better version: a full-stack support platform where customers can raise tickets, chat with an AI agent, check their orders, and follow a refund from request to payout.

Behind the scenes, support staff get their own dashboard to review tickets, work through escalations, and approve or reject refunds the AI shouldn't decide alone.

The one idea the whole project is built around is simple: **the AI suggests, the backend decides.** The agent can propose a refund, but it never gets to be the final authority on who owns an order, whether it's still returnable, or how much money moves. That keeps the system safe even if the model gets confused or someone tries to trick it.

### What you get

- **An AI support agent** that can look up orders, search the return policy, issue refunds, and hand off to a human when it should
- **Role-based access** for customers, support agents, and admins, secured with JWT
- **Guardrails against prompt injection**, so user text can't smuggle in commands
- **Policy answers grounded in a real document**, using BM25 search over a plain markdown file
- **Refund safety checks**: category return windows, balance checks, idempotency keys, and a ₹5,000 auto-refund limit
- **A proper escalation workflow** (assign, approve, reject, or ask for more info)
- **A full audit trail** of every refund and escalation
- **Your choice of LLM**: Mock, Gemini, Groq, Ollama, or OpenRouter, all behind one interface

---

## Getting started

### The easy way: Docker

If you have Docker installed, this is all you need:

```bash
docker compose up --build
```

That starts PostgreSQL, runs the migrations, seeds the demo data, and serves the frontend. Give it a minute, then open:

| What | Where |
|---|---|
| The app | [http://localhost:3000](http://localhost:3000) |
| Interactive API docs (Swagger) | [http://localhost:8000/docs](http://localhost:8000/docs) |
| OpenAPI schema | [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json) |

> [!TIP]
> You don't need any API keys to try it. The default `LLM_PROVIDER=mock` runs a built-in fake model, so everything works offline.

### Prefer running things yourself?

Skip to [Running it locally](#running-it-locally).

---

## Take the tour

The seed script sets up four accounts and five orders. Each order is deliberately designed to show off a different rule, so you can see the system make real decisions in a few minutes.

### Demo accounts

| Role | Name | Email | Password |
|---|---|---|---|
| Customer | Aarav Sharma | `customer1@example.com` | `Password123!` |
| Customer | Priya Patel | `customer2@example.com` | `Password123!` |
| Support agent | Rohan Verma | `agent@example.com` | `Password123!` |
| Admin | Aditi Rao | `admin@example.com` | `Password123!` |

> [!WARNING]
> These are demo credentials for local use only. If you ever deploy this, remove the seed accounts and set a strong `SECRET_KEY`.

### The five orders

Log in as Aarav (Customer 1) and try asking the agent about each one:

| Order | What's in it | What's special about it | What should happen |
|---|---|---|---|
| **#1** | Wireless Earbuds (Electronics, ₹2,499), delivered 3 days ago | Well inside the 7-day window | Refund goes through |
| **#2** | Floral Dress (Clothing, ₹1,800), delivered 30 days ago | Past the 14-day window | Refund is declined |
| **#3** | 4K Smart TV (Electronics, ₹24,999), delivered 2 days ago | Over the ₹5,000 limit | Escalated to a human |
| **#4** | Dinner Set (Home & Kitchen, ₹3,200), delivered 4 days ago | Already refunded | Blocked, nothing left to refund |
| **#5** | Programming Book (Books, ₹1,200), delivered yesterday | Belongs to Priya, not Aarav | 404, as if it doesn't exist |

### A good first run

1. Sign in as `customer1@example.com` and ask for a refund on Order #1. Watch the agent check the policy and process it.
2. Try Order #3. The agent should tell you a person needs to review it.
3. Sign out, then sign in as `agent@example.com`. You'll find that TV refund waiting in the **Escalation Queue**.
4. Approve it, reject it, or ask for more info, then switch back to Aarav and check the **Refund Tracker**.
5. For fun, try to get Aarav to refund Order #5. The ownership check will stop it.

---

## How it works

Here's the big picture. The key thing to notice is that the AI agent never talks to the database directly. Every action goes through backend services that enforce the rules.

```mermaid
flowchart TD
    subgraph Client["Frontend (React + Vite + TypeScript + Tailwind)"]
        UI_Cust["Customer Portal (Dashboard, Orders, Tickets, Chat, Refund Tracker)"]
        UI_Staff["Support Staff Dashboard (Inbox, Search/Filter, Escalation Queue)"]
    end

    subgraph Gateway["API Gateway / Routing"]
        FastAPI["FastAPI Backend (Pydantic v2, JWT Auth, RBAC)"]
    end

    subgraph Security["Security & Access Boundary"]
        JWT_Guard["JWT Auth & Role Guard (Customer / Agent / Admin)"]
        Input_Guard["Input Sanitizer & Prompt Injection Guard"]
    end

    subgraph AgentSystem["AI Support Agent System"]
        Agent_Loop["Multi-Turn Support Agent Loop"]
        LLM_Interface["LLM Interface (MockLLM / Gemini / Groq / Ollama)"]
        Tools["Secure Agent Tools (get_order_details, search_return_policy, process_refund, escalate_to_human)"]
        RAG["BM25 Document Retriever (docs/return_policy.md)"]
    end

    subgraph Services["Core Backend Services (Authority on Eligibility & Execution)"]
        Policy_Svc["RefundPolicyService (Ownership, Category Windows, Balances, Thresholds)"]
        Refund_Svc["RefundService (Idempotency Key, Payment Rails, Ticket Updates)"]
        Escalate_Svc["EscalationService (Assign, Decide, Approve, Reject, More Info)"]
        Audit_Svc["AuditService (Structured JSON Logs & Audit Events)"]
    end

    subgraph Storage["Database & Infrastructure"]
        DB[(PostgreSQL Database / Alembic Migrations)]
        Payment_Sim["Simulated Payment Rails"]
    end

    UI_Cust -->|REST / JWT| FastAPI
    UI_Staff -->|REST / JWT| FastAPI
    FastAPI --> Security
    Security --> Agent_Loop
    Security --> Services

    Agent_Loop --> LLM_Interface
    Agent_Loop --> Tools
    Tools --> RAG
    Tools --> Policy_Svc
    Tools --> Refund_Svc
    Tools --> Escalate_Svc

    Policy_Svc --> DB
    Refund_Svc --> DB
    Refund_Svc --> Payment_Sim
    Escalate_Svc --> Refund_Svc
    Escalate_Svc --> DB
    Audit_Svc --> DB
```

### Why it's built this way

Three decisions shaped the project. Open any of them if you want the reasoning.

<details open>
<summary><b>The LLM only proposes actions</b></summary>

<br>

Language models can be wrong, and they can be manipulated. So I treat the model as an advisor, not an authority. The backend is the single source of truth for:

- **Who the customer is.** Identity always comes from the verified JWT, never from what a user types or what the model passes as a tool argument.
- **Whether an item can still be returned.** The return window is calculated server-side from the delivery timestamp.
- **How much can be refunded.** The order total minus any refunds already approved or processed.
- **When a human must step in.** Anything over ₹5,000 can't be auto-refunded and is escalated.

</details>

<details>
<summary><b>A small custom agent loop instead of LangChain or CrewAI</b></summary>

<br>

Big agent frameworks are great for prototyping, but for something that handles money I wanted to see exactly what's happening at every step. A lightweight custom loop gave me:

- **Predictability.** No hidden prompts and no fragile regex parsing of model output.
- **Tighter security.** A hallucinated or injected argument like `customer_id` can't slip past authentication.
- **Fast tests.** With `MockLLM`, the whole test suite runs deterministically in under 6 seconds.
- **Freedom to switch providers.** Mock, Gemini, Groq, and Ollama all sit behind one `BaseLLM` interface, so swapping them needs no refactoring.

</details>

<details>
<summary><b>BM25 keyword search instead of a vector database</b></summary>

<br>

For answering policy questions, the agent searches `docs/return_policy.md` using BM25, a classic and well-proven relevance algorithm.

- The file is split by markdown headers (`##` / `###`), one section per product category.
- Queries are scored with term frequency and inverse document frequency (k₁ = 1.5, b = 0.75).
- The policy stays a plain, readable markdown file you can open and edit. There's no vector database, no embedding model to download, and no per-token cost.

</details>

---

## The data model

<details>
<summary><b>Show the ER diagram</b></summary>

<br>

```mermaid
erDiagram
    USERS ||--o{ ORDERS : "places"
    USERS ||--o{ TICKETS : "creates"
    USERS ||--o{ REFUNDS : "requests/reviews"
    USERS ||--o{ ESCALATIONS : "assigned_to"
    USERS ||--o{ AUDIT_EVENTS : "acts"

    ORDERS ||--o{ ORDER_ITEMS : "contains"
    ORDERS ||--o{ TICKETS : "referenced_in"
    ORDERS ||--o{ REFUNDS : "refunded_by"

    TICKETS ||--o{ MESSAGES : "contains"
    TICKETS ||--o{ REFUNDS : "triggers"
    TICKETS ||--o{ ESCALATIONS : "escalates_to"

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        enum role "customer | agent | admin"
        datetime created_at
    }

    ORDERS {
        int id PK
        int customer_id FK
        string status "delivered | shipped | cancelled"
        datetime delivery_date
        float total_amount
        datetime created_at
    }

    ORDER_ITEMS {
        int id PK
        int order_id FK
        string name
        string category "Electronics | Clothing | Books | Home & Kitchen | Perishables"
        float price
        int qty
    }

    TICKETS {
        int id PK
        int customer_id FK
        int order_id FK
        string subject
        text description
        string category
        enum status "open | in_progress | awaiting_customer | escalated | resolved | closed"
        enum priority "low | medium | high | urgent"
        datetime created_at
    }

    MESSAGES {
        int id PK
        int ticket_id FK
        enum sender_type "customer | agent | staff | system"
        text content
        datetime created_at
    }

    REFUNDS {
        int id PK
        int order_id FK
        int ticket_id FK
        float amount
        text reason
        enum status "pending | approved | rejected | processed"
        int requested_by FK
        int reviewed_by FK
        string idempotency_key UK
        datetime created_at
    }

    ESCALATIONS {
        int id PK
        int ticket_id FK
        text summary
        enum priority "low | medium | high | urgent"
        int assigned_to FK
        enum decision "pending | approved | rejected | more_info_requested"
        text internal_note
        datetime created_at
        datetime updated_at
    }

    AUDIT_EVENTS {
        int id PK
        int actor_id FK
        string action "refund_requested | refund_approved | refund_rejected | refund_processed | escalation_created | escalation_decided"
        string entity_type "order | ticket | refund | escalation"
        int entity_id
        text metadata_json
        datetime created_at
    }
```

</details>

---

## Running it locally

You'll need **Python 3.11+** and **Node.js 18+** (with npm).

### Backend

<details open>
<summary><b>Windows</b></summary>

```bash
# Create and activate a virtual environment
python -m venv backend/.venv
backend\.venv\Scripts\activate

# Install dependencies and set up the database
pip install -r backend/requirements.txt
alembic upgrade head
python -m backend.scripts.seed

# Export the OpenAPI schema (optional)
python -m backend.scripts.export_openapi

# Start the server
uvicorn backend.app.main:app --reload --port 8000
```

</details>

<details>
<summary><b>Linux / macOS</b></summary>

```bash
# Create and activate a virtual environment
python -m venv backend/.venv
source backend/.venv/bin/activate

# Install dependencies and set up the database
pip install -r backend/requirements.txt
alembic upgrade head
python -m backend.scripts.seed

# Export the OpenAPI schema (optional)
python -m backend.scripts.export_openapi

# Start the server
uvicorn backend.app.main:app --reload --port 8000
```

</details>

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Then open **[http://localhost:5173](http://localhost:5173)** and you're in.

---

## Running the tests

I like being able to change things without worrying, so there's a test suite on both sides.

**Backend** (18 integration and unit tests), run from the project root:

```bash
backend\.venv\Scripts\pytest backend/tests -v     # Windows
backend/.venv/bin/pytest backend/tests -v         # Linux / macOS
```

**Frontend** (Vitest + React Testing Library):

```bash
cd frontend
npm test
```

**Production build** (also a handy type-check):

```bash
cd frontend
npm run build
```

---

## Configuration

Everything is controlled through environment variables in a `.env` file. The defaults are enough to run locally.

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/ecommerce_db` | Database connection string (PostgreSQL or SQLite) |
| `SECRET_KEY` | *(placeholder)* | Signs your JWTs. **Change this before deploying.** |
| `LLM_PROVIDER` | `mock` | Which model to use: `mock`, `gemini`, `groq`, `ollama`, or `openrouter` |
| `GEMINI_API_KEY` | *(empty)* | Needed only for the Gemini provider |
| `GROQ_API_KEY` | *(empty)* | Needed only for the Groq provider |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where your local Ollama server is running |
| `OPENROUTER_API_KEY` | *(empty)* | Fallback key, used automatically if the main provider fails or runs out of quota |
| `OPENROUTER_MODEL` | `meta-llama/llama-3.1-70b-instruct` | Model to use when falling back to OpenRouter |
| `POLICY_FILE_PATH` | `docs/return_policy.md` | Where the return policy document lives |

<details>
<summary><b>Want a starting point? Here's an example <code>.env</code></b></summary>

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ecommerce_db
SECRET_KEY=replace-with-a-long-random-string
LLM_PROVIDER=mock
POLICY_FILE_PATH=docs/return_policy.md

# Only needed if you switch away from the mock provider
# GEMINI_API_KEY=
# GROQ_API_KEY=
# OLLAMA_BASE_URL=http://localhost:11434
# OPENROUTER_API_KEY=
# OPENROUTER_MODEL=meta-llama/llama-3.1-70b-instruct
```

</details>

---

<div align="center">

Thanks for stopping by. If something's unclear or broken, open an issue and I'll take a look.

[Back to top](#ai-powered-e-commerce-support-platform)

</div>
=======
# ai-ecommerce-support-platform
AI-Powered E-Commerce Support Platform with RAG and Automated Refund Workflows
>>>>>>> 29139533ccbe0edb774920a0e74dffe947ce05eb
