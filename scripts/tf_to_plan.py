#!/usr/bin/env python3
"""Build an approximate source inventory without Terraform or AWS credentials.

usage: tf_to_plan.py TF_DIR OUT.json
The diagram-compatible shape uses synthetic "create" actions; it is not a plan.
Only root *.tf resource blocks are inventoried; modules, instance counts, state and
expression semantics are not evaluated. Direct traversals are extracted from HCL syntax
trees; locals, modules and dynamic expressions may have unresolved dependencies.
"""
import glob
import json
import os
import sys

import hcl2
from lark import Tree
from lark.exceptions import LarkError


def direct_references(tree):
    """Extract direct root resource traversals, not strings or evaluated expressions."""
    for node in tree.find_data("get_attr_expr_term"):
        base, attr = node.children
        while isinstance(base, Tree) and base.data == "expr_term" and len(base.children) == 1:
            base = base.children[0]
        if (isinstance(base, Tree) and base.data == "identifier"
                and isinstance(attr, Tree) and attr.data == "get_attr"):
            identifier = attr.children[0]
            if isinstance(identifier, Tree) and identifier.data == "identifier":
                yield f"{base.children[0]}.{identifier.children[0]}"


def parse(tf_dir):
    bodies = {}
    if not os.path.isdir(tf_dir):
        raise ValueError(f"Terraform source directory does not exist: {tf_dir}")
    if glob.glob(os.path.join(tf_dir, "*.tf.json")):
        raise ValueError("source inventory does not support .tf.json; use a Terraform plan JSON")
    modules = []
    paths = sorted(glob.glob(os.path.join(tf_dir, "*.tf")))
    if not paths:
        raise ValueError(f"no root .tf files in {tf_dir}")
    for path in paths:
        try:
            with open(path, encoding="utf-8") as file:
                tree = hcl2.parses(file.read())
            parsed = hcl2.transform(tree, with_meta=True)
        except LarkError as exc:
            raise ValueError(f"cannot parse Terraform source: {path}") from exc
        blocks = {block.meta.line: block for block in tree.children[0].children
                  if isinstance(block, Tree) and block.data == "block"}
        modules.extend(name for block in parsed.get("module", []) for name in block)
        for block in parsed.get("resource", []):
            for typ, instances in block.items():
                for name, body in instances.items():
                    address = f"{typ}.{name}"
                    if address in bodies:
                        raise ValueError(f"duplicate resource in source: {address}")
                    bodies[address] = {
                        "references": set(direct_references(blocks[body["__start_line__"]])),
                        "instance_mode": "count" if "count" in body else
                                         "for_each" if "for_each" in body else None,
                    }
    changes, resources = [], []
    for addr, body in bodies.items():
        typ, name = addr.split(".")
        changes.append({"address": addr, "type": typ, "name": name,
                        "instance_mode": body["instance_mode"], "change": {"actions": ["create"]}})
        refs = sorted(r for r in body["references"] if r in bodies and r != addr)
        resources.append({"address": addr, "expressions": {"deps": {"references": refs}}})
    return {"inventory_kind": "source approximation, not a Terraform plan",
            "unresolved_modules": sorted(modules),
            "resource_changes": changes, "configuration": {"root_module": {"resources": resources}}}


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
