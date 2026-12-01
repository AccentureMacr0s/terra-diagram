import os
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import terra_diagram as td
import mock_plan_diagram
import tf_to_plan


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

    def test_deterministic_generator_rejects_injection_and_invalid_input(self):
        for text in (
            'vpc main cidr=${file("/tmp/secret")}',
            'subnet s vpc=main"]',
            'vpc main cidr=10.0.0.0/16 extra=ignored',
            'vpc main cidr=10.0.0.0/16 cidr=10.1.0.0/16',
            'vpc main ignored',
            'vpc main\nvpc main',
            'log_group audit retention=999',
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                td.render_tf(td.parse_text(text))

    def test_additional_deterministic_resource_types(self):
        items = td.parse_text("vpc main\nsecurity_group private vpc=main\nlog_group audit retention=30")
        rendered = td.render_tf(items)
        self.assertEqual(rendered, td.render_tf(items))
        self.assertIn('resource "aws_security_group" "private"', rendered)
        self.assertIn("vpc_id      = aws_vpc.main.id", rendered)
        self.assertIn('resource "aws_cloudwatch_log_group" "audit"', rendered)
        self.assertIn("retention_in_days = 30", rendered)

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

    def test_drawio_graph_preserves_module_instances_and_edges(self):
        from draw_diagram import build_graph
        plan = {
            "resource_changes": [
                {"address": a, "type": t, "name": n, "change": {"actions": ["create"]}}
                for a, t, n in (
                    ('module.net["east"].aws_vpc.main', "aws_vpc", "main"),
                    ('module.net["east"].aws_subnet.private[0]', "aws_subnet", "private"),
                    ('module.net["east"].aws_subnet.private[1]', "aws_subnet", "private"),
                    ('module.net["west"].aws_vpc.main', "aws_vpc", "main"),
                    ('module.net["west"].aws_subnet.private["a]b"]', "aws_subnet", "private"),
                )
            ],
            "configuration": {"root_module": {"module_calls": {"net": {"module": {
                "resources": [
                    {"address": "aws_vpc.main"},
                    {"address": "aws_subnet.private", "expressions": {
                        "vpc_id": {"references": ["aws_vpc.main.id"]}}},
                ]}}}}},
        }
        nodes, edges = build_graph(plan)
        self.assertEqual(nodes['module.net["east"].aws_subnet.private']["count"], 2)
        self.assertEqual(nodes['module.net["west"].aws_subnet.private']["count"], 1)
        self.assertIn(('module.net["east"].aws_vpc.main',
                       'module.net["east"].aws_subnet.private'), edges)
        self.assertIn(('module.net["west"].aws_vpc.main',
                       'module.net["west"].aws_subnet.private'), edges)
        self.assertNotIn(('module.net["east"].aws_vpc.main',
                          'module.net["west"].aws_subnet.private'), edges)

    def test_source_inventory_uses_ast_and_marks_unknown_instances(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "main.tf").write_text('''
resource "aws_vpc" "main" {}
resource "aws_vpc" "other" {}
resource "aws_subnet" "private" {
  for_each = var.subnets
  vpc_id = aws_vpc.main.id
  tags = {
    escaped = "$${aws_vpc.other.id}"
    literal = "aws_vpc.other"
    selected = join(",", [for id in [aws_vpc.main.id] : id])
  }
}
resource "aws_subnet" "disabled" {
  count = 0
  vpc_id = aws_vpc.main.id
}
module "nested" { source = "./nested" }
''', encoding="utf-8")
            inventory = tf_to_plan.parse(directory)
            self.assertEqual(inventory["unresolved_modules"], ["nested"])
            subnet = next(r for r in inventory["resource_changes"] if r["name"] == "private")
            self.assertEqual(subnet["instance_mode"], "for_each")
            disabled = next(r for r in inventory["resource_changes"] if r["name"] == "disabled")
            self.assertEqual(disabled["instance_mode"], "count")
            resource = next(r for r in inventory["configuration"]["root_module"]["resources"]
                            if r["address"] == "aws_subnet.private")
            self.assertEqual(resource["expressions"]["deps"]["references"], ["aws_vpc.main"])
            self.assertIn("for_each: unresolved", td.mermaid(inventory))
            self.assertIn("count: unresolved", td.mermaid(inventory))
            import drawio_diagram
            drawio = drawio_diagram.render(inventory)
            self.assertIn("for_each: unresolved", drawio)
            self.assertIn("count: unresolved", drawio)
            Path(directory, "extra.tf.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not support"):
                tf_to_plan.parse(directory)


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
                {"address": "aws_cloudwatch_metric_alarm.health", "type": "aws_cloudwatch_metric_alarm",
                 "name": "health", "change": {"actions": ["create"]}},
            ],
            "configuration": {"root_module": {"resources": [
                {"address": "aws_instance.i", "expressions": {"x": {"references": ["aws_vpc.v"]}}}]}},
        }
        xml = drawio_diagram.render(plan, account="dev", region="eu-central-1")
        self.assertIn("group_account", xml)
        self.assertIn("resIcon=mxgraph.aws4.ec2", xml)
        self.assertIn('id="n_aws_cloudwatch_metric_alarm_health"', xml)
        self.assertIn('source="n_aws_vpc_v"', xml)


class OverviewTest(unittest.TestCase):
    def test_inventory_controls_resource_nodes(self):
        from xml.etree import ElementTree
        import overview_diagram

        plan = {"resource_changes": [
            {"address": "aws_lb.gateway"},
            {"address": "aws_instance.gateway"},
        ]}
        root = ElementTree.fromstring(overview_diagram.render(plan))
        cells = {cell.get("id"): cell for cell in root.iter("mxCell")}
        self.assertIn("nlb", cells)
        self.assertIn("gateway", cells)
        self.assertNotIn("session", cells)
        self.assertNotIn("e-session", cells)
        self.assertEqual(cells["e-nlb"].get("value"), "TCP 443")
        self.assertIn("dashed=1", cells["e-nlb"].get("style"))
        self.assertIn("dashed=1", cells["e-user"].get("style"))
        self.assertIn("restricted", cells["e-user"].get("value"))

    def test_gateway_alarm_is_shown_only_when_present(self):
        from xml.etree import ElementTree
        import overview_diagram

        plan = {"resource_changes": [{"address": "aws_lb.gateway"},
                                     {"address": "aws_cloudwatch_metric_alarm.gateway_unhealthy"}]}
        root = ElementTree.fromstring(overview_diagram.render(plan))
        cells = {cell.get("id"): cell for cell in root.iter("mxCell")}
        self.assertIn("alarm", cells)
        self.assertEqual(cells["e-alarm"].get("source"), "nlb")
        self.assertEqual(cells["e-alarm"].get("target"), "alarm")


class MockPlanDiagramTest(unittest.TestCase):
    def test_gateway_alarm_depends_on_load_balancer_and_target_group(self):
        root = os.path.join(os.path.dirname(__file__), "..", "terraform")
        inventory = tf_to_plan.parse(root)
        resources = inventory["configuration"]["root_module"]["resources"]
        alarm = next(r for r in resources if r["address"] == "aws_cloudwatch_metric_alarm.gateway_unhealthy")
        refs = alarm["expressions"]["deps"]["references"]
        self.assertIn("aws_lb.gateway", refs)
        self.assertIn("aws_lb_target_group.gateway", refs)

    def test_mock_plan_omits_values_and_instance_keys(self):
        inventory = {
            "resource_changes": [
                {"address": "aws_lb.gateway", "type": "aws_lb", "name": "gateway"},
                {"address": "aws_cloudwatch_metric_alarm.gateway_unhealthy",
                 "type": "aws_cloudwatch_metric_alarm", "name": "gateway_unhealthy"},
            ],
            "configuration": {"root_module": {"resources": [
                {"address": "aws_cloudwatch_metric_alarm.gateway_unhealthy",
                 "expressions": {"x": {"references": ["aws_lb.gateway"]}}}]}},
        }
        changes = [
            {"address": 'aws_lb.gateway["secret-instance-key"]', "type": "aws_lb",
             "name": "gateway", "mode": "managed", "change": {
                 "actions": ["create"], "after": {"password": "unmarked-secret"}}},
            {"address": "aws_cloudwatch_metric_alarm.gateway_unhealthy",
             "type": "aws_cloudwatch_metric_alarm", "name": "gateway_unhealthy",
             "mode": "managed", "change": {"actions": ["create"]}},
        ]
        events = [
            {"type": "test_plan", "@testfile": mock_plan_diagram.TEST_FILE,
             "@testrun": mock_plan_diagram.TEST_RUN, "test_plan": {"resource_changes": changes}},
            {"type": "test_run", "test_run": {"path": mock_plan_diagram.TEST_FILE,
             "run": mock_plan_diagram.TEST_RUN, "status": "pass"}},
            {"type": "test_summary", "test_summary": {"status": "pass"}},
        ]
        diagram = mock_plan_diagram.render((json.dumps(e) for e in events), inventory)
        self.assertIn("not deployed or a real AWS plan", diagram)
        self.assertIn("aws_cloudwatch_metric_alarm", diagram)
        self.assertIn("n1 --> n0", diagram)
        self.assertNotIn("secret", diagram)
        events[-1]["test_summary"]["status"] = "fail"
        with self.assertRaisesRegex(ValueError, "did not pass"):
            mock_plan_diagram.render((json.dumps(e) for e in events), inventory)
        events[-1]["test_summary"]["status"] = "pass"
        changes[0]["address"] = "module.other.aws_lb.gateway"
        with self.assertRaisesRegex(ValueError, "outside the root source inventory"):
            mock_plan_diagram.render((json.dumps(e) for e in events), inventory)
