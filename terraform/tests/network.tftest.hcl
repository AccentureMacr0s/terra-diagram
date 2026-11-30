mock_provider "aws" {}

# Generic smoke test: whatever architecture the agent generated must plan offline.
run "plan_offline" {
  command = plan
}
