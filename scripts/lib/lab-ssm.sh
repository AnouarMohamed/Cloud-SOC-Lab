# Shared account, inventory, and Run Command helpers for lab health checks.
region=${LAB_REGION:-eu-west-3}
account=${LAB_ACCOUNT_ID:?Set LAB_ACCOUNT_ID to the reviewed lab account ID}
aws_args=(--region "$region" --no-cli-pager)
if [[ $(aws sts get-caller-identity "${aws_args[@]}" --query Account --output text) != "$account" ]]; then
  printf '%s\n' 'AWS account does not match LAB_ACCOUNT_ID.' >&2
  exit 1
fi

find_host() {
  aws ec2 describe-instances "${aws_args[@]}" \
    --filters Name=tag:Project,Values=SecuCorpCloudSOC "Name=tag:Name,Values=$1" Name=instance-state-name,Values=running \
    --output json | jq -er '[.Reservations[].Instances[].InstanceId] | select(length == 1) | .[0]'
}

run_ssm() {
  local instance=$1 command=$2 document=${3:-AWS-RunShellScript}
  local parameters command_id
  parameters=$(jq -nc --arg command "$command" '{commands:[$command],executionTimeout:["60"]}')
  command_id=$(aws ssm send-command "${aws_args[@]}" --document-name "$document" \
    --instance-ids "$instance" --parameters "$parameters" --query Command.CommandId --output text)
  aws ssm wait command-executed "${aws_args[@]}" --command-id "$command_id" --instance-id "$instance" || true
  aws ssm get-command-invocation "${aws_args[@]}" --command-id "$command_id" --instance-id "$instance" \
    --output json | jq -er 'if .Status == "Success" then .StandardOutputContent else error(.Status + ": " + .StandardErrorContent) end'
}
