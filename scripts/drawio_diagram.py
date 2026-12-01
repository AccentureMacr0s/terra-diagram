#!/usr/bin/env python3
"""Render a Terraform plan JSON as an editable draw.io file using the AWS 2019+ (aws4) shape library.

usage: drawio_diagram.py plan.json OUT.drawio [--account NAME_OR_ID] [--region REGION]

Layout: AWS Cloud > Account > Region > resources, without inferred VPC containment.
Edges represent configuration references, not verified network connections.
Resources with count > 1 are labelled "name xN".
No third-party dependencies; open the result at https://app.diagrams.net.
"""
import json
import sys
from xml.sax.saxutils import quoteattr

from draw_diagram import build_graph

ICON = 'sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=%s;gradientDirection=north;fillColor=%s;strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=12;fontStyle=0;aspect=fixed;shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.%s;'
COLORS = {
    "compute": ("#F78E04", "#D05C17"),
    "network": ("#945DF2", "#5A30B5"),
    "storage": ("#60A337", "#277116"),
    "database": ("#5A30B7", "#2E27AD"),
    "security": ("#F54749", "#C7131F"),
    "mgmt": ("#F34482", "#BC1356"),
    "integration": ("#F34482", "#BC1356"),
}
# terraform type -> (aws4 resIcon, colour family)
SHAPES = {
    "aws_vpc": ("vpc", "network"),
    "aws_subnet": ("vpc", "network"),
    "aws_internet_gateway": ("internet_gateway", "network"),
    "aws_nat_gateway": ("nat_gateway", "network"),
    "aws_route_table": ("route_53", "network"),
    "aws_lb": ("elastic_load_balancing", "network"),
    "aws_alb": ("elastic_load_balancing", "network"),
    "aws_instance": ("ec2", "compute"),
    "aws_autoscaling_group": ("auto_scaling2", "compute"),
    "aws_lambda_function": ("lambda", "compute"),
    "aws_eks_cluster": ("eks", "compute"),
    "aws_db_instance": ("rds", "database"),
    "aws_dynamodb_table": ("dynamodb", "database"),
    "aws_s3_bucket": ("s3", "storage"),
    "aws_efs_file_system": ("elastic_file_system", "storage"),
    "aws_ebs_volume": ("elastic_block_store", "storage"),
    "aws_iam_role": ("identity_and_access_management", "security"),
    "aws_kms_key": ("key_management_service", "security"),
    "aws_security_group": ("shield", "security"),
    "aws_cloudwatch_log_group": ("cloudwatch_2", "mgmt"),
    "aws_cloudwatch_metric_alarm": ("cloudwatch_2", "mgmt"),
    "aws_sns_topic": ("sns", "integration"),
    "aws_sqs_queue": ("sqs", "integration"),
}
GROUP = (
    "points=[[0,0],[0.25,0],[0.5,0],[0.75,0],[1,0],[1,0.25],[1,0.5],[1,0.75],[1,1],[0.75,1],[0.5,1],[0.25,1],[0,1],[0,0.75],[0,0.5],[0,0.25]];"
    "outlineConnect=0;gradientColor=none;html=1;whiteSpace=wrap;fontSize=12;fontStyle=0;container=1;collapsible=0;recursiveResize=0;"
    "verticalAlign=top;align=left;spacingLeft=30;%s"
)
GROUPS = {
    "cloud": "shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_aws_cloud_alt;strokeColor=#232F3E;fillColor=none;fontColor=#232F3E;",
    "account": "shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_account;strokeColor=#CD2264;fillColor=none;fontColor=#CD2264;",
    "region": "shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_region;strokeColor=#147EBA;fillColor=none;fontColor=#147EBA;dashed=1;",
    "vpc": "shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_vpc2;strokeColor=#8C4FFF;fillColor=none;fontColor=#AAB7B8;",
}
EDGE = "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=#545B64;strokeWidth=2;"
COLS, CELL_W, CELL_H, PAD = 4, 130, 120, 40


def render(plan, account="", region="", include_all=False):
    nodes, edges = build_graph(plan, include_all=include_all)
    addrs = sorted(nodes)
    rows = max(1, -(-len(addrs) // COLS))
    vpc_w, vpc_h = COLS * CELL_W + 2 * PAD, rows * CELL_H + 2 * PAD
    layers = [
        ("cloud", "AWS Cloud", 20),
        ("account", f"AWS account: {account}" if account else "AWS account", 20),
        ("region", f"Region: {region}" if region else "Region", 20),
    ]
    cells = []
    ids = {}

    def cell(cid, label, style, parent, x, y, w, h, vertex=True):
        ids[cid] = cid
        cells.append(
            f'<mxCell id={quoteattr(cid)} value={quoteattr(label)} style={quoteattr(style)} parent={quoteattr(parent)} vertex="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )

    w, h = vpc_w + 3 * 40, vpc_h + 3 * 40 + 20
    parent = "1"
    for i, (key, label, _) in enumerate(layers):
        gw, gh = w - i * 40, h - i * 40
        cell(f"g_{key}", label, GROUP % GROUPS[key], parent, 20 if i == 0 else 20, 20 if i == 0 else 40, gw - (0 if i == 0 else 0), gh)
        parent = f"g_{key}"
    node_ids = {addr: (f"n{i}" if include_all else "n_" + addr.replace(".", "_"))
                for i, addr in enumerate(addrs)}
    for i, addr in enumerate(addrs):
        n = nodes[addr]
        icon, fam = SHAPES.get(n["type"], ("general", "mgmt"))
        grad, fill = COLORS[fam]
        label = n["name"] + (f" ({n['instance_mode']}: unresolved)" if n["instance_mode"] else
                             f" x{n['count']}" if n["count"] > 1 else "")
        cell(
            node_ids[addr], label, ICON % (grad, fill, icon), parent,
            PAD + (i % COLS) * CELL_W + 25, PAD + (i // COLS) * CELL_H + 10, 60, 60,
        )
    for k, (src, dst) in enumerate(edges):
        cells.append(
            f'<mxCell id="e{k}" style={quoteattr(EDGE)} parent={quoteattr(parent)} '
            f'source={quoteattr(node_ids[src])} target={quoteattr(node_ids[dst])} edge="1">'
            '<mxGeometry relative="1" as="geometry"/></mxCell>'
        )
    title = ("Desired model (not a plan)" if include_all else
             "Offline source inventory (not a plan)" if plan.get("inventory_kind") else
             "Terraform plan configuration references")
    return (
        f'<mxfile host="app.diagrams.net"><diagram name={quoteattr(title)} id="terra">'
        '<mxGraphModel grid="1" gridSize="10" page="1" pageWidth="1600" pageHeight="1200"><root>'
        '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n"
    )


def main(argv):
    args, opts = [], {}
    it = iter(argv[1:])
    for a in it:
        if a in ("--account", "--region"):
            opts[a[2:]] = next(it, "")
        else:
            args.append(a)
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    with open(args[0], encoding="utf-8") as f:
        plan = json.load(f)
    with open(args[1], "w", encoding="utf-8") as f:
        f.write(render(plan, opts.get("account", ""), opts.get("region", "")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
