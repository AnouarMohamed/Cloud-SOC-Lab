"""Explicit command dispatcher; starting the toolbox performs no cloud operation."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = {
    "evidence-gate": "playbooks/check_response_readiness.py",
    "store-evidence": "forensics/store_evidence.py",
    "iris-case": "playbooks/wazuh_to_iris.py",
    "import-dashboards": "scripts/import-soc-dashboard.py",
}


def main():
    if len(sys.argv) == 1 or sys.argv[1] in {"--help", "-h", "help"}:
        print("SecuCorp operator toolbox\n\nUsage: toolbox COMMAND [arguments]\n")
        for command in COMMANDS:
            print("  " + command)
        print("\nEach command accepts --help. Supply credentials and private inputs at runtime.")
        return
    command = sys.argv[1]
    if command not in COMMANDS:
        raise SystemExit("Unknown command. Use --help to list commands.")
    raise SystemExit(subprocess.call([sys.executable, str(ROOT / COMMANDS[command]), *sys.argv[2:]]))


if __name__ == "__main__":
    main()
