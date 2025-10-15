# Project Configuration
project_id   = "your-company-dataplatform-dev"
project_name = "dataplatform"
environment  = "dev"
region       = "us-central1"
node_zones   = ["us-central1-a", "us-central1-b", "us-central1-c"]

# GKE Configuration - Dev (smaller, cost-optimized)
gke_release_channel = "REGULAR"

# Airflow Pool - Dev
airflow_node_count   = 1
airflow_min_nodes    = 1
airflow_max_nodes    = 3
airflow_machine_type = "n2-standard-2"  # Smaller for dev

# API Pool - Dev
api_node_count    = 1
api_min_nodes     = 1
api_max_nodes     = 5
api_machine_type  = "n2-standard-2"  # Smaller for dev

# Database Configuration - Dev
db_tier                = "db-g1-small"  # Smallest tier
db_availability_type   = "ZONAL"        # Single zone for cost
db_deletion_protection = false          # Allow deletion in dev

# Feature Flags
enable_monitoring_stack = true
enable_dataflow_prime   = false

# Labels
labels = {
  cost_center = "engineering"
  team        = "data-platform"
  owner       = "data-engineering-team"
}

# Secrets (IMPORTANT: Move to Secret Manager in production!)
airflow_db_password = "dev-password-change-me"
