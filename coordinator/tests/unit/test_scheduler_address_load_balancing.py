# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Tests that query-frontends and queriers discover every query-scheduler (or query-frontend) unit.

See https://github.com/canonical/mimir-operators/issues/511. Query-frontends and queriers
resolve `scheduler_address` (or `frontend_address`) periodically and connect to each IP it
resolves to, and the queries enqueued in a query-scheduler (or, without schedulers, in a
query-frontend) are only served by the queriers connected to it. So the address must
resolve to every unit serving the role:
- a unit FQDN resolves to a single pod, leaving the other units idle;
- the app's ClusterIP Service resolves to a single virtual IP, and kube-proxy pins each
  long-lived gRPC connection to a random pod, so queries can hang on a unit that no
  querier is connected to;
- the app's headless Service, `<app>-endpoints`, resolves to all the app's pods.
"""

import logging
from unittest.mock import MagicMock

import pytest

from src.mimir_config import MimirConfig

MODEL = "test"


def _unit_address(app: str, unit_id: int, cluster_domain: str = "cluster.local") -> str:
    """The address a worker unit publishes over the cluster relation: its pod FQDN."""
    return f"{app}-{unit_id}.{app}-endpoints.{MODEL}.svc.{cluster_domain}"


@pytest.fixture
def mimir_config():
    return MimirConfig(topology=MagicMock())


@pytest.fixture
def cluster():
    return MagicMock()


@pytest.mark.parametrize("scale", [1, 3])
@pytest.mark.parametrize(
    "build_config, role, config_key",
    [
        # The query-frontends enqueue the queries in the query-schedulers...
        (MimirConfig._build_frontend_config, "query-scheduler", "scheduler_address"),
        # ...and the queriers pull them from there...
        (MimirConfig._build_frontend_worker_config, "query-scheduler", "scheduler_address"),
        # ...or, without query-schedulers, straight from the query-frontends.
        (MimirConfig._build_frontend_worker_config, "query-frontend", "frontend_address"),
    ],
)
def test_address_resolves_to_every_unit_of_the_app(
    mimir_config, cluster, build_config, role, config_key, scale
):
    # GIVEN a worker app whose units all serve the role
    cluster.gather_addresses_by_role.return_value = {
        role: {_unit_address("worker", unit_id) for unit_id in range(scale)}
    }

    # WHEN we build the config section pointing to that role
    config = build_config(mimir_config, cluster)

    # THEN the address is the app's headless Service, whatever the scale
    assert config == {config_key: f"worker-endpoints.{MODEL}.svc.cluster.local:9095"}


def test_address_keeps_the_cluster_domain(mimir_config, cluster):
    # GIVEN a Kubernetes cluster with a custom domain
    cluster.gather_addresses_by_role.return_value = {
        "query-scheduler": {_unit_address("worker", 0, cluster_domain="k8s.example.com")}
    }

    # WHEN we build the frontend config
    config = mimir_config._build_frontend_config(cluster)

    # THEN the headless Service address is in that domain
    assert config == {"scheduler_address": f"worker-endpoints.{MODEL}.svc.k8s.example.com:9095"}


def test_warns_when_role_is_served_by_multiple_apps(mimir_config, cluster, caplog):
    # GIVEN query-scheduler units from two worker apps
    cluster.gather_addresses_by_role.return_value = {
        "query-scheduler": {_unit_address("worker-b", 0), _unit_address("worker-a", 0)}
    }

    # WHEN we build the frontend config
    with caplog.at_level(logging.WARNING):
        config = mimir_config._build_frontend_config(cluster)

    # THEN no single headless Service covers both apps, so the first one is used...
    assert config == {"scheduler_address": f"worker-a-endpoints.{MODEL}.svc.cluster.local:9095"}
    # ...and the limitation isn't silent
    assert f"worker-b-endpoints.{MODEL}.svc.cluster.local:9095" in caplog.text
