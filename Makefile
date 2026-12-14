.PHONY: help env build up down logs ps test test-python test-java test-integration tf-validate helm-lint demo clean

SHELL := /bin/bash
COMPOSE := docker compose

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

env: ## Create .env from .env.example if missing
	@if [ ! -f .env ]; then cp .env.example .env && echo "Created .env from .env.example"; else echo ".env already exists"; fi

build: env ## Build all Docker images
	$(COMPOSE) build

up: env ## Start the complete Sentinel Ops local stack
	$(COMPOSE) up -d --build

down: ## Stop the stack while preserving persistent volumes
	$(COMPOSE) down

clean: ## Stop stack and remove local volumes (destructive)
	$(COMPOSE) down -v

ps: ## Show running container status
	$(COMPOSE) ps

logs: ## Tail container logs
	$(COMPOSE) logs -f --tail=100

test-python: ## Run Python unit tests for AI Triage, Brain API, and Brain Worker
	python -m pytest ai-triage/tests services/brain-api/tests services/brain-worker/tests -v

test-java: ## Run Java JUnit tests for Sentinel Gateway
	cd services/gateway && mvn test

test-integration: ## Run integration tests against the running local stack
	python -m pytest tests/integration -v

test: test-python test-java ## Run all unit tests

tf-validate: ## Format-check and validate Terraform modules and environments
	for dir in infra/bootstrap infra/envs/dev infra/envs/prod; do \
		echo "Validating $$dir..."; \
		terraform -chdir=$$dir fmt -check -recursive; \
		terraform -chdir=$$dir init -backend=false; \
		terraform -chdir=$$dir validate; \
	done

helm-lint: ## Lint and template-validate Helm charts
	helm lint charts/gateway -f charts/gateway/values-dev.yaml
	helm lint charts/gateway -f charts/gateway/values-prod.yaml
	helm lint charts/brain -f charts/brain/values-dev.yaml
	helm lint charts/brain -f charts/brain/values-prod.yaml
	helm template sentinel-gateway charts/gateway -f charts/gateway/values-dev.yaml > /dev/null
	helm template sentinel-brain charts/brain -f charts/brain/values-dev.yaml > /dev/null

demo: ## Run end-to-end local demonstration script
	bash scripts/demo.sh
