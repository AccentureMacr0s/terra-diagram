# AWS OIDC setup (one-time, per account)

1. IAM → Identity providers → add `token.actions.githubusercontent.com`, audience `sts.amazonaws.com`.
2. Create role `GitHubTerraformPlanRole` with a **read-only** policy (e.g. `ReadOnlyAccess`) and this trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
      "StringLike": {"token.actions.githubusercontent.com:sub": "repo:AccentureMacr0s/terra-diagram:*"}
    }
  }]
}
```
3. Add repository variables: `AWS_ACCOUNT_ID`, `AWS_ACCOUNT_NAME`, `AWS_REGION`, `AWS_PLAN_ROLE_ARN`.
