output "cluster_name" {
  value = google_container_cluster.blog.name
}

output "cluster_zone" {
  value = google_container_cluster.blog.location
}

output "bucket" {
  value = google_storage_bucket.media.name
}

output "registry" {
  description = "Prefijo de las imágenes en Artifact Registry."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.blog.repository_id}"
}

output "get_credentials" {
  description = "Comando para configurar kubectl."
  value       = "gcloud container clusters get-credentials ${google_container_cluster.blog.name} --zone ${google_container_cluster.blog.location} --project ${var.project_id}"
}
