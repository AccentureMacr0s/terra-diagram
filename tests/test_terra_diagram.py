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


if __name__ == "__main__":
    unittest.main()
