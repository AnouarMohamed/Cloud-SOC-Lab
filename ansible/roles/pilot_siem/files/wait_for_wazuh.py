"""Wait for the guest installer without holding an interactive SSM session."""

import argparse
import time

import boto3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("instance_id")
    args = parser.parse_args()
    client = boto3.client("ssm", region_name=args.region)
    check = """
set -eu
while :; do
    state=$(systemctl show secucorp-wazuh-install.service -p SubState --value)
    case "$state" in
        exited)
            test "$(systemctl show secucorp-wazuh-install.service -p ExecMainStatus --value)" = 0
            exit
            ;;
        failed|dead) exit 1 ;;
    esac
    sleep 5
done
"""
    command_id = client.send_command(
        InstanceIds=[args.instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [check], "executionTimeout": ["900"]},
    )["Command"]["CommandId"]

    deadline = time.monotonic() + 920
    while time.monotonic() < deadline:
        try:
            result = client.get_command_invocation(
                CommandId=command_id, InstanceId=args.instance_id
            )
        except client.exceptions.InvocationDoesNotExist:
            time.sleep(5)
            continue
        status = result["Status"]
        if status == "Success":
            print("Wazuh installation finished.")
            return
        if status not in {"Pending", "InProgress", "Delayed", "Cancelling"}:
            raise SystemExit(f"Installer check ended with status {status}.")
        time.sleep(10)
    raise SystemExit("Timed out waiting for Wazuh installer status.")


if __name__ == "__main__":
    main()
