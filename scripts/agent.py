#!/usr/bin/env python3
"""Legacy LLM-based Terraform generator; not used by the Copilot workflow or CI.

usage: agent.py REQUEST_FILE TERRAFORM_DIR [MAX_ITERATIONS]

Reads an explicitly supplied request file and asks GitHub Models (authenticated with
GITHUB_TOKEN) to create/edit/delete Terraform files, then validates them. Use
request.txt with the interactive Terraform Architect instead; this utility is retained
only for legacy, manually invoked experiments and is not a substitute for Terraform
authoring or validation by the repository's primary workflow.
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

API = "https://models.github.ai/inference/chat/completions"
MODEL = os.environ.get("AGENT_MODEL", "openai/gpt-4.1")
PROTECTED = {"versions.tf", "main.tf"}  # terraform block + provider/mock wiring
TESTS_DIR = "tests"

SYSTEM = """You are a Terraform engineer. Turn the user's request into AWS Terraform.
Rules:
- Use plain `resource` blocks only: no registry/git modules and no data sources
  (plans must work offline with mock providers and without AWS API calls).
- Never touch versions.tf or main.tf (they hold the provider, `aws_region` and `mock` variables).
- Every variable needs a default. Use var.aws_region for the region.
- Be secure by default so checkov passes: encryption, IMDSv2, no 0.0.0.0/0 ingress,
  described security-group rules, flow logs, private subnets. Where a check cannot apply,
  add `# checkov:skip=<ID>:<reason>` inside the resource block.
- Output files must be valid, `terraform fmt`-formatted HCL.
Reply with JSON only: {"files": {"<name>.tf": "<content>"}, "delete": ["<name>.tf"]}.
Return the complete content of every file you write. Delete files that no longer apply."""


def read_tf(tf_dir):
    return {f: open(os.path.join(tf_dir, f), encoding="utf-8").read()
            for f in sorted(os.listdir(tf_dir)) if f.endswith(".tf")}


def ask_llm(request, files, errors, token):
    user = f"Request:\n{request}\n\nCurrent files:\n" + json.dumps(files, indent=1)
    if errors:
        user += f"\n\nValidation errors to fix:\n{errors[-6000:]}"
    body = json.dumps({"model": MODEL, "temperature": 0,
                       "response_format": {"type": "json_object"},
                       "messages": [{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(API, body, {"Authorization": f"Bearer {token}",
                                             "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(json.load(resp)["choices"][0]["message"]["content"])


def apply_changes(tf_dir, change):
    ok = re.compile(r"^[A-Za-z0-9_-]+\.tf$")
    for name in change.get("delete", []):
        if ok.match(name) and name not in PROTECTED:
            path = os.path.join(tf_dir, name)
            if os.path.exists(path):
                os.remove(path)
    for name, content in change.get("files", {}).items():
        if ok.match(name) and name not in PROTECTED:
            with open(os.path.join(tf_dir, name), "w", encoding="utf-8") as f:
                f.write(content)


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)


def validate(tf_dir):
    """Return '' when all gates pass, else the combined error output."""
    run(["terraform", "fmt", "-recursive"], tf_dir)
    steps = [(["terraform", "init", "-backend=false", "-input=false"], "init"),
             (["terraform", "validate", "-no-color"], "validate"),
             (["checkov", "-d", ".", "--framework", "terraform", "--compact", "--quiet"], "checkov")]
    for cmd, label in steps:
        code, out = run(cmd, tf_dir)
        if code:
            return f"[{label}]\n{out}"
    return ""


def main(argv):
    if len(argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    request = open(argv[1], encoding="utf-8").read().strip()
    tf_dir = argv[2]
    attempts = int(argv[3]) if len(argv) > 3 else 5
    token = os.environ.get("GITHUB_TOKEN")
    errors = ""
    for i in range(1, attempts + 1):
        if token:
            print(f"agent iteration {i}: asking {MODEL}")
            apply_changes(tf_dir, ask_llm(request, read_tf(tf_dir), errors, token))
        else:
            print("no GITHUB_TOKEN: validating existing Terraform only")
        errors = validate(tf_dir)
        if not errors:
            print("terraform fmt/validate and checkov passed")
            return 0
        print(errors)
        if not token:
            break
    print("agent could not produce passing Terraform", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
