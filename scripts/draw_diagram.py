#!/usr/bin/env python3
"""Render a Terraform plan JSON as a PNG using the open-source `diagrams` AWS icon set.

usage: draw_diagram.py plan.json OUT_BASENAME   (writes OUT_BASENAME.png)
Only the main resources are drawn; rules, policies and attachments are folded away.
"""
import json
import re
import sys

import terra_diagram

# terraform type -> (diagrams module, class)
ICONS = {
    "aws_vpc": ("network", "VPC"),
    "aws_subnet": ("network", "PrivateSubnet"),
    "aws_internet_gateway": ("network", "InternetGateway"),
    "aws_nat_gateway": ("network", "NATGateway"),
    "aws_route_table": ("network", "RouteTable"),
    "aws_lb": ("network", "ELB"),
    "aws_alb": ("network", "ALB"),
    "aws_instance": ("compute", "EC2"),
    "aws_autoscaling_group": ("compute", "AutoScaling"),
    "aws_lambda_function": ("compute", "Lambda"),
    "aws_eks_cluster": ("compute", "EKS"),
    "aws_db_instance": ("database", "RDS"),
    "aws_dynamodb_table": ("database", "Dynamodb"),
    "aws_s3_bucket": ("storage", "S3"),
    "aws_efs_file_system": ("storage", "EFS"),
    "aws_ebs_volume": ("storage", "EBS"),
    "aws_iam_role": ("security", "IAMRole"),
    "aws_kms_key": ("security", "KMS"),
    "aws_security_group": ("network", "Nacl"),
    "aws_cloudwatch_log_group": ("management", "Cloudwatch"),
    "aws_cloudwatch_metric_alarm": ("management", "Cloudwatch"),
    "aws_sns_topic": ("integration", "SNS"),
    "aws_sqs_queue": ("integration", "SQS"),
}


def _strip(addr):
    return re.sub(r'\[(?:"(?:\\.|[^"\\])*"|[0-9]+)\]$', "", addr)


def build_graph(plan, include_all=False):
    nodes = {}
    addresses = {}
    for rc in plan.get("resource_changes", []):
        if not include_all and rc["type"] not in ICONS:
            continue
        address = rc["address"] if include_all else _strip(rc["address"])
        addresses[rc["address"]] = address
        n = nodes.setdefault(address, {"type": rc["type"], "name": rc["name"], "count": 0,
                                       "instance_mode": rc.get("instance_mode")})
        n["count"] += 1
    edges = set()
    if not include_all:
        for source, target in terra_diagram.reference_edges(plan, addresses):
            if source != target:
                edges.add((target, source))
        return nodes, sorted(edges)
    for r in plan.get("configuration", {}).get("root_module", {}).get("resources", []):
        for ex in r.get("expressions", {}).values():
            for e in ex if isinstance(ex, list) else [ex]:
                if not isinstance(e, dict):
                    continue
                for ref in e.get("references", []):
                    dst = ref if include_all else ".".join(_strip(ref).split(".")[:2])
                    if r["address"] in nodes and dst in nodes and dst != r["address"]:
                        edges.add((dst, r["address"]))
    return nodes, sorted(edges)


def draw(plan, out):
    import importlib

    from diagrams import Cluster, Diagram

    nodes, edges = build_graph(plan)
    with Diagram("Requested AWS architecture", filename=out, outformat="png", show=False, direction="LR"):
        with Cluster("Terraform plan"):
            objs = {}
            for addr, n in nodes.items():
                mod, cls = ICONS[n["type"]]
                label = n["name"] + (f" ({n['instance_mode']}: unresolved)" if n["instance_mode"] else
                                     f" x{n['count']}" if n["count"] > 1 else "")
                objs[addr] = getattr(importlib.import_module(f"diagrams.aws.{mod}"), cls)(label)
        for src, dst in edges:
            objs[src] >> objs[dst]


def main(argv):
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        draw(json.load(f), argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
