"""Validate the configured plan role for a selected account profile."""
import json
import re
import sys


def resolve(registry, profile):
    if profile not in ("dev", "test") or not isinstance(registry, dict):
        raise ValueError("invalid account profile")
    entry = registry.get(profile)
    if not isinstance(entry, dict):
        raise ValueError("account profile is missing")
    account, role, region = (entry.get(key) for key in ("account_id", "plan_role_arn", "region"))
    if not isinstance(account, str) or not re.fullmatch(r"[0-9]{12}", account):
        raise ValueError("invalid account ID")
    if account in {"123456789012", "123456789013", "123456789014"}:
        raise ValueError("replace the example account ID and role before using AWS")
    if role != f"arn:aws:iam::{account}:role/GitHubTerraformPlanRole":
        raise ValueError("plan role ARN must match the profile account and GitHubTerraformPlanRole")
    if not isinstance(region, str) or not re.fullmatch(r"[a-z]{2}(?:-gov)?-[a-z]+-[0-9]+", region):
        raise ValueError("invalid AWS region")
    return account, role, region


if __name__ == "__main__":
    try:
        with open("accounts/registry.json", encoding="utf-8") as file:
            account, role, region = resolve(json.load(file), sys.argv[1])
        with open(sys.argv[2], "a", encoding="utf-8") as output:
            output.write(f"account={account}\nrole={role}\nregion={region}\n")
    except (ValueError, OSError, IndexError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
