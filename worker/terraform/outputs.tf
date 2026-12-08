output "app_name" {
  value = juju_application.mimir_worker.name
}

output "units" {
  value       = juju_application.mimir_worker.units
  description = "Number of units deployed for the application"
}

output "provides" {
  value       = {}
  description = "All Juju integration endpoints where the charm is the provider"
}

output "requires" {
  value = {
    mimir_cluster = "mimir-cluster"
  }
  description = "All Juju integration endpoints where the charm is the requirer"
}
