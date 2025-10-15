output "service_account_email" {
  description = "Dataflow service account email"
  value       = google_service_account.dataflow.email
}

output "temp_bucket_name" {
  description = "Dataflow temp bucket name"
  value       = google_storage_bucket.dataflow_temp.name
}

output "templates_bucket_name" {
  description = "Dataflow templates bucket name"
  value       = google_storage_bucket.dataflow_templates.name
}

output "bigquery_dataset_id" {
  description = "BigQuery dataset ID for processed data"
  value       = google_bigquery_dataset.processed.dataset_id
}
