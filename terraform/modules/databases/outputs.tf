output "airflow_db_instance_name" {
  description = "Cloud SQL instance name"
  value       = google_sql_database_instance.airflow.name
}

output "airflow_db_connection_name" {
  description = "Cloud SQL connection name"
  value       = google_sql_database_instance.airflow.connection_name
}

output "airflow_db_private_ip" {
  description = "Cloud SQL private IP"
  value       = google_sql_database_instance.airflow.private_ip_address
}

output "redis_host" {
  description = "Redis host"
  value       = google_redis_instance.airflow.host
}

output "redis_port" {
  description = "Redis port"
  value       = google_redis_instance.airflow.port
}
