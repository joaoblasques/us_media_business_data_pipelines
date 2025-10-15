terraform {
  required_version = ">= 1.5"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

locals {
  env_name     = "${var.project_name}-${var.environment}"
  common_labels = merge(var.labels, {
    environment = var.environment
    managed_by  = "terraform"
    project     = var.project_name
  })
}

# Networking Module
module "networking" {
  source = "../../modules/networking"

  project_id   = var.project_id
  project_name = local.env_name
  region       = var.region

  gke_subnet_cidr    = var.gke_subnet_cidr
  gke_pods_cidr      = var.gke_pods_cidr
  gke_services_cidr  = var.gke_services_cidr

  labels = local.common_labels
}

# GKE Module
module "gke" {
  source = "../../modules/gke"

  project_id   = var.project_id
  project_name = local.env_name
  region       = var.region
  environment  = var.environment
  network      = module.networking.network_name
  subnetwork   = module.networking.gke_subnet_name

  node_zones        = var.node_zones
  release_channel   = var.gke_release_channel

  # Airflow pool
  airflow_node_count    = var.airflow_node_count
  airflow_min_nodes     = var.airflow_min_nodes
  airflow_max_nodes     = var.airflow_max_nodes
  airflow_machine_type  = var.airflow_machine_type

  # API pool
  api_node_count    = var.api_node_count
  api_min_nodes     = var.api_min_nodes
  api_max_nodes     = var.api_max_nodes
  api_machine_type  = var.api_machine_type

  labels = local.common_labels

  depends_on = [module.networking]
}

# Dataflow Module
module "dataflow" {
  source = "../../modules/dataflow"

  project_id   = var.project_id
  project_name = local.env_name
  region       = var.region
  environment  = var.environment

  enable_dataflow_prime = var.enable_dataflow_prime

  labels = local.common_labels
}

# Databases Module
module "databases" {
  source = "../../modules/databases"

  project_id   = var.project_id
  project_name = local.env_name
  region       = var.region
  environment  = var.environment
  network_id   = module.networking.network_id

  db_tier                 = var.db_tier
  db_availability_type    = var.db_availability_type
  db_deletion_protection  = var.db_deletion_protection
  airflow_db_password     = var.airflow_db_password

  labels = local.common_labels

  depends_on = [module.networking]
}

# Monitoring Module
module "monitoring" {
  source = "../../modules/monitoring"
  count  = var.enable_monitoring_stack ? 1 : 0

  project_id   = var.project_id
  project_name = local.env_name
  region       = var.region
  environment  = var.environment

  labels = local.common_labels
}
