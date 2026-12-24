COMPOSE ?= docker compose
RUN = $(COMPOSE) run --rm --no-deps app
CLI = $(RUN) python -m vietraglab.cli
ifeq ($(OS),Windows_NT)
UV ?= py -m uv
else
UV ?= uv
endif

.PHONY: sync lint build up down status logs config test smoke docker-repair
sync:
	$(UV) sync --extra all --dev

lint:
	$(UV) run ruff check src eval/scripts tests

build:
	$(COMPOSE) build app

up:
	$(COMPOSE) up -d --wait elasticsearch

# Deliberately retain ES data and model-cache volumes.
down:
	$(COMPOSE) down

status:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs --tail=100 elasticsearch

# --quiet validates without printing credentials from env_file.
config:
	$(COMPOSE) config --quiet

test:
	$(RUN) python -c "import torch, sentence_transformers, cohere, openai, elasticsearch; print('Runtime imports OK; torch=' + torch.__version__)"
	$(RUN) python -m unittest discover -s tests -v

smoke: up
	$(RUN) python eval/scripts/validation/docker_smoke.py --elasticsearch-url http://elasticsearch:9200

docker-repair:
	powershell -NoProfile -ExecutionPolicy Bypass -File docker/repair-desktop-runtime.ps1
