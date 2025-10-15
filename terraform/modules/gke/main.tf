# GKE Cluster
resource "google_container_cluster" "primary" {
  name     = "${var.project_name}-gke"
  location = var.region
  project  = var.project_id

  # Regional cluster for HA
  node_locations = var.node_zones

  # Remove default node pool
  remove_default_node_pool = true
  initial_node_count       = 1

  # Network config
  network    = var.network
  subnetwork = var.subnetwork

  ip_allocation_policy {
    cluster_secondary_range_name  = "gke-pods"
    services_secondary_range_name = "gke-services"
  }

  # Private cluster config
  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = "172.16.0.0/28"
  }

  # Master authorized networks
  master_authorized_networks_config {
    cidr_blocks {
      cidr_block   = "0.0.0.0/0"
      display_name = "All"
    }
  }

  # Workload Identity
  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  # Add-ons
  addons_config {
    http_load_balancing {
      disabled = false
    }
    horizontal_pod_autoscaling {
      disabled = false
    }
    gce_persistent_disk_csi_driver_config {
      enabled = true
    }
  }

  # Logging & Monitoring
  logging_service    = "logging.googleapis.com/kubernetes"
  monitoring_service = "monitoring.googleapis.com/kubernetes"

  # Maintenance window
  maintenance_policy {
    daily_maintenance_window {
      start_time = "03:00"
    }
  }

  # Security
  release_channel {
    channel = var.release_channel
  }

  resource_labels = var.labels
}

# Node Pool: Airflow/Orchestration
resource "google_container_node_pool" "airflow" {
  name       = "airflow-pool"
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = var.airflow_node_count

  autoscaling {
    min_node_count = var.airflow_min_nodes
    max_node_count = var.airflow_max_nodes
  }

  node_config {
    machine_type = var.airflow_machine_type
    disk_size_gb = 100
    disk_type    = "pd-standard"

    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]

    labels = merge(var.labels, {
      workload = "airflow"
      node_pool = "airflow"
    })

    taint {
      key    = "workload"
      value  = "airflow"
      effect = "NO_SCHEDULE"
    }

    workload_metadata_config {
      mode = "GKE_METADATA"
    }

    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }
}

# Node Pool: APIs
resource "google_container_node_pool" "apis" {
  name       = "api-pool"
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = var.api_node_count

  autoscaling {
    min_node_count = var.api_min_nodes
    max_node_count = var.api_max_nodes
  }

  node_config {
    machine_type = var.api_machine_type
    disk_size_gb = 50
    disk_type    = "pd-ssd"

    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]

    labels = merge(var.labels, {
      workload = "api"
      node_pool = "api"
    })

    workload_metadata_config {
      mode = "GKE_METADATA"
    }

    shielded_instance_config {
      enable_secure_boot          = true
      enable_integrity_monitoring = true
    }
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }
}

# Node Pool: Monitoring
resource "google_container_node_pool" "monitoring" {
  name       = "monitoring-pool"
  location   = var.region
  cluster    = google_container_cluster.primary.name
  node_count = 1

  autoscaling {
    min_node_count = 1
    max_node_count = 3
  }

  node_config {
    machine_type = "e2-medium"
    disk_size_gb = 50
    disk_type    = "pd-standard"

    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]

    labels = merge(var.labels, {
      workload = "monitoring"
      node_pool = "monitoring"
    })

    workload_metadata_config {
      mode = "GKE_METADATA"
    }
  }

  management {
    auto_repair  = true
    auto_upgrade = true
  }
}
