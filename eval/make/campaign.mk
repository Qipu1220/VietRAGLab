# Local offline campaigns; no Docker startup or paid preparation is implicit.
CAMPAIGN_PYTHON ?= .venv/bin/python
CAMPAIGN_CONFIG ?= eval/configs/research-campaign.json
CAMPAIGN_OUTPUT_ROOT ?= eval/outputs/campaigns
CAMPAIGN_DIR ?= $(CAMPAIGN_OUTPUT_ROOT)/retrieval-ablation-2026-10-10-v3
CAMPAIGN_ASSETS ?= eval/configs/research-assets.local.json
CAMPAIGN_DATASET ?=
CAMPAIGN_METHOD ?=
CAMPAIGN_PLAN_DIR ?= eval/plans/retrieval-ablation-2026-10-10

.PHONY: campaign-plan campaign-run campaign-summary campaign-status campaign-inventory
campaign-inventory:
	PYTHONPATH=src $(CAMPAIGN_PYTHON) -m vietraglab.evaluation.campaign_inventory --config "$(CAMPAIGN_CONFIG)" --output-dir "$(CAMPAIGN_PLAN_DIR)"

campaign-plan:
	PYTHONPATH=src $(CAMPAIGN_PYTHON) -m vietraglab.evaluation.experiment_campaign plan --config "$(CAMPAIGN_CONFIG)" --output-root "$(CAMPAIGN_OUTPUT_ROOT)"

campaign-run:
	PYTHONPATH=src $(CAMPAIGN_PYTHON) -m vietraglab.evaluation.experiment_campaign run --campaign "$(CAMPAIGN_DIR)" --assets "$(CAMPAIGN_ASSETS)" $(if $(strip $(CAMPAIGN_DATASET)),--dataset "$(CAMPAIGN_DATASET)",) $(if $(strip $(CAMPAIGN_METHOD)),--method "$(CAMPAIGN_METHOD)",)

campaign-summary:
	PYTHONPATH=src $(CAMPAIGN_PYTHON) -m vietraglab.evaluation.experiment_campaign summary --campaign "$(CAMPAIGN_DIR)"

campaign-status:
	PYTHONPATH=src $(CAMPAIGN_PYTHON) -m vietraglab.evaluation.experiment_campaign status --campaign "$(CAMPAIGN_DIR)"
