"""Validated desired-state inventory; Terraform HCL and state remain authoritative."""
import html
import ipaddress
import math
import re

import drawio_diagram
import terra_diagram

IDENT = r"[a-zA-Z_][a-zA-Z0-9_-]*"
INDEX = r'(?:\[(?:0|[1-9][0-9]*|"(?:[^"\\\x00-\x1f]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*")\])?'
ADDRESS = re.compile(rf"^(?:module\.{IDENT}{INDEX}\.)*{IDENT}\.{IDENT}{INDEX}$")


def property_references(value):
    if isinstance(value, dict):
        if "$ref" in value:
            if set(value) != {"$ref"} or not isinstance(value["$ref"], str):
                raise ValueError("$ref must be the sole key and contain a resource address")
            yield value["$ref"]
        else:
            for key, child in value.items():
                if not isinstance(key, str):
                    raise ValueError("property object keys must be strings")
                yield from property_references(child)
    elif isinstance(value, list):
        for child in value:
            yield from property_references(child)
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("property numbers must be finite")
    elif not isinstance(value, (str, int, bool)):
        raise ValueError("property values must be strings, numbers, booleans, lists or objects")


def validate(model):
    if not isinstance(model, dict) or set(model) != {"version", "resources"}:
        raise ValueError("model must contain only version and resources")
    if type(model["version"]) is not int or model["version"] != 1:
        raise ValueError("model version must be 1")
    if not isinstance(model["resources"], list):
        raise ValueError("resources must be a list")
    resources = {}
    for item in model["resources"]:
        if not isinstance(item, dict) or set(item) - {"address", "depends_on", "properties"}:
            raise ValueError("each resource must contain address, optional depends_on and properties")
        address = item.get("address")
        if not isinstance(address, str) or not ADDRESS.fullmatch(address):
            raise ValueError(f"invalid resource address: {address!r}")
        if address in resources:
            raise ValueError(f"duplicate resource: {address}")
        dependencies = item.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(isinstance(d, str) for d in dependencies):
            raise ValueError(f"{address}: depends_on must be a list of addresses")
        if len(set(dependencies)) != len(dependencies):
            raise ValueError(f"{address}: duplicate dependency")
        properties = item.get("properties", {})
        if not isinstance(properties, dict):
            raise ValueError(f"{address}: properties must be an object")
        refs = list(property_references(properties))
        resources[address] = {"address": address, "depends_on": sorted(dependencies),
                              "properties": dict(sorted(properties.items())), "_references": refs}
    for address, item in resources.items():
        missing = (set(item["depends_on"]) | set(item["_references"])) - resources.keys()
        if missing:
            raise ValueError(f"{address}: unknown dependencies: {', '.join(sorted(missing))}")
    visited, visiting = set(), set()

    def visit(address):
        if address in visiting:
            raise ValueError(f"dependency cycle involving {address}")
        if address not in visited:
            visiting.add(address)
            for dependency in set(resources[address]["depends_on"] + resources[address]["_references"]):
                visit(dependency)
            visiting.remove(address)
            visited.add(address)

    for address in resources:
        visit(address)
    return resources


def plan_shape(model):
    resources = validate(model)
    return {
        "resource_changes": [
            {"address": address, "type": terra_diagram.address_parts(address)[-2], "name": address,
             "change": {"actions": ["create"]}}
            for address in sorted(resources)
        ],
        "configuration": {"root_module": {"resources": [
            {"address": address, "expressions": {
                "dependencies": {"references": resources[address]["depends_on"] + resources[address]["_references"]}}}
            for address in sorted(resources)
        ]}},
    }


def mermaid(model):
    resources = validate(model)
    ids = {address: f"n{i}" for i, address in enumerate(sorted(resources))}
    lines = ["# Desired architecture model (not a Terraform plan)", "", "```mermaid", "graph LR"]
    for address, node in ids.items():
        label = html.escape(address, quote=True)
        lines.append(f'  {node}["{label}"]')
    for address, item in sorted(resources.items()):
        for dependency in sorted(set(item["depends_on"] + item["_references"])):
            lines.append(f"  {ids[address]} --> {ids[dependency]}")
    return "\n".join(lines + ["```", ""])


def drawio(model):
    return drawio_diagram.render(plan_shape(model), include_all=True)


def diff(before, after):
    old, new = validate(before), validate(after)
    removed = sorted(old.keys() - new.keys())
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": removed,
        "changed": sorted(key for key in old.keys() & new.keys() if old[key] != new[key]),
        "warning": "Model removals may affect infrastructure; inspect a real Terraform plan."
                   if removed else None,
    }


def generate(model):
    """Generate only the legacy supported subset; Copilot owns other HCL changes."""
    resources = validate(model)
    items = []
    kinds = {"aws_vpc": "vpc", "aws_subnet": "subnet", "aws_s3_bucket": "bucket"}
    for address, item in sorted(resources.items()):
        parts = terra_diagram.address_parts(address)
        if len(parts) != 2 or "[" in address:
            raise ValueError(f"{address}: unsupported by the legacy generator; author HCL separately")
        typ, name = parts
        if not terra_diagram.NAME_RE.fullmatch(name):
            raise ValueError(f"{address}: unsupported name for the legacy generator")
        if typ not in kinds:
            raise ValueError(f"{address}: unsupported by the legacy generator; author HCL separately")
        props = item["properties"]
        allowed = {"aws_vpc": {"cidr"}, "aws_subnet": {"cidr", "vpc"}, "aws_s3_bucket": set()}[typ]
        if set(props) - allowed:
            raise ValueError(f"{address}: unsupported properties: {sorted(set(props) - allowed)}")
        if not all(isinstance(value, str) for value in props.values()):
            raise ValueError(f"{address}: legacy generator properties must be strings")
        if "cidr" in props:
            try:
                ipaddress.IPv4Network(props["cidr"])
            except ValueError as exc:
                raise ValueError(f"{address}: invalid IPv4 CIDR") from exc
        if typ == "aws_subnet":
            vpc = props.get("vpc", "")
            if not terra_diagram.NAME_RE.fullmatch(vpc) or item["depends_on"] != [f"aws_vpc.{vpc}"]:
                raise ValueError(f"{address}: depends_on must contain exactly the named VPC")
        elif item["depends_on"]:
            raise ValueError(f"{address}: legacy generator cannot represent dependencies")
        items.append((kinds[typ], name, props))
    return terra_diagram.render_tf(items)
