#!/usr/bin/env python3
"""Text -> Terraform generator and Terraform plan JSON -> Mermaid diagram."""
import json
import re
import sys

NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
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
        if len(parts) < 2 or not NAME_RE.match(parts[1]):
            raise ValueError(f"line {n}: expected '<type> <name> [k=v ...]'")
        attrs = dict(p.split("=", 1) for p in parts[2:] if "=" in p)
        items.append((parts[0].lower(), parts[1], attrs))
    return items


def render_tf(items):
    out = []
    for kind, name, a in items:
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
            if "vpc" not in a:
                raise ValueError(f"subnet {name}: missing vpc=<name>")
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
        else:
            raise ValueError(f"unsupported type: {kind}")
    return "\n".join(out)


def mermaid(plan):
    icon = {"create": "+", "update": "~", "delete": "-", "no-op": "="}
    lines = ["graph LR"]
    ids = {}
    for i, rc in enumerate(plan.get("resource_changes", [])):
        ids[rc["address"]] = f"n{i}"
        act = "/".join(icon.get(a, a) for a in rc["change"]["actions"])
        lines.append(f'  n{i}["{rc["type"]}<br/>{rc["name"]} [{act}]"]')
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
                        edge = f"  {source} --> {target}"
                        if source != target and edge not in edges:
                            edges.append(edge)
        for name, call in module.get("module_calls", {}).items():
            visit(call.get("module", {}), scope + ["module", name])

    visit(root, [])
    return "# Terraform plan diagram\n\n```mermaid\n" + "\n".join(lines + edges) + "\n```\n"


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
