variable "model_uuid" {
  description = "UUID of the existing model in which Mimir will be deployed."
  type        = string
}

variable "channel" {
  description = "Mimir coordinator and worker charm channel."
  type        = string
  default     = "dev/edge"
}

variable "storage_mode" {
  description = "Storage test scenario: microceph, seaweedfs, or offer."
  type        = string

  validation {
    condition     = contains(["microceph", "seaweedfs", "offer"], var.storage_mode)
    error_message = "storage_mode must be microceph, seaweedfs, or offer."
  }

  validation {
    condition = var.storage_mode != "microceph" || (
      var.s3_endpoint != null && var.s3_endpoint != "" &&
      var.s3_access_key != null && var.s3_access_key != "" &&
      var.s3_secret_key != null && var.s3_secret_key != ""
    )
    error_message = "The microceph scenario requires s3_endpoint, s3_access_key, and s3_secret_key."
  }

  validation {
    condition     = var.storage_mode != "seaweedfs" || (var.provider_app_name != null && var.provider_app_name != "")
    error_message = "The seaweedfs scenario requires provider_app_name."
  }

  validation {
    condition     = var.storage_mode != "offer" || (var.offer_url != null && var.offer_url != "")
    error_message = "The offer scenario requires offer_url."
  }
}

variable "s3_bucket" {
  description = "Dedicated bucket for the MicroCeph smoke test."
  type        = string
  default     = "mimir-pr520-smoke"
}

variable "s3_endpoint" {
  description = "MicroCeph S3 gateway endpoint."
  type        = string
  default     = null
}

variable "s3_access_key" {
  description = "MicroCeph S3 access key."
  type        = string
  sensitive   = true
  default     = null
}

variable "s3_secret_key" {
  description = "MicroCeph S3 secret key."
  type        = string
  sensitive   = true
  default     = null
}

variable "provider_app_name" {
  description = "Name of an existing SeaweedFS application in the Mimir model."
  type        = string
  default     = "seaweedfs"
}

variable "offer_url" {
  description = "URL of an existing SeaweedFS offer on the same controller, without a controller prefix."
  type        = string
  default     = null
}
