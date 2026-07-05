# Payment Agent v2 — Agentic Testing Console

Monorepo for the **Risk Intelligence AI** agent platform and its **Agentic Testing Console** web UI.

## Projects

| Directory | Description |
|-----------|-------------|
| [`risk-intelligence-ai/`](risk-intelligence-ai/) | Python LangGraph agents + FastAPI backend |
| [`testing-console/`](testing-console/) | React testing dashboard (mock-first, live API ready) |

## Quick start

### 1. Backend API

```bash
cd risk-intelligence-ai
make db-init
make api        # http://localhost:8001 (default; override with API_PORT=8000)
```

### 2. API Demo UI

```bash
cd testing-console
npm install
npm run dev     # http://localhost:5173 — live API by default
```

The UI is an **API flow demo**: pick a scenario, run it, and watch agents light up as each HTTP endpoint is called. See [testing-console/README.md](testing-console/README.md).

## Agent numbering (UI vs backend)

The testing console labels agents **3–7** for demonstration. Backend packages map as:

| UI | Backend context |
|----|-----------------|
| Agent 3 — Fraud Analysis | `fraud_investigation` |
| Agent 4 — Anomaly Analysis | `anomaly_investigation` |
| Agent 5 — Forecast Explanation | `forecast_explanation` |
| Agent 6 — Customer Communication | `customer_communication` |
| Agent 7 — Workflow Coordinator | `case_workflow` |

## API endpoints (testing console)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Service health |
| GET | `/cases` | List seed cases |
| GET | `/cases/{id}` | Case detail |
| GET | `/forecast-runs` | List forecast runs |
| POST | `/cases/{id}/workflow/coordinate` | Run workflow (Agents 3/4/7) |
| POST | `/cases/{id}/customer/draft` | Run customer comm (Agent 6) |
| POST | `/forecast-runs/{id}/explain` | Run forecast explanation (Agent 5) |
| GET | `/audit-logs` | Investigation activity log |

See [`risk-intelligence-ai/README.md`](risk-intelligence-ai/README.md) for CLI usage and agent architecture.

## Environment variables

**Backend** (`risk-intelligence-ai/.env`):

```env
OPENAI_API_KEY=sk-...
LLM_KILL_SWITCH=false
```

**Frontend** (`testing-console/.env`):

```env
VITE_USE_MOCK_API=true
VITE_API_BASE_URL=/api
```
