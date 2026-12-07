mock_provider "juju" {}

variables {
  model_uuid = "00000000-0000-0000-0000-000000000000"
}

run "microceph" {
  command = plan

  variables {
    storage_mode  = "microceph"
    s3_endpoint   = "http://s3.example.com"
    s3_access_key = "test-access-key"
    s3_secret_key = "test-secret-key"
  }

  assert {
    condition     = output.mimir_app_names.mimir_s3_integrator == "mimir-s3-integrator"
    error_message = "The MicroCeph scenario must deploy an s3-integrator."
  }

  assert {
    condition     = length(juju_integration.in_model) == 0 && length(juju_integration.offer) == 0
    error_message = "The MicroCeph scenario must not deploy a direct storage integration."
  }
}

run "seaweedfs_in_model" {
  command = plan

  variables {
    storage_mode      = "seaweedfs"
    provider_app_name = "my-seaweedfs"
  }

  assert {
    condition     = !contains(keys(output.mimir_app_names), "mimir_s3_integrator") && length(juju_integration.in_model) == 1 && length(juju_integration.offer) == 0
    error_message = "The in-model scenario must deploy only the direct integration."
  }

  assert {
    condition     = contains([for app in juju_integration.in_model[0].application : "${app.name}:${app.endpoint}"], "my-seaweedfs:s3-credentials") && contains([for app in juju_integration.in_model[0].application : "${app.name}:${app.endpoint}"], "mimir:s3")
    error_message = "The in-model scenario must connect SeaweedFS to the Mimir coordinator."
  }
}

run "seaweedfs_offer" {
  command = plan

  variables {
    storage_mode = "offer"
    offer_url    = "admin/storage.seaweedfs"
  }

  assert {
    condition     = !contains(keys(output.mimir_app_names), "mimir_s3_integrator") && length(juju_integration.in_model) == 0 && length(juju_integration.offer) == 1
    error_message = "The offer scenario must deploy only the offer integration."
  }

  assert {
    condition     = contains([for app in juju_integration.offer[0].application : app.offer_url if app.offer_url != null], "admin/storage.seaweedfs")
    error_message = "The offer integration must use the supplied offer URL."
  }
}

run "microceph_requires_credentials" {
  command         = plan
  expect_failures = [var.storage_mode]

  variables {
    storage_mode = "microceph"
  }
}

run "offer_requires_url" {
  command         = plan
  expect_failures = [var.storage_mode]

  variables {
    storage_mode = "offer"
  }
}
