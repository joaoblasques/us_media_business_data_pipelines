output "gke_cluster_name" {
  description = "GKE cluster name"
  value       = module.gke.cluster_name
}

output "gke_cluster_endpoint" {
  description = "GKE cluster endpoint"
  value       = module.gke.cluster_endpoint
  sensitive   = true
}

output "dataflow_service_account" {
  description = "Dataflow service account email"
  value       = module.dataflow.service_account_email
}

output "dataflow_temp_bucket" {
  description = "Dataflow temp bucket"
  value       = module.dataflow.temp_bucket_name
}

output "dataflow_templates_bucket" {
  description = "Dataflow templates bucket"
  value       = module.dataflow.templates_bucket_name
}

output "cloudsql_instance_name" {
  description = "Cloud SQL instance name"
  value       = module.databases.airflow_db_instance_name
}

output "cloudsql_connection_name" {
  description = "Cloud SQL connection name"
  value       = module.databases.airflow_db_connection_name
}

output "vpc_network_name" {
  description = "VPC network name"
  value       = module.networking.network_name
}
