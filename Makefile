# =============================================================
#  DZ.IT - convenience Makefile
#
#  Short, memorable commands wrapping the longer docker / python
#  incantations. Discover everything via `make help`.
# =============================================================

# ── Config (override with `make IMG_TAG=v1 build`) ──────────
IMG_BACKEND  ?= dz-it-jobs-backend
IMG_FRONTEND ?= dz-it-jobs-frontend
IMG_TAG      ?= latest

# Force bash so `&&`-chains and conditionals behave predictably.
SHELL := /bin/bash

# .PHONY tells make these targets are NOT files - prevents
# weirdness if a folder named "build" ever appears.
.PHONY: help install install-frontend run-backend run-frontend run-ollama \
        scrape clean-data enrich aggregate index lint typecheck \
        eval eval-fast build build-backend build-frontend \
        up up-llm down logs ps shell-backend shell-frontend test \
        clean-pyc clean-docker

# ── Default target ──────────────────────────────────────────
.DEFAULT_GOAL := help

help:           ## Show this help message
	@echo ""
	@echo "DZ.IT - available commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
	  | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "Override defaults via env vars, e.g.  make IMG_TAG=v1.0 build"
	@echo ""

# ─────────────────────────────────────────────────────────────
#  Local development (host Python + Node)
# ─────────────────────────────────────────────────────────────
install:        ## Install all Python deps (root + backend)
	pip install -r requirements.txt
	pip install -r backend/requirements.txt
	@echo "Done. For scrapers also run:  playwright install chromium"

install-frontend: ## npm install for the React app
	cd frontend && npm install

run-backend:    ## Start uvicorn locally on :8000 (no docker)
	cd backend && uvicorn main:app --reload --port 8000

run-frontend:   ## Start Vite dev server locally on :5173
	cd frontend && npm run dev

run-ollama:     ## Start a host-installed Ollama daemon
	ollama serve

# ─────────────────────────────────────────────────────────────
#  Data pipeline
# ─────────────────────────────────────────────────────────────
scrape:         ## Run every scraper (Playwright + Telethon)
	python scripts/run_all_scrapers.py

clean-data:     ## Merge + dedup raw scrapes into algeria_it_jobs_merged.json
	python scripts/processing/merge_clean.py

enrich:         ## Local-LLM enrichment (~50-70 min, needs Ollama)
	python scripts/processing/nlp_enrich.py

aggregate:      ## Build the 10 dashboard JSONs
	python -m notebooks.lib.dashboard_aggregates

index:          ## Build the RAG vector index (~3-5 min)
	cd backend && python -m services.chatbot.index_builder

# ─────────────────────────────────────────────────────────────
#  Quality checks
# ─────────────────────────────────────────────────────────────
lint:           ## Ruff lint over scripts + backend (non-blocking)
	ruff check scripts backend --output-format=concise || true

typecheck:      ## TypeScript strict check on the front end
	cd frontend && npm run typecheck

eval:           ## Full 121-question RAG benchmark (needs Ollama)
	cd backend && python -m services.chatbot.eval

eval-fast:      ## Retrieval-only smoke test (10 Qs, no LLM)
	cd backend && python -m services.chatbot.eval --retrieval-only --limit 10

# ─────────────────────────────────────────────────────────────
#  Docker
# ─────────────────────────────────────────────────────────────
build: build-backend build-frontend  ## Build both images

build-backend:  ## Build the FastAPI image
	docker build -t $(IMG_BACKEND):$(IMG_TAG) -f Dockerfile .

build-frontend: ## Build the React + nginx image
	docker build -t $(IMG_FRONTEND):$(IMG_TAG) -f frontend/Dockerfile frontend

up:             ## docker compose up (backend + frontend only)
	docker compose up --build -d
	@echo ""
	@echo "Backend  : http://localhost:8000/docs"
	@echo "Frontend : http://localhost:5173"

up-llm:         ## docker compose up + Ollama service
	docker compose --profile llm up --build -d

down:           ## Stop and remove all containers
	docker compose --profile llm down

logs:           ## Tail logs from all services
	docker compose --profile llm logs -f --tail=100

ps:             ## Show running containers
	docker compose ps

shell-backend:  ## Exec a bash shell inside the backend container
	docker compose exec backend /bin/bash

shell-frontend: ## Exec a sh shell inside the frontend container (nginx alpine)
	docker compose exec frontend /bin/sh

test:           ## Quick CI-equivalent smoke test (no docker)
	$(MAKE) eval-fast
	$(MAKE) typecheck

# ─────────────────────────────────────────────────────────────
#  Cleanup
# ─────────────────────────────────────────────────────────────
clean-pyc:      ## Delete every __pycache__ and .pyc
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

clean-docker:   ## Stop containers + delete images + dangling volumes
	docker compose --profile llm down -v
	-docker image rm $(IMG_BACKEND):$(IMG_TAG) $(IMG_FRONTEND):$(IMG_TAG) 2>/dev/null
	docker system prune -f
