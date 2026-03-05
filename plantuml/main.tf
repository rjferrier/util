# -----------------------------------------------------------------------------
# PlantUML Cloud Run Service — Terraform Configuration
# -----------------------------------------------------------------------------
#
# Provisions:
#   - Required GCP API enablement
#   - Artifact Registry repository for Docker images
#   - Cloud Run service running the PlantUML renderer
#   - IAM policy for invocation (unauthenticated access optional)
#
# Prerequisites:
#   - The container image must be built and pushed to Artifact Registry before
#     the Cloud Run service can be created. See deploy.sh.
# -----------------------------------------------------------------------------

terraform {
  required_version = ">= 1.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ---------------------
# Enable required APIs
# ---------------------

resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
  ])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# ---------------------
# Artifact Registry
# ---------------------

resource "google_artifact_registry_repository" "plantuml" {
  location      = var.region
  repository_id = "plantuml"
  format        = "DOCKER"
  description   = "PlantUML renderer Docker images"

  depends_on = [google_project_service.apis]
}

# ---------------------
# Cloud Run Service
# ---------------------

resource "google_cloud_run_v2_service" "plantuml" {
  name     = "plantuml"
  location = var.region

  template {
    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/plantuml/plantuml:latest"

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }

      # Startup probe — Java can be slow to initialise
      startup_probe {
        http_get {
          path = "/health"
        }
        initial_delay_seconds = 5
        period_seconds        = 5
        failure_threshold     = 10
      }
    }

    scaling {
      min_instance_count = 0
      max_instance_count = 3
    }

    timeout = "120s"
  }

  depends_on = [google_artifact_registry_repository.plantuml]
}

# ---------------------
# IAM — Invoker access
# ---------------------

resource "google_cloud_run_v2_service_iam_member" "invoker" {
  count = var.allow_unauthenticated ? 1 : 0

  project  = var.project_id
  location = google_cloud_run_v2_service.plantuml.location
  name     = google_cloud_run_v2_service.plantuml.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
