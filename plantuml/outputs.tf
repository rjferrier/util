output "service_url" {
  description = "URL of the deployed Cloud Run PlantUML service"
  value       = google_cloud_run_v2_service.plantuml.uri
}

output "artifact_registry_repository" {
  description = "Full path of the Artifact Registry repository"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.plantuml.repository_id}"
}
