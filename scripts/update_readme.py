#!/usr/bin/env python3
"""Refresh the README architecture header: regenerate the mermaid diagram and draw.io file from terraform/*.tf.

usage: update_readme.py [README.md]
Replaces the block between <!-- BEGIN_DIAGRAM --> and <!-- END_DIAGRAM -->. Module docs live in the
separate <!-- BEGIN_TF_DOCS --> block, which terraform-docs maintains (see .terraform-docs.yml).
Run by pre-commit and by the `docs` workflow, so diagrams are visible on GitHub without any artifact download.
"""
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import drawio_diagram  # noqa: E402
import overview_diagram  # noqa: E402
import terra_diagram  # noqa: E402
import tf_to_plan  # noqa: E402

BLOCK = re.compile(r"(<!-- BEGIN_DIAGRAM -->).*?(<!-- END_DIAGRAM -->)", re.S)


def main(argv):
    readme = argv[1] if len(argv) > 1 else os.path.join(ROOT, "README.md")
    plan = tf_to_plan.parse(os.path.join(ROOT, "terraform"))
    diagram = terra_diagram.mermaid(plan).split("\n", 2)[2].strip().replace(" [+]", "")
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "architecture.drawio"), "w", encoding="utf-8") as f:
        f.write(drawio_diagram.render(plan, account=os.environ.get("AWS_ACCOUNT_NAME", ""), region=os.environ.get("AWS_REGION", "")))
    with open(os.path.join(ROOT, "docs", "overview.drawio"), "w", encoding="utf-8") as f:
        f.write(overview_diagram.render(plan))
    with open(os.path.join(ROOT, "docs", "diagram.md"), "w", encoding="utf-8") as f:
        f.write("# Offline Terraform source inventory (not a plan)\n\n" + diagram + "\n")
    text = open(readme, encoding="utf-8").read()
    new = BLOCK.sub(lambda m: f"{m.group(1)}\n{diagram}\n\n[Open the editable draw.io version](docs/architecture.drawio)\n{m.group(2)}", text)
    if new != text:
        with open(readme, "w", encoding="utf-8") as f:
            f.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
