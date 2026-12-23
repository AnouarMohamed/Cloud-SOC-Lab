"""Run a PowerShell task without holding a Session Manager shell open."""

import sys
import time

import boto3


def main():
    region, instance = sys.argv[1:]
    ssm = boto3.client("ssm", region_name=region)
    command = ssm.send_command(
        InstanceIds=[instance],
        DocumentName="AWS-RunPowerShellScript",
        Parameters={"commands": [sys.stdin.read()], "executionTimeout": ["900"]},
        TimeoutSeconds=120,
    )["Command"]["CommandId"]
    deadline = time.monotonic() + 1020
    while time.monotonic() < deadline:
        try:
            result = ssm.get_command_invocation(CommandId=command, InstanceId=instance)
        except ssm.exceptions.InvocationDoesNotExist:
            time.sleep(3)
            continue
        status = result["Status"]
        if status not in {"Pending", "InProgress", "Delayed", "Cancelling"}:
            sys.stdout.write(result["StandardOutputContent"])
            if status != "Success":
                sys.stderr.write(result["StandardErrorContent"])
                raise SystemExit(f"SSM command {command} ended with status {status}")
            return
        time.sleep(3)
    raise SystemExit(f"SSM command {command} was still pending at the controller timeout")


if __name__ == "__main__":
    main()
