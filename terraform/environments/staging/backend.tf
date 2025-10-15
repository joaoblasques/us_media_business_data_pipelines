terraform {
  backend "gcs" {
    bucket = "terraform-state-dataplatform-staging"
    prefix = "terraform/state"
  }
}
