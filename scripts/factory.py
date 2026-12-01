#!/usr/bin/env python3
"""Architecture model, real plan report and public-repository comparison CLI."""
import argparse
import json
import sys
import zipfile
from pathlib import Path

import architecture_model
import plan_report


def read_json(path):
    if path == "-":
        return json.load(sys.stdin)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "generate", "mermaid", "drawio", "plan-report"):
        sub = commands.add_parser(command)
        sub.add_argument("input")
        if command in ("generate", "mermaid", "drawio"):
            sub.add_argument("output")
    sub = commands.add_parser("diff")
    sub.add_argument("before")
    sub.add_argument("after")
    sub = commands.add_parser("compare-repos")
    sub.add_argument("left")
    sub.add_argument("right")
    args = parser.parse_args(argv)
    try:
        if args.command == "compare-repos":
            import repository_compare
            result = repository_compare.compare(repository_compare.inventory(args.left),
                                                repository_compare.inventory(args.right))
        elif args.command == "diff":
            result = architecture_model.diff(read_json(args.before), read_json(args.after))
        elif args.command == "plan-report":
            result = plan_report.report(read_json(args.input))
        elif args.command == "validate":
            resources = architecture_model.validate(read_json(args.input))
            result = {"valid": True, "resources": len(resources)}
        else:
            model = read_json(args.input)
            output = getattr(architecture_model, args.command)(model)
            Path(args.output).write_text(output, encoding="utf-8")
            return 0
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, OSError, ImportError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
