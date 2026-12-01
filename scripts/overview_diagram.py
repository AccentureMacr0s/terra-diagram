#!/usr/bin/env python3
"""Build a conceptual AWS overview from the offline, plan-shaped inventory."""
from xml.etree import ElementTree as ET

from drawio_diagram import COLORS, EDGE, GROUP, GROUPS, ICON


def render(plan):
    addresses = {item["address"] for item in plan["resource_changes"]}
    model = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(model, "diagram", name="Architecture overview", id="overview")
    graph = ET.SubElement(diagram, "mxGraphModel", grid="1", gridSize="10", page="1",
                          pageWidth="1600", pageHeight="1000")
    root = ET.SubElement(graph, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(cid, text, style, x, y, width, height, parent="1"):
        cell = ET.SubElement(root, "mxCell", id=cid, value=text, style=style,
                             parent=parent, vertex="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(width),
                      height=str(height), **{"as": "geometry"})

    def icon(cid, text, shape, family, x, y, parent="1"):
        gradient, fill = COLORS[family]
        vertex(cid, text, ICON % (gradient, fill, shape), x, y, 65, 65, parent)

    def edge(cid, source, target, label, proposed=False):
        style = EDGE + ("dashed=1;strokeColor=#888888;" if proposed else "")
        cell = ET.SubElement(root, "mxCell", id=cid, value=label, style=style,
                             parent="1", source=source, target=target, edge="1")
        ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})

    text = "rounded=1;whiteSpace=wrap;html=1;fillColor=#F2F3F3;strokeColor=#AAB7B8;fontColor=#232F3E;fontSize=14;"
    vertex("title", "Conceptual overview | offline inventory, not a deployed architecture",
           "text;html=1;fontSize=20;fontStyle=1;fontColor=#232F3E;", 30, 15, 1370, 40)
    vertex("user", "Remote user / client\n(concept)", text, 30, 180, 155, 65)
    vertex("domain", "Domain / DNS\n(not configured)", text, 30, 310, 155, 65)
    vertex("broker", "Remote session broker\n(planned, not deployed)", text, 30, 440, 155, 70)
    vertex("mock", "Offline mock inventory\n(no AWS calls)", text, 30, 590, 155, 65)
    vertex("cloud", "AWS Cloud", GROUP % GROUPS["cloud"], 250, 70, 1100, 750)
    vertex("account", "AWS account (dev / test / prod profiles are placeholders)",
           GROUP % GROUPS["account"], 20, 45, 1060, 670, "cloud")
    vertex("region", "Region (profile example: eu-central-1)", GROUP % GROUPS["region"],
           20, 45, 1020, 590, "account")
    vertex("vpc", "Private VPC / 3 availability zones", GROUP % GROUPS["vpc"],
           20, 45, 650, 470, "region")

    if "aws_lb.frontend" in addresses:
        icon("nlb", "Internal network\nload balancer", "elastic_load_balancing", "network", 55, 190, "vpc")
    if "aws_instance.frontend" in addresses:
        icon("frontend", "Chef frontends\n(count configurable)", "ec2", "compute", 260, 100, "vpc")
    if "aws_instance.backend" in addresses:
        icon("backend", "Chef backends\n(count configurable)", "ec2", "compute", 465, 190, "vpc")
    if "aws_cloudwatch_log_group.flow" in addresses:
        icon("logs", "VPC flow logs\nCloudWatch", "cloudwatch_2", "mgmt", 780, 110, "region")
    if "aws_iam_role.node" in addresses:
        icon("iam", "EC2 role / SSM\ninstance profile", "identity_and_access_management", "security", 780, 330, "region")
    if {"aws_lb.frontend", "aws_instance.frontend"} <= addresses:
        edge("e-nlb", "nlb", "frontend", "TCP 443")
    if {"aws_instance.frontend", "aws_instance.backend"} <= addresses:
        edge("e-backend", "frontend", "backend", "TCP 5432, 9200, 9300,\n2379, 2380, 7331")
    if {"aws_vpc.this", "aws_cloudwatch_log_group.flow"} <= addresses:
        edge("e-logs", "vpc", "logs", "VPC flow logs")
    if {"aws_iam_role.node", "aws_instance.frontend"} <= addresses:
        edge("e-iam", "iam", "frontend", "instance profile")
    edge("e-user", "user", "domain", "illustrative", True)
    edge("e-domain", "domain", "broker", "illustrative", True)
    if "aws_lb.frontend" in addresses:
        edge("e-remote", "broker", "nlb", "private access not provisioned", True)
    edge("e-mock", "mock", "account", "illustrative profiles", True)
    vertex("legend", "Solid: Terraform-configured relationship   |   Dashed: conceptual only; not provisioned\n"
           "Inventory is parsed from Terraform source, not a Terraform plan or evidence of deployed resources.",
           text, 250, 840, 1100, 55)
    ET.indent(model)
    return ET.tostring(model, encoding="unicode") + "\n"
