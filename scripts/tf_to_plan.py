#!/usr/bin/env python3
"""Build an approximate source inventory without Terraform or AWS credentials.

usage: tf_to_plan.py TF_DIR OUT.json
The diagram-compatible shape uses synthetic "create" actions; it is not a plan.
Only root *.tf resource blocks are inventoried; modules, instance counts, state and
expression semantics are not evaluated. Dependency detection is approximate.
"""
import glob
import json
import os
import re
import sys

import hcl2
from lark.exceptions import LarkError

def parse(tf_dir):
    bodies = {}
    for path in sorted(glob.glob(os.path.join(tf_dir, "*.tf"))):
        try:
            with open(path, encoding="utf-8") as file:
                parsed = hcl2.load(file)
        except LarkError as exc:
            raise ValueError(f"cannot parse Terraform source: {path}") from exc
        for block in parsed.get("resource", []):
            for typ, instances in block.items():
                for name, body in instances.items():
                    address = f"{typ}.{name}"
                    if address in bodies:
                        raise ValueError(f"duplicate resource in source: {address}")
                    bodies[address] = json.dumps(body)
    changes, resources = [], []
    for addr, body in bodies.items():
        typ, name = addr.split(".")
        changes.append({"address": addr, "type": typ, "name": name, "change": {"actions": ["create"]}})
        refs = sorted({r for r in re.findall(r"\b([a-z0-9_]+\.[A-Za-z0-9_]+)\b", body) if r in bodies and r != addr})
        resources.append({"address": addr, "expressions": {"deps": {"references": refs}}})
    return {"resource_changes": changes, "configuration": {"root_module": {"resources": resources}}}


def main(argv):
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[2], "w", encoding="utf-8") as f:
        json.dump(parse(argv[1]), f, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
