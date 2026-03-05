# =============================================================================
# PlantUML Cloud Run Service — Makefile
# =============================================================================
#
# Targets:
#   make          # Full deploy: init → registry → build → redeploy → apply
#   make init     # Enable GCP APIs and create Artifact Registry
#   make build    # Build and push Docker image; force new Cloud Run revision
#   make redeploy # Force a new Cloud Run revision from existing image
#   make apply    # Terraform apply (full, no image build)
#   make url      # Print the service URL
#
# NOTE: Cloud Run does NOT automatically redeploy when a :latest image is
# re-pushed. 'make build' runs 'make redeploy' to ensure the new image is live.
# =============================================================================

# Read config from terraform.tfvars
PROJECT_ID := $(shell grep 'project_id' terraform.tfvars | sed 's/.*= *"\(.*\)"/\1/')
REGION     := $(shell grep 'region'     terraform.tfvars | sed 's/.*= *"\(.*\)"/\1/')
IMAGE      := $(REGION)-docker.pkg.dev/$(PROJECT_ID)/plantuml/plantuml:latest

.PHONY: all init build redeploy apply url

all: init build apply

# ---------------------------------------------------------------------------
# Initialise Terraform and provision APIs + Artifact Registry
# ---------------------------------------------------------------------------
init:
	@echo "==> Initialising Terraform..."
	terraform init
	@echo "==> Provisioning APIs and Artifact Registry..."
	terraform apply -auto-approve \
		-target=google_project_service.apis \
		-target=google_artifact_registry_repository.plantuml
	@echo "==> Artifact Registry ready."

# ---------------------------------------------------------------------------
# Build the Docker image via Cloud Build and force a new Cloud Run revision
# ---------------------------------------------------------------------------
build:
	@echo "==> Building and pushing Docker image via Cloud Build..."
	gcloud builds submit . \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--tag=$(IMAGE) \
		--timeout=1200
	@echo "==> Image pushed: $(IMAGE)"
	$(MAKE) redeploy

# ---------------------------------------------------------------------------
# Force a new Cloud Run revision to pick up the latest image
# ---------------------------------------------------------------------------
redeploy:
	@echo "==> Forcing new Cloud Run revision..."
	gcloud run services update plantuml \
		--project=$(PROJECT_ID) \
		--region=$(REGION) \
		--image=$(IMAGE)
	@echo "==> New revision live."

# ---------------------------------------------------------------------------
# Full Terraform apply (infra changes only, no image rebuild)
# ---------------------------------------------------------------------------
apply:
	@echo "==> Applying full Terraform configuration..."
	terraform init
	terraform apply -auto-approve

# ---------------------------------------------------------------------------
# Print the deployed service URL
# ---------------------------------------------------------------------------
url:
	@terraform output -raw service_url
	@echo
