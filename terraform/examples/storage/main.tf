terraform {
  required_version = ">= 1.9"

  required_providers {
    juju = {
      source  = "juju/juju"
      version = ">= 1.0"
    }
  }
}

provider "juju" {}

module "mimir" {
  source = "../.."

  model_uuid    = var.model_uuid
  channel       = var.channel
  anti_affinity = false
  workers       = { all = {} }

  s3_bucket     = var.s3_bucket
  s3_endpoint   = var.storage_mode == "microceph" ? var.s3_endpoint : null
  s3_access_key = var.storage_mode == "microceph" ? var.s3_access_key : null
  s3_secret_key = var.storage_mode == "microceph" ? var.s3_secret_key : null
}

resource "juju_integration" "in_model" {
  count      = var.storage_mode == "seaweedfs" ? 1 : 0
  model_uuid = var.model_uuid

  application {
    name     = var.provider_app_name
    endpoint = "s3-credentials"
  }

  application {
    name     = module.mimir.app_names.mimir_coordinator
    endpoint = module.mimir.requires.s3
  }
}

resource "juju_integration" "offer" {
  count      = var.storage_mode == "offer" ? 1 : 0
  model_uuid = var.model_uuid

  application {
    offer_url = var.offer_url
  }

  application {
    name     = module.mimir.app_names.mimir_coordinator
    endpoint = module.mimir.requires.s3
  }
}

output "mimir_app_names" {
  value = module.mimir.app_names
}
