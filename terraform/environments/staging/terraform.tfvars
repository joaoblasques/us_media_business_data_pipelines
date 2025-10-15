# Project Configuration
project_id   = "your-company-dataplatform-staging"
project_name = "dataplatform"
environment  = "staging"
region       = "us-central1"
node_zones   = ["us-central1-a", "us-central1-b", "us-central1-c"]

# GKE Configuration - Staging (production-like sizing)
gke_release_channel = "REGULAR"

# Airflow Pool - Staging
airflow_node_count   = 2
airflow_min_nodes    = 2
airflow_max_nodes    = 5
airflow_machine_type = "n2-standard-4"  # Production-like

# API Pool - Staging
api_node_count    = 2
api_min_nodes     = 2
api_max_nodes     = 8
api_machine_type  = "n2-standard-2"

# Database Configuration - Staging (production-like)
db_tier                = "db-custom-2-7680"  # 2 vCPU, 7.68 GB
db_availability_type   = "REGIONAL"          # HA for testing
db_deletion_protection = true                # Protect data

# Feature Flags
enable_monitoring_stack = true
enable_dataflow_prime   = true  # Test premium features

# Labels
labels = {
  cost_center = "engineering"
  team        = "data-platform"
  owner       = "data-engineering-team"
}

# Secrets (use Secret Manager!)
airflow_db_password = "staging-password-change-me"  # TODO: Use Secret Manager
