"""Summarize potentially destructive actions in a real terraform show -json output."""


def report(plan):
    if (not isinstance(plan, dict) or not isinstance(plan.get("format_version"), str)
            or not isinstance(plan.get("terraform_version"), str)
            or not isinstance(plan.get("planned_values"), dict)
            or not isinstance(plan.get("resource_changes", []), list)):
        raise ValueError("expected terraform show -json plan output")
    destructive = []
    for resource in plan.get("resource_changes", []):
        if not isinstance(resource, dict) or not isinstance(resource.get("address"), str):
            raise ValueError("invalid resource change address")
        change = resource.get("change")
        actions = change.get("actions") if isinstance(change, dict) else None
        if not isinstance(actions, list) or not actions or not all(isinstance(x, str) for x in actions):
            raise ValueError(f"{resource['address']}: invalid actions")
        if "delete" in actions:
            destructive.append({"address": resource["address"], "actions": actions,
                                "replacement": "create" in actions})
    return {"destructive_changes": destructive, "warning": (
        "Terraform plan includes deletion or replacement; review before applying."
        if destructive else None)}
