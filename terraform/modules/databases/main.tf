# Cloud SQL for Airflow metadata
resource "google_sql_database_instance" "airflow" {
  name             = "${var.project_name}-airflow-db"
  database_version = "POSTGRES_15"
  region           = var.region
  project          = var.project_id

  settings {
    tier              = var.db_tier
    availability_type = var.db_availability_type
    disk_size         = 20
    disk_type         = "PD_SSD"

    backup_configuration {
      enabled                        = true
      start_time                     = "02:00"
      point_in_time_recovery_enabled = true
      transaction_log_retention_days = 7
    }

    ip_configuration {
      ipv4_enabled    = false
      private_network = var.network_id
    }

    database_flags {
      name  = "max_connections"
      value = "200"
    }

    user_labels = var.labels
  }

  deletion_protection = var.db_deletion_protection
}

resource "google_sql_database" "airflow" {
  name     = "airflow"
  instance = google_sql_database_instance.airflow.name
  project  = var.project_id
}

resource "google_sql_user" "airflow" {
  name     = "airflow"
  instance = google_sql_database_instance.airflow.name
  password = var.airflow_db_password
  project  = var.project_id
}

# Redis for Airflow Celery
resource "google_redis_instance" "airflow" {
  name               = "${var.project_name}-airflow-redis"
  tier               = "STANDARD_HA"
  memory_size_gb     = 1
  region             = var.region
  project            = var.project_id
  authorized_network = var.network_id
  
  redis_version = "REDIS_7_0"
  labels        = var.labels
}
