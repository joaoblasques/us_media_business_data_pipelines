variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "project_name" {
  description = "Project name prefix (will be suffixed with env)"
  type        = string
  default     = "dataplatform"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "region" {
  description = "GCP region"
  type        = string
}

variable "node_zones" {
  description = "Zones for GKE nodes"
  type        = list(string)
}

# GKE Configuration
variable "gke_release_channel" {
  description = "GKE release channel"
  type        = string
  default     = "REGULAR"
}

variable "airflow_node_count" {
  description = "Initial node count for Airflow pool"
  type        = number
}

variable "airflow_min_nodes" {
  description = "Minimum nodes for Airflow pool"
  type        = number
}

variable "airflow_max_nodes" {
  description = "Maximum nodes for Airflow pool"
  type        = number
}

variable "airflow_machine_type" {
  description = "Machine type for Airflow nodes"
  type        = string
}

variable "api_node_count" {
  description = "Initial node count for API pool"
  type        = number
}

variable "api_min_nodes" {
  description = "Minimum nodes for API pool"
  type        = number
}

variable "api_max_nodes" {
  description = "Maximum nodes for API pool"
  type        = number
}

variable "api_machine_type" {
  description = "Machine type for API nodes"
  type        = string
}

# Database Configuration
variable "db_tier" {
  description = "Cloud SQL tier"
  type        = string
}

variable "db_availability_type" {
  description = "Cloud SQL availability (ZONAL or REGIONAL)"
  type        = string
}

variable "db_deletion_protection" {
  description = "Enable deletion protection for databases"
  type        = bool
}

variable "airflow_db_password" {
  description = "Password for Airflow database"
  type        = string
  sensitive   = true
}

# Networking
variable "gke_subnet_cidr" {
  description = "CIDR for GKE nodes subnet"
  type        = string
  default     = "10.0.0.0/20"
}

variable "gke_pods_cidr" {
  description = "CIDR for GKE pods"
  type        = string
  default     = "10.4.0.0/14"
}

variable "gke_services_cidr" {
  description = "CIDR for GKE services"
  type        = string
  default     = "10.8.0.0/20"
}

# Feature Flags
variable "enable_monitoring_stack" {
  description = "Deploy Prometheus/Grafana stack"
  type        = bool
  default     = true
}

variable "enable_dataflow_prime" {
  description = "Enable Dataflow Prime features"
  type        = bool
  default     = false
}

# Tags
variable "labels" {
  description = "Common labels for all resources"
  type        = map(string)
  default     = {}
}
