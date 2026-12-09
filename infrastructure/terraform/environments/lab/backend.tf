terraform {
  backend "s3" {
    bucket       = "mogo-tfstate-209308108494"
    key          = "lab/terraform.tfstate"
    region       = "ap-southeast-2"
    encrypt      = true
    use_lockfile = true
  }
}