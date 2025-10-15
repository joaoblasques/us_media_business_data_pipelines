terraform {
  backend "gcs" {
    bucket = "terraform-state-dataplatform-prod"
    prefix = "terraform/state"
  }
}
