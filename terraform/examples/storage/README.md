# Mimir storage smoke tests

These are standalone Mimir tests, not the future COS `s3_provider` API. The example deploys monolithic Mimir in an existing Kubernetes Juju model. It either deploys an s3-integrator or integrates a separately deployed SeaweedFS charm. SeaweedFS is a test stand-in, not production storage.

Use Terraform 1.9 or later, a Juju controller on a Kubernetes cloud, and three separate, disposable models and Terraform workspaces. The MicroCeph S3 gateway must already be running and reachable from the Kubernetes workloads. Use a dedicated bucket and credentials with permission to create it. Terraform state contains credentials, so protect the state and do not commit it. Avoid running these examples in an existing COS model.

From the repository root, initialize and run the mock plan tests:

```bash
terraform -chdir=terraform/examples/storage init
terraform -chdir=terraform/examples/storage validate
terraform -chdir=terraform/examples/storage test
```

For each scenario below, create a fresh model on the current Kubernetes controller, then set `TF_VAR_model_uuid` to its UUID:

```bash
juju add-model <model-name>
export TF_VAR_model_uuid="$(juju show-model <model-name> --format=json | jq -r '.[]."model-uuid"')"
```

### MicroCeph snap via s3-integrator

Select a new workspace and provide the existing RGW endpoint and credentials. Choose an unused bucket; the example defaults to `mimir-pr520-smoke`. The endpoint must be reachable from the model, not just the host.

```bash
terraform -chdir=terraform/examples/storage workspace new microceph
export TF_VAR_s3_endpoint='<reachable-rgw-url>'
read -rs TF_VAR_s3_access_key; export TF_VAR_s3_access_key; echo
read -rs TF_VAR_s3_secret_key; export TF_VAR_s3_secret_key; echo
terraform -chdir=terraform/examples/storage apply -var='storage_mode=microceph' -var='s3_bucket=<unique-test-bucket>'
```

Check `juju status -m <model-name> --relations`: `mimir-s3-integrator:s3-credentials` should be related to `mimir:s3`, and `mimir` and `mimir-all` should become active. Check that the test bucket exists on MicroCeph. Unset the credential environment variables after testing.

### SeaweedFS in the Mimir model

Deploy the charm separately into a fresh model, then use a new workspace. The integration references the existing application; Terraform does not manage SeaweedFS.

```bash
juju deploy -m <model-name> seaweedfs-k8s seaweedfs --channel latest/edge --trust
terraform -chdir=terraform/examples/storage workspace new seaweedfs
terraform -chdir=terraform/examples/storage apply -var='storage_mode=seaweedfs'
```

Check `juju status -m <model-name> --relations`: `seaweedfs:s3-credentials` should be related to `mimir:s3`, `mimir` and `mimir-all` should become active, and there should be no `mimir-s3-integrator`.

### SeaweedFS offer from another model

Use two fresh models on the same controller and Kubernetes cloud. Deploy SeaweedFS in the storage model and create its offer, then set `TF_VAR_model_uuid` to the **Mimir** model UUID as above. Use the offer URL shown by `juju find-offers`, without a controller prefix.

```bash
juju deploy -m <storage-model> seaweedfs-k8s seaweedfs --channel latest/edge --trust
juju offer <storage-model>.seaweedfs:s3-credentials
juju find-offers -m <storage-model> --interface s3
terraform -chdir=terraform/examples/storage workspace new offer
terraform -chdir=terraform/examples/storage apply -var='storage_mode=offer' -var='offer_url=<owner/storage-model.seaweedfs>'
```

Check `juju status -m <mimir-model> --relations` for the consumed offer, its relation to `mimir:s3`, active Mimir units, and no `mimir-s3-integrator`. The offer only carries relation data: the SeaweedFS S3 address must also resolve and be reachable from Mimir's model. A real metrics write and query is needed to verify data flow; active status alone is not proof.

## Cleanup

For each workspace, set `TF_VAR_model_uuid` and any other inputs used for its apply, select that workspace and run `terraform -chdir=terraform/examples/storage destroy` with the same `-var` arguments. Remove the manually deployed SeaweedFS applications and offer separately, then destroy the disposable models when finished. Do not delete an S3 bucket unless you have verified it is the dedicated test bucket and no longer needs to be retained.
