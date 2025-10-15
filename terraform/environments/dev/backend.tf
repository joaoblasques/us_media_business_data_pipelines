terraform {
  backend "gcs" {
    bucket = "terraform-state-dataplatform-dev"
    prefix = "terraform/state"
  }
}
