variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for all resources"
  type        = string
  default     = "europe-west2"
}

variable "allow_unauthenticated" {
  description = "Whether to allow unauthenticated invocations of the Cloud Run service"
  type        = bool
  default     = false
}
