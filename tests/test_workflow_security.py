import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def workflow_issues(text):
    issues = []
    pr = bool(re.search(r"(?m)^\s+pull_request(?:_target)?\s*:", text))
    if "pull_request_target:" in text:
        issues.append("pull_request_target is forbidden")
    if pr and (not re.search(r"(?m)^  contents: read\s*$", text)
               or re.search(r"(?m)^\s+(contents|id-token): write\s*", text)):
        issues.append("PR workflow must not have write or OIDC permissions")
    if pr and re.search(r"\b(?:git\s+push|gh\s+pr\s+merge)\b", text):
        issues.append("PR workflow must not publish")
    for action in re.findall(r"(?m)^\s*-?\s*uses:\s*([^\s#]+)", text):
        if not re.fullmatch(r"[^@\s]+@[0-9a-f]{40}", action):
            issues.append("action is not pinned to a SHA")
    for match in re.finditer(r"(?m)^\s*- uses: actions/checkout@[^\n]+\n", text):
        rest = text[match.end():]
        step = re.split(r"(?m)^\s+- (?:uses|name|run):", rest, maxsplit=1)[0]
        if "persist-credentials: false" not in step:
            issues.append("checkout persists credentials")
    return issues


class WorkflowSecurityTests(unittest.TestCase):
    def test_all_workflows_enforce_read_only_prs_and_immutable_actions(self):
        for path in sorted((ROOT / ".github/workflows").glob("*.yml")):
            with self.subTest(path=path.name):
                self.assertEqual(workflow_issues(path.read_text(encoding="utf-8")), [])

    def test_malicious_pr_workflow_is_rejected(self):
        malicious = """on:
  pull_request:
permissions:
  contents: write
jobs:
  execute:
    steps:
      - uses: actions/checkout@v4
      - run: git push origin HEAD:master
"""
        issues = workflow_issues(malicious)
        self.assertIn("PR workflow must not have write or OIDC permissions", issues)
        self.assertIn("PR workflow must not publish", issues)
        self.assertIn("action is not pinned to a SHA", issues)
        self.assertIn("checkout persists credentials", issues)

    def test_documentation_downloads_are_verified_before_use(self):
        text = (ROOT / ".github/workflows/docs.yml").read_text(encoding="utf-8")
        for name, digest, use in (
            ("terraform-docs.tar.gz", "dd741a0ece81059a478684b414d95d72b8b74fa58f50ac4036b4e8b56130d64b", "tar -xzf"),
            ("drawio.deb", "ffd8c110f1df8cde26a7fbd801212bd8381d257879f424a2191ec4cc491aa50b", "sudo apt-get install"),
        ):
            self.assertLess(text.index(digest), text.index(use))
            self.assertIn(name, text)
        self.assertNotIn("git push", text)
        hooks = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        self.assertRegex(hooks, r"(?m)^\s+rev: [0-9a-f]{40}\b")

    def test_authenticated_workflow_is_manual_and_master_only(self):
        text = (ROOT / ".github/workflows/plan-oidc.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", text)
        self.assertNotIn("pull_request:", text)
        self.assertIn("github.ref == 'refs/heads/master'", text)
        self.assertIn("!github.ref_protected", text)
        trust = (ROOT / "aws-oidc-trust.md").read_text(encoding="utf-8")
        self.assertIn("repo:AccentureMacr0s/terra-diagram:ref:refs/heads/master", trust)
        self.assertNotIn("repo:AccentureMacr0s/terra-diagram:*", trust)


if __name__ == "__main__":
    unittest.main()
