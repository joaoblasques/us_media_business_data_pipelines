variable "project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "project_name" {
  description = "Project name prefix"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
}

variable "network" {
  description = "VPC network name"
  type        = string
}

variable "subnetwork" {
  description = "Subnet name"
  type        = string
}

variable "node_zones" {
  description = "Zones for cluster nodes"
  type        = list(string)
}

variable "release_channel" {
  description = "GKE release channel"
  type        = string
  default     = "REGULAR"
}

# Airflow node pool
variable "airflow_node_count" { 
  description = "Initial node count for Airflow pool"
  type        = number
  default     = 2
}

variable "airflow_min_nodes" { 
  description = "Minimum nodes for Airflow pool"
  type        = number
  default     = 1
}

variable "airflow_max_nodes" { 
  description = "Maximum nodes for Airflow pool"
  type        = number
  default     = 5
}

variable "airflow_machine_type" {
  description = "Machine type for Airflow nodes"
  type        = string
  default     = "n2-standard-4"
}

# API node pool
variable "api_node_count" { 
  description = "Initial node count for API pool"
  type        = number
  default     = 2
}

variable "api_min_nodes" { 
  description = "Minimum nodes for API pool"
  type        = number
  default     = 2
}

variable "api_max_nodes" { 
  description = "Maximum nodes for API pool"
  type        = number
  default     = 10
}

variable "api_machine_type" {
  description = "Machine type for API nodes"
  type        = string
  default     = "n2-standard-2"
}

variable "labels" {
  description = "Labels to apply to resources"
  type        = map(string)
  default     = {}
}
