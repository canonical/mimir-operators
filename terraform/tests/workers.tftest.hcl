mock_provider "juju" {}

variables {
  model_uuid = "00000000-0000-0000-0000-000000000000"
  channel    = "dev/edge"
}

# --- default: three workers (backend, read, write) ---

run "default_workers" {
  command = plan

  assert {
    condition     = length(module.mimir_worker) == 3
    error_message = "Expected 3 worker modules with default workers config"
  }

  assert {
    condition     = length(juju_integration.coordinator_to_worker) == 3
    error_message = "Expected 3 coordinator-to-worker integrations"
  }

  assert {
    condition     = output.app_names.mimir_backend == "mimir-backend" && output.app_names.mimir_read == "mimir-read" && output.app_names.mimir_write == "mimir-write"
    error_message = "Expected default worker app_names in output"
  }
}

# --- monolithic mode: single worker with role-all ---

run "monolithic_mode" {
  command = plan

  variables {
    workers = {
      all = {}
    }
  }

  assert {
    condition     = length(module.mimir_worker) == 1
    error_message = "Expected 1 worker module in monolithic mode"
  }

  assert {
    condition     = length(juju_integration.coordinator_to_worker) == 1
    error_message = "Expected 1 coordinator-to-worker integration in monolithic mode"
  }

  assert {
    condition     = module.mimir_worker["all"].app_name == "mimir-all"
    error_message = "Expected monolithic worker app_name to be mimir-all"
  }

  assert {
    condition     = output.app_names.mimir_all == "mimir-all"
    error_message = "Expected mimir_all in app_names output"
  }
}

# --- custom units per worker ---

run "custom_units" {
  command = plan

  variables {
    workers = {
      backend = { units = 3 }
      read    = { units = 2 }
      write   = { units = 5 }
    }
  }

  # tests/check_worker_plans.py checks the planned units on the child resources.
  assert {
    condition     = length(module.mimir_worker) == 3
    error_message = "Expected all three distributed workers."
  }
}

# --- custom app_name override ---

run "custom_app_name" {
  command = plan

  variables {
    workers = {
      backend = { app_name = "my-backend" }
      read    = {}
      write   = {}
    }
  }

  assert {
    condition     = module.mimir_worker["backend"].app_name == "my-backend"
    error_message = "Expected custom app_name to be used"
  }

  assert {
    condition     = module.mimir_worker["read"].app_name == "mimir-read"
    error_message = "Expected default app_name mimir-read"
  }
}

# --- zero units keeps the application and integration in the plan ---

run "zero_distributed_worker" {
  command = plan

  variables {
    workers = {
      backend = { units = 0 }
      read    = { units = 2 }
      write   = { units = 1 }
    }
  }

  assert {
    condition     = length(module.mimir_worker) == 3 && length(juju_integration.coordinator_to_worker) == 3
    error_message = "A zero-unit distributed worker must retain its application and integration."
  }
}

run "zero_units" {
  command = plan

  variables {
    coordinator_units   = 0
    s3_integrator_units = 0
    s3_endpoint         = "https://s3.example.com"
    s3_access_key       = "access-key"
    s3_secret_key       = "secret-key"
    workers = {
      all = { units = 0 }
    }
  }

  assert {
    condition     = length(module.mimir_worker) == 1 && length(juju_integration.coordinator_to_worker) == 1 && output.app_names.mimir_all == "mimir-all"
    error_message = "A zero-unit worker must retain its application and integration."
  }

  assert {
    condition     = length(juju_application.s3_integrator) == 1 && juju_application.s3_integrator[0].units == 0
    error_message = "A zero-unit S3 integrator must remain in the plan with zero units."
  }
}
