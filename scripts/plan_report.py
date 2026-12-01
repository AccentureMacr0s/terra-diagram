"""Produce a value-free aggregate report from terraform show -json."""


def marked(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, dict):
        return any(marked(child) for child in value.values())
    if isinstance(value, list):
        return any(marked(child) for child in value)
    if value is None:
        return False
    raise ValueError("invalid sensitive or unknown marker in plan")


def report(plan):
    if (not isinstance(plan, dict) or not isinstance(plan.get("format_version"), str)
            or not isinstance(plan.get("terraform_version"), str)
            or not isinstance(plan.get("planned_values"), dict)
            or not isinstance(plan.get("resource_changes", []), list)
            or not isinstance(plan.get("output_changes", {}), dict)):
        raise ValueError("expected terraform show -json plan output")
    counts = dict.fromkeys(("create", "update", "delete", "replace", "read", "no-op"), 0)
    sensitive = unknown = sensitive_outputs = unknown_outputs = 0
    valid_actions = {("create",), ("update",), ("delete",), ("read",), ("no-op",),
                     ("delete", "create"), ("create", "delete")}

    def inspect(change):
        if not isinstance(change, dict) or not isinstance(change.get("actions"), list):
            raise ValueError("invalid plan change")
        actions = change["actions"]
        if not all(isinstance(action, str) for action in actions) or tuple(actions) not in valid_actions:
            raise ValueError("unsupported plan actions")
        is_sensitive = marked(change.get("before_sensitive")) or marked(change.get("after_sensitive"))
        is_unknown = marked(change.get("after_unknown"))
        return actions, is_sensitive, is_unknown

    for resource in plan.get("resource_changes", []):
        if not isinstance(resource, dict) or not isinstance(resource.get("address"), str):
            raise ValueError("invalid resource change")
        actions, is_sensitive, is_unknown = inspect(resource.get("change"))
        category = "replace" if len(actions) == 2 else actions[0]
        counts[category] += 1
        if category != "no-op":
            sensitive += int(is_sensitive)
            unknown += int(is_unknown)
    for change in plan.get("output_changes", {}).values():
        actions, is_sensitive, is_unknown = inspect(change)
        if actions != ["no-op"]:
            sensitive_outputs += int(is_sensitive)
            unknown_outputs += int(is_unknown)
    destructive = counts["delete"] + counts["replace"]
    return {
        "resource_actions": counts,
        "potentially_destructive_changes": destructive,
        "resource_changes_with_sensitive_values": sensitive,
        "resource_changes_with_unknown_values": unknown,
        "output_changes_with_sensitive_values": sensitive_outputs,
        "output_changes_with_unknown_values": unknown_outputs,
        "warning": "Deletes and replacements require review; updates can also be destructive.",
        "limitations": "Counts only; addresses, attribute names and all values are omitted. "
                       "Sensitive markers may be incomplete. No security or cost analysis.",
    }
