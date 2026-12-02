import socket
from typing import Union
from unittest.mock import MagicMock, patch

import pytest as pytest
from coordinated_workers.coordinator import Coordinator
from helpers import get_key_from_worker_config_exemplars
from ops.testing import ActiveStatus, BlockedStatus
from scenario import Container, Exec, State

from charm import ALERTS_HASH_PATH, NGINX_PORT
from src.mimir_config import (
    MIMIR_ROLES_CONFIG,
    MINIMAL_DEPLOYMENT,
)


@patch("coordinated_workers.coordinator.Coordinator.__init__", return_value=None)
@pytest.mark.parametrize(
    "roles, expected",
    (
        ({"querier": 1}, False),
        ({"distributor": 1}, False),
        ({"distributor": 1, "ingester": 1}, False),
        (dict.fromkeys(MINIMAL_DEPLOYMENT, 1), True),
    ),
)
def test_coherent(mock_coordinator, roles, expected):
    mc = Coordinator(None, None, "", "", 0, None, None, None)  # pyright: ignore
    cluster_mock = MagicMock()
    cluster_mock.gather_roles = MagicMock(return_value=roles)
    mc.cluster = cluster_mock
    mc._override_coherency_checker = None
    mc._roles_config = MIMIR_ROLES_CONFIG

    assert mc.is_coherent is expected


@pytest.mark.parametrize(
    "set_config, expected_exemplars",
    [
        (0, 0),               # when max_global_exemplars_per_user is 0
        (99_999, 100_000),      # when max_global_exemplars_per_user is between 1 and 100k
        (100_001, 100_001),     # when max_global_exemplars_per_user is above 100k
    ]
)
def test_config_exemplars(context, s3, all_worker, nginx_container, nginx_prometheus_exporter_container, set_config, expected_exemplars):
    """Ensure the correct config for max_global_exemplars_per_user are sent to the worker by the coordinator."""
    # GIVEN that the exemplars are enabled in Mimir Coordinator
    config_value: Union[str, int, float, bool] = set_config
    config = {"max_global_exemplars_per_user": config_value}

    state_in = State(
        relations=[
            s3,
            all_worker,
        ],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config=config
    )

    # WHEN a worker joins a relation to a coordinator
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()

        # THEN the worker should have the correct exemplar limit
        config = get_key_from_worker_config_exemplars(state_out.relations, "mimir-cluster", "max_global_exemplars_per_user")
        assert config == expected_exemplars

@pytest.mark.parametrize(
    "set_config, expected_series",
    [
        (0, 0),                 # 0 disables the limit
        (-1, 0),                # negative values are clamped to 0
        (150_000, 150_000),     # positive values are passed through
    ]
)
def test_config_max_global_series_per_user(context, s3, all_worker, nginx_container, nginx_prometheus_exporter_container, set_config, expected_series):
    """Ensure the configured max_global_series_per_user is sent to the worker by the coordinator."""
    # GIVEN the max_global_series_per_user limit is set in Mimir Coordinator
    config = {"max_global_series_per_user": set_config}

    state_in = State(
        relations=[
            s3,
            all_worker,
        ],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config=config
    )

    # WHEN a worker joins a relation to a coordinator
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()

        # THEN the worker should have the correct in-memory series limit
        sent = get_key_from_worker_config_exemplars(state_out.relations, "mimir-cluster", "max_global_series_per_user")
        assert sent == expected_series

@pytest.mark.parametrize(
    "set_config, expected_value",
    [
        (False, False),
        (True, True),
    ]
)
def test_config_cardinality_analysis_enabled(context, s3, all_worker, nginx_container, nginx_prometheus_exporter_container, set_config, expected_value):
    """Ensure the configured cardinality_analysis_enabled is sent to the worker by the coordinator."""
    # GIVEN the cardinality_analysis_enabled option is set in Mimir Coordinator
    config = {"cardinality_analysis_enabled": set_config}

    state_in = State(
        relations=[
            s3,
            all_worker,
        ],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config=config
    )

    # WHEN a worker joins a relation to a coordinator
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()

        # THEN the worker should have the correct cardinality analysis setting
        sent = get_key_from_worker_config_exemplars(state_out.relations, "mimir-cluster", "cardinality_analysis_enabled")
        assert sent == expected_value

@pytest.mark.parametrize(
    "set_config, expected_value, expected_status",
    [
        ("1m", "1m", ActiveStatus),
        ("1w", "1w", ActiveStatus),
        ("1d", "1d", ActiveStatus),
        ("1y", "1y", ActiveStatus),
        ("1xyz", 0, BlockedStatus),
        ("0", 0, ActiveStatus),
    ]
)
def test_config_retention_period(context, s3, all_worker, nginx_container, nginx_prometheus_exporter_container, set_config, expected_value, expected_status):
    """Ensure the correct config for max_global_exemplars_per_user are sent to the worker by the coordinator."""
    # GIVEN that the retention period is set in Mimir Coordinator
    config = {"metrics_retention_period": set_config}

    state_in = State(
        relations=[
            s3,
            all_worker,
        ],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config=config
    )

    # WHEN a worker joins a relation to a coordinator
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()
        # THEN the worker should have the correct expected value
        config = get_key_from_worker_config_exemplars(state_out.relations, "mimir-cluster", "compactor_blocks_retention_period")
        assert config == expected_value
        assert isinstance(state_out.unit_status, expected_status)


@pytest.mark.parametrize(
    "set_config, expected_status",
    [
        ("5m", ActiveStatus),
        ("1h", ActiveStatus),
        ("30s", ActiveStatus),
        ("0s", ActiveStatus),
        ("5min", BlockedStatus),
        ("banana", BlockedStatus),
    ]
)
def test_config_out_of_order_time_window(context, s3, all_worker, nginx_container, nginx_prometheus_exporter_container, set_config, expected_status):
    """Ensure the out_of_order_time_window config is validated and set correctly."""
    config = {"out_of_order_time_window": set_config}

    state_in = State(
        relations=[
            s3,
            all_worker,
        ],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config=config
    )

    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()
        assert isinstance(state_out.unit_status, expected_status)


def test_alerts_hash_not_written_on_mimirtool_failure(
    context,
    s3,
    all_worker,
    nginx_prometheus_exporter_container,
):
    """The alerts hash must NOT be persisted when mimirtool exits non-zero.

    If the hash were written before confirming success, subsequent hook runs
    would see "no change" and silently skip the sync, leaving Mimir without
    the updated alert rules indefinitely.
    """
    address_arg = f"--address=http://{socket.getfqdn()}:{NGINX_PORT}"
    failing_container = Container(
        "nginx",
        can_connect=True,
        execs={
            Exec(
                ["mimirtool", "rules", "sync", address_arg, "--id=anonymous"],
                return_code=1,
            ),
            Exec(["update-ca-certificates", "--fresh"], return_code=0),
            Exec(["nginx", "-s", "reload"], return_code=0),
        },
    )

    state_in = State(
        relations=[s3, all_worker],
        containers=[failing_container, nginx_prometheus_exporter_container],
        leader=True,
    )

    with context(context.on.relation_changed(all_worker), state_in) as mgr:
        state_out = mgr.run()

    # THEN the hash file is absent so the next hook run retries the sync
    nginx_fs = state_out.get_container("nginx").get_filesystem(context)
    assert not (nginx_fs / ALERTS_HASH_PATH.lstrip("/")).exists()


@pytest.mark.parametrize(
    "client_max_body_size",
    ["1m", "512k", "10m", "1g", "0"],
)
def test_client_max_body_size_config(
    context,
    s3,
    all_worker,
    nginx_container,
    nginx_prometheus_exporter_container,
    client_max_body_size,
):
    """Ensure a valid client_max_body_size is forwarded to the nginx configuration."""
    # GIVEN a coordinator charm related to s3 and a worker, with client_max_body_size set
    state_in = State(
        relations=[s3, all_worker],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config={"client_max_body_size": client_max_body_size},
    )

    # WHEN the charm is deployed and reconciles
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        mgr.run()
        # THEN the charm's nginx config carries the configured value
        assert (
            mgr.charm.coordinator._charm_nginx_config._client_max_body_size == client_max_body_size
        )
        # AND the coordinator's nginx config rebuild preserves it
        assert (
            mgr.charm.coordinator._build_nginx_config()._client_max_body_size
            == client_max_body_size
        )


@pytest.mark.parametrize(
    "client_max_body_size",
    ["100", "10MB", "m", "1 m"],
)
def test_invalid_client_max_body_size_blocks_unit(
    context,
    s3,
    all_worker,
    nginx_container,
    nginx_prometheus_exporter_container,
    client_max_body_size,
):
    """Ensure an invalid client_max_body_size blocks the unit and falls back to nginx's default."""
    # GIVEN a coordinator charm related to s3 and a worker, with an invalid client_max_body_size
    state_in = State(
        relations=[s3, all_worker],
        containers=[nginx_container, nginx_prometheus_exporter_container],
        leader=True,
        config={"client_max_body_size": client_max_body_size},
    )

    # WHEN the charm is deployed and reconciles
    with context(context.on.relation_joined(all_worker), state_in) as mgr:
        state_out = mgr.run()
        # THEN the nginx config falls back to nginx's default
        assert mgr.charm.coordinator._charm_nginx_config._client_max_body_size == "1m"

    # AND the unit is blocked with an actionable message
    status = state_out.unit_status
    assert isinstance(status, BlockedStatus)
    assert "client_max_body_size" in status.message
