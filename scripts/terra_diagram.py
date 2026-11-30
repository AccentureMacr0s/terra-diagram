#!/usr/bin/env python3
"""Text -> Terraform generator and Terraform plan JSON -> Mermaid diagram."""
import json
import re
import sys

NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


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
    for r in plan.get("configuration", {}).get("root_module", {}).get("resources", []):
        for ex in r.get("expressions", {}).values():
            if isinstance(ex, dict):
                for ref in ex.get("references", []):
                    base = ".".join(ref.split(".")[:2])
                    edge = f"  {ids.get(r['address'])} --> {ids.get(base)}"
                    if base in ids and base != r["address"] and edge not in edges:
                        edges.append(edge)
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
