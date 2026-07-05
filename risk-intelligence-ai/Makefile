.PHONY: install db-init db-seed fraud-run anomaly-run workflow-run workflow-resume customer-run customer-resume forecast-run forecast-resume reporting-run reporting-resume test test-cognee-live api cognee-seed cognee-seed-anomaly cognee-seed-forecast cognee-seed-reporting demo-cognee

VENV ?= ../.venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

install:
	cd ../cognee && uv venv ../.venv --python python3.12 && uv pip install -r requirements.txt --python ../.venv/bin/python

db-init:
	$(PYTHON) -c "from risk_intelligence_ai.platform.db.session import init_db; init_db()"

db-seed:
	$(PYTHON) -c "from risk_intelligence_ai.platform.db.session import seed_db; seed_db()"

fraud-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.fraud run --case-id $(CASE_ID) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

anomaly-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.anomaly run --case-id $(CASE_ID) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

workflow-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.workflow run --case-id $(CASE_ID) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

workflow-resume:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.workflow resume --thread-id $(THREAD_ID) --decision $(DECISION) $(if $(FEEDBACK),--feedback "$(FEEDBACK)",)

customer-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.customer run --case-id $(CASE_ID) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

customer-resume:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.customer resume --thread-id $(THREAD_ID) --decision $(DECISION) $(if $(FEEDBACK),--feedback "$(FEEDBACK)",)

forecast-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.forecast run --forecast-run-id $(RUN_ID) --horizon $(HORIZON) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

forecast-resume:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.forecast resume --thread-id $(THREAD_ID) --decision $(DECISION) $(if $(FEEDBACK),--feedback "$(FEEDBACK)",)

reporting-run:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.reporting run --report-id $(REPORT_ID) $(if $(THREAD_ID),--thread-id $(THREAD_ID),)

reporting-resume:
	$(PYTHON) -m risk_intelligence_ai.interfaces.cli.reporting resume --thread-id $(THREAD_ID) --decision $(DECISION) $(if $(FEEDBACK),--feedback "$(FEEDBACK)",)

test:
	$(PYTHON) -m pytest tests/ -v -m "not cognee_live"

test-cognee-live:
	COGNEE_LIVE_TESTS=1 $(PYTHON) -m pytest tests/ -v -m cognee_live

cognee-seed:
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.fraud seed-memory $(if $(CASE_ID),--case-id $(CASE_ID),)

cognee-seed-anomaly:
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.anomaly seed-memory $(if $(CASE_ID),--case-id $(CASE_ID),)

cognee-seed-forecast:
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.forecast seed-memory $(if $(RUN),--run $(RUN),)

cognee-seed-reporting:
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -c "from risk_intelligence_ai.contexts.reporting.memory import seed_reporting_memory; print(seed_reporting_memory())"

demo-cognee: db-init db-seed
	@echo "Seeding Cognee advisory memory for hackathon demo..."
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.fraud seed-memory --case-id case_001
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.anomaly seed-memory --case-id case_001
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -m risk_intelligence_ai.interfaces.cli.forecast seed-memory
	COGNEE_ENABLED=true CACHING=false \
		$(PYTHON) -c "from risk_intelligence_ai.contexts.reporting.memory import seed_reporting_memory; seed_reporting_memory()"
	@echo ""
	@echo "Demo ready:"
	@echo "  1. Set COGNEE_ENABLED=true in .env"
	@echo "  2. make api  (http://localhost:$(API_PORT))"
	@echo "  3. testing-console: npm run dev"
	@echo "  4. Settings -> verify Cognee ON -> Seed demo memory if needed"
	@echo "  5. Run case_001 workflow, approve, re-run similar case to see recall"

API_PORT ?= 8001

api:
	$(VENV)/bin/uvicorn risk_intelligence_ai.interfaces.api.app:app --reload --host 0.0.0.0 --port $(API_PORT)
