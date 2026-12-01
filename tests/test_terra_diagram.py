import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import terra_diagram as td


class T(unittest.TestCase):
    def test_generate(self):
        tf = td.render_tf(td.parse_text("vpc main\nsubnet a vpc=main\nbucket assets"))
        self.assertIn('resource "aws_vpc" "main"', tf)
        self.assertIn("aws_vpc.main.id", tf)
        self.assertIn("block_public_acls", tf)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            td.parse_text("vpc")
        with self.assertRaises(ValueError):
            td.render_tf(td.parse_text("lambda x"))

    def test_diagram(self):
        plan = {"resource_changes": [
            {"address": "aws_vpc.main", "type": "aws_vpc", "name": "main", "change": {"actions": ["create"]}},
            {"address": "aws_subnet.a", "type": "aws_subnet", "name": "a", "change": {"actions": ["create"]}}],
            "configuration": {"root_module": {"resources": [
                {"address": "aws_subnet.a", "expressions": {"vpc_id": {"references": ["aws_vpc.main.id", "aws_vpc.main"]}}}]}}}
        self.assertIn("n1 --> n0", td.mermaid(plan))

    def test_diagram_module_instances_and_references(self):
        addresses = [
            "aws_vpc.main",
            'module.vpc["east.one"].aws_subnet.private[0]',
            'module.vpc["east.one"].aws_route_table.private',
            'module.vpc["west"].aws_subnet.private[0]',
            'module.vpc["west"].aws_route_table.private',
            "module.vpc_output_user.aws_instance.node",
            'module.vpc["east.one"].module.inner[0].aws_instance.node',
            'module.vpc["west"].module.inner[0].aws_instance.node',
        ]
        plan = {
            "resource_changes": [
                {"address": address, "type": "resource", "name": str(i),
                 "change": {"actions": ["create"]}}
                for i, address in enumerate(addresses)
            ],
            "configuration": {"root_module": {
                "module_calls": {
                    "vpc": {
                        "expressions": {"vpc_id": {"references": ["aws_vpc.main.id"]}},
                        "module": {
                            "resources": [
                                {"address": "aws_subnet.private", "expressions": {
                                    "vpc_id": {"references": ["var.vpc_id"]},
                                    "route": {"references": ["aws_route_table.private.id"]}}},
                                {"address": "aws_route_table.private"}],
                            "outputs": {"subnet": {"expression": {
                                "references": ["aws_subnet.private[0].id"]}}},
                            "module_calls": {"inner": {
                                "expressions": {"subnet": {"references": ["aws_subnet.private[0].id"]}},
                                "module": {"resources": [
                                {"address": "aws_instance.node", "expressions": {
                                    "nested": [{"references": ["var.subnet", "aws_instance.missing.id"]}]},
                                 "depends_on": ["aws_instance.node"]}]}}},
                        },
                    },
                    "vpc_output_user": {"module": {"resources": [
                        {"address": "aws_instance.node", "expressions": {
                            "subnet_id": {"references": ['module.vpc["east.one"].subnet']}}}]}},
                }}},
        }
        # A module output reference from the root resolves to that module's resource.
        plan["configuration"]["root_module"]["resources"] = [{
            "address": "aws_vpc.main",
            "expressions": {"unused": {"references": ['module.vpc["east.one"].subnet']}},
        }]
        # References inside a module are relative to that module, not its parent.
        diagram = td.mermaid(plan)
        for edge in ("n1 --> n0", "n1 --> n2", "n3 --> n0", "n3 --> n4", "n0 --> n1",
                     "n6 --> n1", "n7 --> n3"):
            self.assertIn(edge, diagram)
        for edge in ("n1 --> n4", "n3 --> n2", "n0 --> n3", "n5 --> n1",
                     "n6 --> n3", "n7 --> n1", "n6 --> n6", "None -->"):
            self.assertNotIn(edge, diagram)

    def test_diagram_module_depends_on_and_output_attributes(self):
        plan = {
            "resource_changes": [
                {"address": address, "type": "resource", "name": str(i),
                 "change": {"actions": ["create"]}}
                for i, address in enumerate(("aws_vpc.main", "module.vpc.aws_subnet.private[0]"))
            ],
            "configuration": {"root_module": {
                "resources": [{"address": "aws_vpc.main", "depends_on": ["module.vpc"],
                               "expressions": {"subnet": {
                                   "references": ["module.vpc.subnet.id"]}}}],
                "module_calls": {"vpc": {"module": {
                    "outputs": {"subnet": {"expression": {"references": ["aws_subnet.private"]}}},
                    "resources": [{"address": "aws_subnet.private"}],
                }}},
            }},
        }
        self.assertEqual(td.mermaid(plan).count("n0 --> n1"), 1)


if __name__ == "__main__":
    unittest.main()


class DrawioTest(unittest.TestCase):
    def test_drawio_has_aws_groups_and_edges(self):
        import os
        import sys

        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
        import drawio_diagram

        plan = {
            "resource_changes": [
                {"address": "aws_vpc.v", "type": "aws_vpc", "name": "v", "change": {"actions": ["create"]}},
                {"address": "aws_instance.i", "type": "aws_instance", "name": "i", "change": {"actions": ["create"]}},
            ],
            "configuration": {"root_module": {"resources": [
                {"address": "aws_instance.i", "expressions": {"x": {"references": ["aws_vpc.v"]}}}]}},
        }
        xml = drawio_diagram.render(plan, account="dev", region="eu-central-1")
        self.assertIn("group_account", xml)
        self.assertIn("resIcon=mxgraph.aws4.ec2", xml)
        self.assertIn('source="n_aws_vpc_v"', xml)


class OverviewTest(unittest.TestCase):
    def test_inventory_controls_resource_nodes(self):
        from xml.etree import ElementTree
        import overview_diagram

        plan = {"resource_changes": [
            {"address": "aws_lb.frontend"},
            {"address": "aws_instance.frontend"},
        ]}
        root = ElementTree.fromstring(overview_diagram.render(plan))
        cells = {cell.get("id"): cell for cell in root.iter("mxCell")}
        self.assertIn("nlb", cells)
        self.assertIn("frontend", cells)
        self.assertNotIn("backend", cells)
        self.assertNotIn("e-backend", cells)
        self.assertEqual(cells["e-nlb"].get("value"), "TCP 443")
        self.assertIn("dashed=1", cells["e-remote"].get("style"))
        self.assertIn("not provisioned", cells["e-remote"].get("value"))
