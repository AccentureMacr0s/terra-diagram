import copy
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import architecture_model
import account_profile
import plan_report
import repository_compare
import tf_to_plan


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
        self.assertIn("n1", cells)
        self.assertTrue(any(cell.get("source") == "n0"
                            and cell.get("target") == "n1"
                            for cell in cells.values()))

    def test_nested_values_instances_and_references(self):
        first = 'module.cluster["east.one"].aws_instance.node[0]'
        second = 'module.cluster["west"].aws_instance.node["app"]'
        model = {"version": 1, "resources": [
            {"address": first, "properties": {"settings": [True, 2, 1.5, {"name": "node"}]}},
            {"address": second, "properties": {"target": {"$ref": first}}},
        ]}
        architecture_model.validate(model)
        self.assertIn("n1 --> n0", architecture_model.mermaid(model))
        root = ElementTree.fromstring(architecture_model.drawio(model))
        self.assertTrue(any(c.get("source") == "n0" and c.get("target") == "n1"
                            for c in root.iter("mxCell")))
        for invalid in ("module.cluster.aws_instance", "aws_instance.node[-1]", "data.aws_ami.test"):
            bad = copy.deepcopy(model)
            bad["resources"][0]["address"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                architecture_model.validate(bad)
        for value in ({"$ref": "aws_vpc.missing"}, {"$ref": first, "extra": 1}, None):
            bad = copy.deepcopy(model)
            bad["resources"][1]["properties"]["target"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                architecture_model.validate(bad)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            architecture_model.generate(model)


class PlanTests(unittest.TestCase):
    def test_sanitized_actions_and_sensitive_unknown_values(self):
        changes = [{"address": f"aws_instance.{i}", "change": {"actions": actions}}
                   for i, actions in enumerate((["delete"], ["delete", "create"],
                                                ["create", "delete"], ["update"], ["create"]))]
        changes[3]["address"] = 'aws_instance.node["secret-address"]'
        changes[3]["change"].update({
            "before": {"password": "secret-before"},
            "after": {"password": "secret-after", "unmarked": "secret-unmarked"},
            "before_sensitive": {"password": True},
            "after_unknown": {"nested": [{"id": True}]},
        })
        plan = {"format_version": "1.2", "terraform_version": "1.9.8",
                "planned_values": {
                    "root_module": {
                        "resources": [
                            {"address": "aws_instance.private",
                             "values": {"password": "secret-planned"},
                             "sensitive_values": {"password": True}}],
                        "child_modules": [{"resources": [
                            {"address": "module.child.aws_db_instance.db",
                             "values": {"password": "secret-nested"},
                             "sensitive_values": {"password": True}}]}]},
                    "outputs": {"secret": {"value": "secret-planned", "sensitive": True}}},
                "resource_changes": changes, "output_changes": {
                    "secret-output": {"actions": ["update"], "after": "secret-output-value",
                                      "after_sensitive": True, "after_unknown": True}}}
        result = plan_report.report(plan)
        self.assertEqual(result["resource_actions"], {"create": 1, "update": 1, "delete": 1,
                                                       "replace": 2, "read": 0, "no-op": 0})
        self.assertEqual(result["potentially_destructive_changes"], 3)
        self.assertEqual(result["resource_changes_with_sensitive_values"], 1)
        self.assertEqual(result["resource_changes_with_unknown_values"], 1)
        self.assertEqual(result["planned_resources_with_sensitive_values"], 2)
        self.assertEqual(result["planned_outputs_with_sensitive_values"], 1)
        self.assertEqual(result["output_changes_with_sensitive_values"], 1)
        self.assertEqual(result["output_changes_with_unknown_values"], 1)
        self.assertNotIn("secret", json.dumps(result))
        with self.assertRaises(ValueError):
            plan_report.report({"resource_changes": []})
        changes[0]["change"]["actions"] = ["unsupported"]
        with self.assertRaises(ValueError):
            plan_report.report(plan)


class AccountAndInventoryTests(unittest.TestCase):
    def test_role_must_match_profile_and_not_be_example_or_apply_role(self):
        entry = {"account_id": "222222222222", "region": "eu-central-1",
                 "plan_role_arn": "arn:aws:iam::222222222222:role/GitHubTerraformPlanRole"}
        self.assertEqual(account_profile.resolve({"dev": entry}, "dev")[0], "222222222222")
        for role in ("arn:aws:iam::333333333333:role/GitHubTerraformPlanRole",
                     "arn:aws:iam::222222222222:role/GitHubTerraformApplyRole"):
            with self.subTest(role=role), self.assertRaises(ValueError):
                account_profile.resolve({"dev": {**entry, "plan_role_arn": role}}, "dev")
        with self.assertRaises(ValueError):
            account_profile.resolve({"dev": {**entry, "account_id": "123456789012"}}, "dev")
        with self.assertRaises(ValueError):
            account_profile.resolve({"prod": entry}, "prod")

    def test_malformed_hcl_and_unsupported_generator_resource(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "bad.tf")
            with open(path, "w", encoding="utf-8") as file:
                file.write('resource "aws_vpc" "broken" {')
            with self.assertRaisesRegex(ValueError, "cannot parse"):
                tf_to_plan.parse(directory)
            with open(path, "w", encoding="utf-8") as file:
                file.write('# resource "aws_s3_bucket" "fake" {}\n'
                           'resource "aws_vpc" "main" { tags = { text = "}" } }\n')
            self.assertEqual([r["address"] for r in tf_to_plan.parse(directory)["resource_changes"]],
                             ["aws_vpc.main"])
        with self.assertRaisesRegex(ValueError, "unsupported"):
            architecture_model.generate({"version": 1, "resources": [{"address": "aws_db_instance.db"}]})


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
