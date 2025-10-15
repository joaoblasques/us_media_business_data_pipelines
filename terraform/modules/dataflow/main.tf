# Service Account for Dataflow
resource "google_service_account" "dataflow" {
  account_id   = "${var.project_name}-dataflow"
  display_name = "Dataflow Service Account"
  project      = var.project_id
}

# IAM roles for Dataflow SA
resource "google_project_iam_member" "dataflow_worker" {
  project = var.project_id
  role    = "roles/dataflow.worker"
  member  = "serviceAccount:${google_service_account.dataflow.email}"
}

resource "google_project_iam_member" "dataflow_bigquery" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.dataflow.email}"
}

resource "google_project_iam_member" "dataflow_storage" {
  project = var.project_id
  role    = "roles/storage.objectAdmin"
  member  = "serviceAccount:${google_service_account.dataflow.email}"
}

# Buckets for Dataflow
resource "google_storage_bucket" "dataflow_temp" {
  name          = "${var.project_name}-dataflow-temp"
  location      = var.region
  project       = var.project_id
  force_destroy = false

  lifecycle_rule {
    condition {
      age = 7
    }
    action {
      type = "Delete"
    }
  }

  uniform_bucket_level_access = true
  labels                      = var.labels
}

resource "google_storage_bucket" "dataflow_templates" {
  name          = "${var.project_name}-dataflow-templates"
  location      = var.region
  project       = var.project_id
  force_destroy = false

  uniform_bucket_level_access = true
  labels                      = var.labels
}

# BigQuery dataset for outputs
resource "google_bigquery_dataset" "processed" {
  dataset_id = "processed_data"
  project    = var.project_id
  location   = var.region

  delete_contents_on_destroy = false
  labels                     = var.labels
}
