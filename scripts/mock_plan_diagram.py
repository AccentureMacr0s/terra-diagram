#!/usr/bin/env python3
"""Render a value-free diagram from the native mock-provider test plan event."""
import json
import sys

import terra_diagram
import tf_to_plan

TEST_FILE = "tests/network.tftest.hcl"
TEST_RUN = "plan_offline"
VALID_ACTIONS = {
    ("create",), ("update",), ("delete",), ("read",), ("no-op",),
    ("create", "delete"), ("delete", "create"),
}


def render(events, inventory):
    resources = {item["address"]: item for item in inventory["resource_changes"]}
    plan = None
    run_passed = summary_passed = False
    for line in events:
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("invalid Terraform test JSON event") from exc
        if not isinstance(event, dict):
            raise ValueError("invalid Terraform test JSON event")
        if (event.get("type") == "test_plan" and event.get("@testfile") == TEST_FILE
                and event.get("@testrun") == TEST_RUN):
            if plan is not None or not isinstance(event.get("test_plan"), dict):
                raise ValueError("expected exactly one mock test plan")
            plan = event["test_plan"]
        if event.get("type") == "test_run":
            run = event.get("test_run", {})
            if (isinstance(run, dict) and run.get("path") == TEST_FILE
                    and run.get("run") == TEST_RUN and run.get("status") == "pass"):
                run_passed = True
        if event.get("type") == "test_summary":
            summary = event.get("test_summary", {})
            summary_passed = isinstance(summary, dict) and summary.get("status") == "pass"
    if plan is None or not run_passed or not summary_passed:
        raise ValueError("mock test plan is missing or tests did not pass")
    changes = plan.get("resource_changes")
    if not isinstance(changes, list):
        raise ValueError("mock test plan has no resource changes")

    grouped = {}
    for item in changes:
        if not isinstance(item, dict):
            raise ValueError("invalid mock plan resource")
        typ, name, address = item.get("type"), item.get("name"), item.get("address")
        if not all(isinstance(value, str) for value in (typ, name, address)):
            raise ValueError("invalid mock plan resource")
        source_address = f"{typ}.{name}"
        if (item.get("mode") != "managed" or source_address not in resources
                or not (address == source_address or address.startswith(source_address + "["))):
            raise ValueError("mock plan contains a resource outside the root source inventory")
        change = item.get("change")
        actions = change.get("actions") if isinstance(change, dict) else None
        if (not isinstance(actions, list) or not all(isinstance(a, str) for a in actions)
                or tuple(actions) not in VALID_ACTIONS):
            raise ValueError("unsupported mock plan actions")
        group = grouped.setdefault(source_address, {"count": 0, "actions": set()})
        group["count"] += 1
        group["actions"].update(actions)

    diagram_resources = []
    for address, item in resources.items():
        if address in grouped:
            group = grouped[address]
            count = group["count"]
            diagram_resources.append({
                "address": address,
                "type": item["type"],
                "name": item["name"] + (f" x{count}" if count > 1 else ""),
                "change": {"actions": sorted(group["actions"])},
            })
    diagram = terra_diagram.mermaid({
        "resource_changes": diagram_resources,
        "configuration": inventory["configuration"],
    })
    return diagram.replace(
        "# Terraform plan diagram",
        "# Mock-provider test plan (not deployed or a real AWS plan)\n\n"
        "Instances are grouped; dependency edges are approximate source references.",
        1,
    )


def main(argv):
    if len(argv) != 3:
        print("usage: mock_plan_diagram.py TF_DIR OUTPUT < terraform-test-events.jsonl", file=sys.stderr)
        return 2
    try:
        diagram = render(sys.stdin, tf_to_plan.parse(argv[1]))
        with open(argv[2], "w", encoding="utf-8") as output:
            output.write(diagram)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
