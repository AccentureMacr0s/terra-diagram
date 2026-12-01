import copy
import io
import json
import os
import sys
import unittest
import zipfile
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import architecture_model
import plan_report
import repository_compare


MODEL = {"version": 1, "resources": [
    {"address": "aws_vpc.main"},
    {"address": "aws_subnet.private", "depends_on": ["aws_vpc.main"],
     "properties": {"vpc": "main", "cidr": "10.0.1.0/24"}},
]}


def archive(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for path, content in files.items():
            z.writestr("repo/" + path, content)
    return buf.getvalue()


class ModelTests(unittest.TestCase):
    def test_validation_rejects_bad_graphs(self):
        for resources in (
            [{"address": "aws_vpc.main"}, {"address": "aws_vpc.main"}],
            [{"address": "aws_vpc.main", "depends_on": ["aws_vpc.absent"]}],
            [{"address": "aws_vpc.main", "depends_on": ["aws_vpc.other"]},
             {"address": "aws_vpc.other", "depends_on": ["aws_vpc.main"]}],
        ):
            with self.subTest(resources=resources), self.assertRaises(ValueError):
                architecture_model.validate({"version": 1, "resources": resources})

    def test_diff_and_generation(self):
        new = copy.deepcopy(MODEL)
        new["resources"][1]["properties"]["cidr"] = "10.0.2.0/24"
        new["resources"].append({"address": "aws_db_instance.db"})
        self.assertEqual(architecture_model.diff(MODEL, new)["changed"], ["aws_subnet.private"])
        self.assertEqual(architecture_model.diff(MODEL, new)["added"], ["aws_db_instance.db"])
        self.assertIsNotNone(architecture_model.diff(new, MODEL)["warning"])
        self.assertIn("aws_vpc.main.id", architecture_model.generate(MODEL))
        with self.assertRaisesRegex(ValueError, "unsupported"):
            architecture_model.generate(new)
        new = copy.deepcopy(MODEL)
        new["resources"][1]["properties"]["cidr"] = '10.0.0.0/24"\nmalicious'
        with self.assertRaisesRegex(ValueError, "invalid IPv4"):
            architecture_model.generate(new)
        new = copy.deepcopy(MODEL)
        new["resources"][0]["depends_on"] = ["aws_s3_bucket.bucket"]
        new["resources"].append({"address": "aws_s3_bucket.bucket"})
        with self.assertRaisesRegex(ValueError, "cannot represent dependencies"):
            architecture_model.generate(new)

    def test_diagrams_include_unknown_types_and_edges(self):
        model = {"version": 1, "resources": [
            {"address": "aws_db_instance.db"},
            {"address": "aws_something_else.app", "depends_on": ["aws_db_instance.db"]},
        ]}
        diagram = architecture_model.mermaid(model)
        self.assertIn("not a Terraform plan", diagram)
        self.assertIn("n1 --> n0", diagram)
        root = ElementTree.fromstring(architecture_model.drawio(model))
        cells = {cell.get("id"): cell for cell in root.iter("mxCell")}
        self.assertIn("n_aws_something_else_app", cells)
        self.assertTrue(any(cell.get("source") == "n_aws_db_instance_db"
                            and cell.get("target") == "n_aws_something_else_app"
                            for cell in cells.values()))


class PlanTests(unittest.TestCase):
    def test_deletion_and_both_replacement_orders(self):
        changes = [{"address": f"aws_instance.{i}", "change": {"actions": actions}}
                   for i, actions in enumerate((["delete"], ["delete", "create"],
                                                ["create", "delete"], ["update"]))]
        plan = {"format_version": "1.2", "terraform_version": "1.9.8",
                "planned_values": {}, "resource_changes": changes}
        result = plan_report.report(plan)
        self.assertEqual([x["replacement"] for x in result["destructive_changes"]], [False, True, True])
        self.assertIsNotNone(result["warning"])
        self.assertIsNone(plan_report.report({**plan, "resource_changes": []})["warning"])
        with self.assertRaises(ValueError):
            plan_report.report({"resource_changes": []})


class RepositoryTests(unittest.TestCase):
    def test_static_inventory_and_comparison(self):
        left = repository_compare.inspect_zip(archive({
            "main.tf": 'module "vpc" {\n source = "terraform-aws-modules/vpc/aws"\n}\n'
                       'resource "aws_vpc" "main" {\n cidr_block = "10.0.0.0/16"\n}\n',
            "variables.tf.json": "{}",
        }))
        right = repository_compare.inspect_zip(archive({
            "main.tf": 'module "vpc" {\n source = "terraform-aws-modules/vpc/aws"\n version = "5.0.0"\n}\n'
                       'resource "aws_s3_bucket" "logs" {}\n',
        }))
        report = repository_compare.compare({"repository": "a/left", **left},
                                            {"repository": "b/right", **right})
        self.assertEqual(report["module_sources"]["common"], ["terraform-aws-modules/vpc/aws"])
        self.assertEqual(report["resource_types"]["only_left"], ["aws_vpc"])
        self.assertEqual(len(report["recommendations"]), 2)

    def test_rejects_invalid_url_and_parse_failure(self):
        for url in ("http://github.com/x/y", "https://github.com/x/y/tree/main",
                    "https://github.com.evil.example/x/y"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                repository_compare.inventory(url)
        with self.assertRaisesRegex(ValueError, "cannot parse"):
            repository_compare.inspect_zip(archive({"bad.tf": "resource {"}))
        with self.assertRaisesRegex(ValueError, "invalid or duplicate"):
            repository_compare.inspect_zip(archive({"../bad.tf": ""}))

    @patch("repository_compare.fetch")
    def test_public_repo_is_fetched_by_immutable_sha(self, fetch):
        sha = "a" * 40
        fetch.side_effect = [json.dumps({"private": False}).encode(),
                             json.dumps({"sha": sha}).encode(),
                             archive({"main.tf": 'resource "aws_vpc" "a" {}'})]
        result = repository_compare.inventory("https://github.com/org/repo.git")
        self.assertEqual(result["commit"], sha)
        self.assertEqual(fetch.call_args_list[-1].args[0],
                         f"https://codeload.github.com/org/repo/zip/{sha}")
        self.assertEqual(result["resources"][0]["address"], "aws_vpc.a")


if __name__ == "__main__":
    unittest.main()
