mock_provider "juju" {}

variables {
  model_uuid = "00000000-0000-0000-0000-000000000000"
  channel    = "dev/edge"
}

# --- empty workers map ---

run "empty_workers" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {}
  }
}

# --- invalid worker key ---

run "invalid_worker_key" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      invalid_role = {}
    }
  }
}

# --- role-all with other roles ---

run "all_with_other_roles" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      all     = {}
      backend = {}
    }
  }
}

# --- incomplete distributed roles ---

run "missing_backend" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      read  = {}
      write = {}
    }
  }
}

run "missing_read" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      backend = {}
      write   = {}
    }
  }
}

run "missing_write" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      backend = {}
      read    = {}
    }
  }
}

# --- worker config must not set role-* flags ---

run "role_flag_in_worker_config" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      backend = { config = { "role-query-scheduler" = "true" } }
      read    = {}
      write   = {}
    }
  }
}

# --- worker app_name overrides must be unique ---

run "duplicate_worker_app_name" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      backend = { app_name = "mimir-worker" }
      read    = { app_name = "mimir-worker" }
      write   = {}
    }
  }
}

run "worker_app_name_collides_with_default" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      backend = { app_name = "mimir-read" }
      read    = {}
      write   = {}
    }
  }
}

run "worker_app_name_collides_with_coordinator" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      all = { app_name = "mimir" }
    }
  }
}

run "worker_app_name_collides_with_s3_integrator" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    s3_endpoint   = "https://s3.example.com"
    s3_access_key = "access-key"
    s3_secret_key = "secret-key"
    workers = {
      all = { app_name = "mimir-s3-integrator" }
    }
  }
}

# --- unit counts must be positive integers ---

run "negative_worker_units" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      all = { units = -1 }
    }
  }
}

run "fractional_worker_units" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    workers = {
      all = { units = 1.5 }
    }
  }
}

run "zero_units" {
  command         = plan
  expect_failures = [var.workers, var.coordinator_units, var.s3_integrator_units]

  variables {
    workers = {
      all = { units = 0 }
    }
    coordinator_units   = 0
    s3_integrator_units = 0
  }
}

# --- anti-affinity with custom worker constraints ---

run "anti_affinity_with_custom_worker_constraints" {
  command         = plan
  expect_failures = [var.workers]

  variables {
    anti_affinity = true
    workers = {
      all = { constraints = "arch=arm64" }
    }
  }
}

# --- partial S3 config: endpoint without credentials ---

run "s3_endpoint_without_credentials" {
  command         = plan
  expect_failures = [var.s3_endpoint]

  variables {
    s3_endpoint = "https://s3.example.com"
  }
}

# --- partial S3 config: credentials without endpoint ---

run "s3_credentials_without_endpoint" {
  command         = plan
  expect_failures = [var.s3_endpoint]

  variables {
    s3_access_key = "access-key"
    s3_secret_key = "secret-key"
  }
}

# --- invalid channel track ---

run "invalid_channel" {
  command         = plan
  expect_failures = [var.channel]

  variables {
    channel = "stable"
  }
}

# --- anti-affinity with custom coordinator constraints ---

run "anti_affinity_with_custom_coordinator_constraints" {
  command         = plan
  expect_failures = [var.coordinator_constraints]

  variables {
    anti_affinity           = true
    coordinator_constraints = "arch=arm64"
  }
}
