#!/usr/bin/env python3
"""Check child application unit counts in mocked Terraform plans.

Terraform test assertions cannot access resources inside a child module, so
inspect the machine-readable test plans without exposing new module outputs.
Run from any directory after `terraform -chdir=terraform init -backend=false`.
"""

import json
import subprocess
from pathlib import Path


MODULE_DIR = Path(__file__).resolve().parent.parent
TEST_FILE = "tests/workers.tftest.hcl"
EXPECTED_UNITS = {
    "custom_units": {
        'module.mimir_worker["backend"].juju_application.mimir_worker': 3,
        'module.mimir_worker["read"].juju_application.mimir_worker': 2,
        'module.mimir_worker["write"].juju_application.mimir_worker': 5,
    },
    "zero_distributed_worker": {
        'module.mimir_worker["backend"].juju_application.mimir_worker': 0,
        'module.mimir_worker["read"].juju_application.mimir_worker': 2,
        'module.mimir_worker["write"].juju_application.mimir_worker': 1,
    },
    "zero_units": {
        'module.mimir_worker["all"].juju_application.mimir_worker': 0,
        "module.mimir_coordinator.juju_application.mimir_coordinator": 0,
        "juju_application.s3_integrator[0]": 0,
    },
}


def main():
    result = subprocess.run(
        ["terraform", "test", f"-filter={TEST_FILE}", "-verbose", "-json"],
        cwd=MODULE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise SystemExit("Terraform test failed; run terraform test for diagnostics.")

    plans = {}
    for line in result.stdout.splitlines():
        event = json.loads(line)
        if event.get("type") == "test_plan" and event.get("@testfile") == TEST_FILE:
            run = event.get("@testrun")
            if run in EXPECTED_UNITS:
                if run in plans:
                    raise SystemExit(f"Duplicate plan for {run}")
                plans[run] = event["test_plan"]

    for run, expected in EXPECTED_UNITS.items():
        if run not in plans:
            raise SystemExit(f"Missing plan for {run}")
        units = {
            resource["address"]: resource["change"]["after"].get("units")
            for resource in plans[run]["resource_changes"]
            if resource["address"] in expected
        }
        if units != expected:
            raise SystemExit(f"{run}: expected unit counts {expected}, got {units}")
        print(f"{run}: application unit counts match")


if __name__ == "__main__":
    main()
