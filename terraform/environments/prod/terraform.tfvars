# Project Configuration
project_id   = "your-company-dataplatform-prod"
project_name = "dataplatform"
environment  = "prod"
region       = "us-central1"
node_zones   = ["us-central1-a", "us-central1-b", "us-central1-c"]

# GKE Configuration - Production
gke_release_channel = "REGULAR"

# Airflow Pool - Production (high availability)
airflow_node_count   = 3
airflow_min_nodes    = 3
airflow_max_nodes    = 10
airflow_machine_type = "n2-standard-8"  # Larger for production

# API Pool - Production (scalable)
api_node_count    = 3
api_min_nodes     = 3
api_max_nodes     = 20
api_machine_type  = "n2-standard-4"

# Database Configuration - Production (HA, performant)
db_tier                = "db-custom-4-15360"  # 4 vCPU, 15 GB
db_availability_type   = "REGIONAL"           # High availability
db_deletion_protection = true                 # Prevent accidental deletion

# Feature Flags
enable_monitoring_stack = true
enable_dataflow_prime   = true  # Premium features for prod

# Labels
labels = {
  cost_center = "engineering"
  team        = "data-platform"
  owner       = "data-engineering-team"
  criticality = "high"
}

# Secrets (MUST use Secret Manager in production!)
airflow_db_password = ""  # Load from Secret Manager
