# AWS OIDC setup (one-time, per account)

1. IAM → Identity providers → add `token.actions.githubusercontent.com`, audience `sts.amazonaws.com`.
2. Create role `GitHubTerraformPlanRole` with a least-privilege **read-only** policy
   including any necessary state-backend read/lock permissions. Use this exact branch
   subject; replace `<ACCOUNT_ID>`:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:AccentureMacr0s/terra-diagram:ref:refs/heads/master"
      }
    }
  }]
}
```
3. Replace all placeholder IDs and ARNs in `accounts/registry.json` with verified
   account profiles. The workflow rejects example IDs, mismatched account IDs and
   roles other than `GitHubTerraformPlanRole`; STS also checks the returned account.
4. Protect `master` with a ruleset requiring reviewed PRs and restrict who may dispatch workflows and manage repository
   settings, and restrict repository/Actions artifact access. Artifact access follows
   repository Actions permissions; retention is one day, not per-artifact ACLs.
5. Keep any apply role separate with a separately controlled trust policy and permissions;
   this repository contains no apply workflow.

The workflow does not use a GitHub Environment: environment jobs issue a subject of
`repo:AccentureMacr0s/terra-diagram:environment:NAME`, not the branch subject above.
Do not broaden this trust to add an environment subject without independently enforcing
master-only deployment rules and required reviewers on that environment. Branch
protection and restricted dispatch are required. The prod profile is disabled until
a separately configured environment-scoped role, protected environment and approval
policy are in place; this workflow is not production-ready.

The workflow fails closed when GitHub reports that `master` has no branch rules.
That check does not verify the strength of the rules or protect against an attacker
modifying a weakly protected workflow; configure and audit the rules and deployed IAM
trust independently. The repository's IAM policy is documentation, not enforcement.
