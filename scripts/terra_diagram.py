#!/usr/bin/env python3
"""Text -> Terraform generator and Terraform plan JSON -> Mermaid diagram."""
import html
import ipaddress
import json
import re
import sys

NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
RETENTION_DAYS = {1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400,
                  545, 731, 1096, 1827, 2192, 2557, 2922, 3288, 3653}
ATTRIBUTES = {
    "vpc": {"cidr"}, "subnet": {"cidr", "vpc"}, "bucket": set(),
    "security_group": {"vpc"}, "log_group": {"retention"},
}
ADDRESS_PART_RE = re.compile(r'[^.\[\]]+(?:\[(?:"(?:\\.|[^"\\])*"|\d+)\])?')


def address_parts(address):
    return ADDRESS_PART_RE.findall(address)


def address_matches(pattern, actual):
    if len(pattern) != len(actual):
        return False
    return all(p == a if "[" in p else p == a.split("[", 1)[0]
               for p, a in zip(pattern, actual))


def references(value):
    if isinstance(value, dict):
        yield from value.get("references", [])
        for key, child in value.items():
            if key != "references":
                yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def parse_text(text):
    items = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2 or not NAME_RE.fullmatch(parts[1]):
            raise ValueError(f"line {n}: expected '<type> <name> [k=v ...]'")
        attrs = {}
        for part in parts[2:]:
            if "=" not in part:
                raise ValueError(f"line {n}: expected key=value, got {part!r}")
            key, value = part.split("=", 1)
            if not key or not value or key in attrs:
                raise ValueError(f"line {n}: empty or duplicate attribute")
            attrs[key] = value
        items.append((parts[0].lower(), parts[1], attrs))
    return items


def render_tf(items):
    out = []
    seen = set()
    for kind, name, a in items:
        if kind not in ATTRIBUTES:
            raise ValueError(f"unsupported type: {kind}")
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            raise ValueError(f"{kind}: invalid name")
        if not isinstance(a, dict) or set(a) - ATTRIBUTES[kind] or not all(
                isinstance(key, str) and isinstance(value, str) for key, value in a.items()):
            raise ValueError(f"{kind} {name}: invalid or unsupported attributes")
        if (kind, name) in seen:
            raise ValueError(f"duplicate {kind}: {name}")
        seen.add((kind, name))
        if "cidr" in a:
            try:
                ipaddress.IPv4Network(a["cidr"])
            except ValueError as exc:
                raise ValueError(f"{kind} {name}: invalid IPv4 CIDR") from exc
        if kind in ("subnet", "security_group") and not NAME_RE.fullmatch(a.get("vpc", "")):
            raise ValueError(f"{kind} {name}: missing or invalid vpc=<name>")
        if kind == "vpc":
            out.append(f'''resource "aws_vpc" "{name}" {{
  cidr_block           = "{a.get("cidr", "10.0.0.0/16")}"
  enable_dns_support   = true
  enable_dns_hostnames = true
}}

resource "aws_default_security_group" "{name}" {{
  vpc_id = aws_vpc.{name}.id # no rules: default SG denies all
}}
''')
        elif kind == "subnet":
            out.append(f'''resource "aws_subnet" "{name}" {{
  vpc_id                  = aws_vpc.{a["vpc"]}.id
  cidr_block              = "{a.get("cidr", "10.0.1.0/24")}"
  map_public_ip_on_launch = false
}}
''')
        elif kind == "bucket":
            out.append(f'''resource "aws_s3_bucket" "{name}" {{
  bucket_prefix = "{name.replace("_", "-")}-"
}}

resource "aws_s3_bucket_public_access_block" "{name}" {{
  bucket                  = aws_s3_bucket.{name}.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}}

resource "aws_s3_bucket_server_side_encryption_configuration" "{name}" {{
  bucket = aws_s3_bucket.{name}.id
  rule {{
    apply_server_side_encryption_by_default {{
      sse_algorithm = "aws:kms"
    }}
  }}
}}

resource "aws_s3_bucket_versioning" "{name}" {{
  bucket = aws_s3_bucket.{name}.id
  versioning_configuration {{
    status = "Enabled"
  }}
}}
''')
        elif kind == "security_group":
            out.append(f'''resource "aws_security_group" "{name}" {{
  name        = "{name}"
  description = "Managed security group; rules configured separately"
  vpc_id      = aws_vpc.{a["vpc"]}.id
}}
''')
        elif kind == "log_group":
            retention = a.get("retention", "")
            if not retention.isascii() or not retention.isdigit() or int(retention) not in RETENTION_DAYS:
                raise ValueError(f"log_group {name}: retention must be an AWS-supported number of days")
            out.append(f'''resource "aws_cloudwatch_log_group" "{name}" {{
  name              = "/terra-diagram/{name}"
  retention_in_days = {int(retention)}
}}
''')
        else:
            raise ValueError(f"unsupported type: {kind}")
    return "\n".join(out)


def reference_edges(plan, ids):
    edges = []
    root = plan.get("configuration", {}).get("root_module", {})
    instances = [(address_parts(address), node) for address, node in ids.items()]

    def resolve(module, scope, ref, seen):
        parts = address_parts(ref)
        if not parts:
            return
        key = (tuple(scope), tuple(parts))
        if key in seen:
            return
        seen = seen | {key}
        if parts[0] == "var" and len(parts) > 1 and scope:
            parent = root
            for name in scope[1:-2:2]:
                parent = parent.get("module_calls", {}).get(name.split("[", 1)[0], {}).get("module", {})
            call = parent.get("module_calls", {}).get(scope[-1].split("[", 1)[0], {})
            for parent_ref in references(call.get("expressions", {}).get(parts[1], {})):
                yield from resolve(parent, scope[:-2], parent_ref, seen)
            return
        while len(parts) >= 2 and parts[0] == "module":
            name = parts[1]
            call = module.get("module_calls", {}).get(name.split("[", 1)[0], {})
            if not call:
                return
            module = call.get("module", {})
            scope = scope + ["module", name]
            parts = parts[2:]
            if not parts:
                for actual, node in instances:
                    if address_matches(scope, actual[:len(scope)]):
                        yield node
                return
            if parts[0] in module.get("outputs", {}):
                for output_ref in references(module["outputs"][parts[0]]):
                    yield from resolve(module, scope, output_ref, seen)
                return
        size = 3 if parts[0] == "data" else 2
        if len(parts) < size or parts[0] in ("var", "local", "path", "terraform", "count", "each"):
            return
        pattern = scope + parts[:size]
        for actual, node in instances:
            if address_matches(pattern, actual):
                yield node

    def visit(module, scope):
        for resource in module.get("resources", []):
            pattern = scope + address_parts(resource["address"])
            for actual, source in instances:
                if not address_matches(pattern, actual):
                    continue
                concrete_scope = actual[:len(scope)]
                refs = list(references(resource.get("expressions", {}))) + resource.get("depends_on", [])
                for ref in refs:
                    for target in resolve(module, concrete_scope, ref, set()):
                        edge = (source, target)
                        if source != target and edge not in edges:
                            edges.append(edge)
        for name, call in module.get("module_calls", {}).items():
            visit(call.get("module", {}), scope + ["module", name])

    visit(root, [])
    return edges


def mermaid(plan):
    icon = {"create": "+", "update": "~", "delete": "-", "no-op": "="}
    lines = ["graph LR"]
    ids = {}
    for i, rc in enumerate(plan.get("resource_changes", [])):
        ids[rc["address"]] = f"n{i}"
        act = "/".join(icon.get(a, a) for a in rc["change"]["actions"])
        name = rc["name"]
        if rc.get("instance_mode") in ("count", "for_each"):
            name += f" ({rc['instance_mode']}: unresolved)"
        typ, name, act = (html.escape(value, quote=True) for value in (rc["type"], name, act))
        lines.append(f'  n{i}["{typ}<br/>{name} [{act}]"]')
    edges = [f"  {source} --> {target}" for source, target in reference_edges(plan, ids)]
    title = ("# Offline Terraform source inventory (not a plan)"
             if plan.get("inventory_kind") else "# Terraform plan diagram")
    return title + "\n\n```mermaid\n" + "\n".join(lines + edges) + "\n```\n"


def main(argv):
    if len(argv) != 4 or argv[1] not in ("generate", "diagram"):
        print(__doc__ + "\nusage: terra_diagram.py generate|diagram IN OUT", file=sys.stderr)
        return 2
    with open(argv[2], encoding="utf-8") as f:
        src = f.read()
    res = render_tf(parse_text(src)) if argv[1] == "generate" else mermaid(json.loads(src))
    with open(argv[3], "w", encoding="utf-8") as f:
        f.write(res)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
