#!/usr/bin/env python3
"""Build a plan-shaped JSON from terraform/*.tf without terraform or AWS credentials.

usage: tf_to_plan.py TF_DIR OUT.json
Resources become `resource_changes` (action "create"; `count`/`for_each` resources count as 1)
and `type.name` references inside a resource body become dependency expressions, so the
output feeds terra_diagram.py, draw_diagram.py and drawio_diagram.py like a real `terraform show -json`.
"""
import glob
import json
import os
import re
import sys

HEADER = re.compile(r'^resource\s+"([a-z0-9_]+)"\s+"([^"]+)"\s*\{', re.M)


def parse(tf_dir):
    bodies = {}
    for path in sorted(glob.glob(os.path.join(tf_dir, "*.tf"))):
        text = open(path, encoding="utf-8").read()
        for m in HEADER.finditer(text):
            depth, i = 1, m.end()
            while depth and i < len(text):
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
            bodies[f"{m.group(1)}.{m.group(2)}"] = text[m.end():i]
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
