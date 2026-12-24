"""Escalate one indexed Wazuh alert into a local IRIS review case."""

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
from html import escape
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import ssl
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import boto3

from prepare_iris_local import SECRET_NAME


def save_state(path, state):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w") as stream:
        json.dump(state, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def alert_context(source, event_time):
    rule = source["rule"]
    result = {
        "timestamp": event_time,
        "rule": {"id": str(rule["id"]), "level": int(rule["level"])},
        "agent": {},
        "data": {},
    }
    agent = source.get("agent", {})
    for field in ("id", "name"):
        value = agent.get(field)
        if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,128}", value):
            result["agent"][field] = value
    for field, section in (("ip", "agent"), ("srcip", "data"), ("dstip", "data")):
        try:
            result[section][field] = str(ip_address(source.get(section, {}).get(field)))
        except ValueError:
            continue
    return result


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alert", type=Path, help="One real OpenSearch hit")
    parser.add_argument("--ca", required=True, type=Path)
    parser.add_argument("--customer-id", required=True, type=int)
    parser.add_argument("--state", required=True, type=Path, help="Private journal directory")
    parser.add_argument("--recover-case-id", type=int, help="Attach to a reviewed, partially created IRIS case")
    args = parser.parse_args()

    hit = json.loads(args.alert.read_text())
    index, document_id = hit["_index"], hit["_id"]
    if not re.fullmatch(r"wazuh-alerts-4\.x-[0-9.]+", index):
        parser.error("Provide a hit from the Wazuh alert index.")
    if args.customer_id < 1 or not re.fullmatch(r"[A-Za-z0-9_-]+", document_id):
        parser.error("Invalid IRIS customer or Wazuh document ID.")
    source = hit["_source"]
    rule = source["rule"]
    if not re.fullmatch(r"[0-9]+", str(rule["id"])):
        parser.error("Invalid Wazuh rule ID.")
    event_time = datetime.fromisoformat(source["timestamp"])
    if event_time.utcoffset() is None:
        parser.error("Wazuh event timestamp must include a UTC offset.")
    event_time = event_time.astimezone(timezone.utc).isoformat(timespec="seconds")
    source_ref = f"{index}:{document_id}"
    key = hashlib.sha256(source_ref.encode()).hexdigest()
    args.state.mkdir(mode=0o700, parents=True, exist_ok=True)

    session = boto3.Session(region_name=os.environ.get("LAB_REGION", "eu-west-3"))
    if session.client("sts").get_caller_identity()["Account"] != os.environ["LAB_ACCOUNT_ID"]:
        raise SystemExit("AWS account does not match LAB_ACCOUNT_ID.")
    ssm = session.client("ssm")
    parameter = ssm.get_parameter(Name=SECRET_NAME, WithDecryption=True)["Parameter"]
    if parameter["Type"] != "SecureString":
        raise SystemExit("Expected the IRIS API token in SecureString.")
    token = json.loads(parameter["Value"])["IRIS_ADM_API_KEY"]
    context = ssl.create_default_context(cafile=str(args.ca))

    def iris_request(path, payload=None):
        request = Request(
            "https://127.0.0.1:18445" + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        )
        try:
            with urlopen(request, context=context, timeout=20) as response:
                body = json.load(response)
        except HTTPError as error:
            raise SystemExit(f"IRIS {path} returned HTTP {error.code}. Reconcile in IRIS before retrying.") from None
        if body.get("status") != "success":
            raise SystemExit(f"IRIS {path} did not confirm success. Reconcile in IRIS before retrying.")
        return body["data"]

    state_path = args.state / f"{key}.json"
    with state_path.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        if state.get("status") == "awaiting_human_approval":
            alert = iris_request(f"/alerts/{state['alert_id']}")
            case = iris_request(f"/manage/cases/{state['case_id']}")
            if (alert.get("alert_source_ref") != source_ref
                    or state["case_id"] not in alert.get("cases", [])
                    or case.get("customer_id") != args.customer_id
                    or "awaiting-approval" not in case.get("case_tags", "").split(",")):
                raise SystemExit("The journal does not match a live pending case for this alert. Reconcile in IRIS.")
            print(f"IRIS case {state['case_id']} already awaits human approval.")
            return
        if args.recover_case_id:
            if state.get("status") != "escalating" or args.recover_case_id < 1:
                raise SystemExit("Recovery requires an unconfirmed escalation in the existing journal.")
            alert = iris_request(f"/alerts/{state['alert_id']}")
            case = iris_request(f"/manage/cases/{args.recover_case_id}")
            if (alert.get("alert_source_ref") != source_ref
                    or str(case.get("case_soc_id")) != str(state["alert_id"])
                    or case.get("customer_id") != args.customer_id
                    or "awaiting-approval" not in case.get("case_tags", "").split(",")):
                raise SystemExit("The selected case does not match the pending alert.")
            if args.recover_case_id not in alert.get("cases", []):
                iris_request(f"/alerts/merge/{state['alert_id']}", {
                    "target_case_id": args.recover_case_id,
                    "iocs_import_list": [],
                    "assets_import_list": [],
                    "import_as_event": True,
                })
            state.update(
                status="awaiting_human_approval",
                case_id=args.recover_case_id,
                case_created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )
            save_state(state_path, state)
            print(f"IRIS case {args.recover_case_id} recovered and awaiting human approval.")
            return
        if state.get("status") not in {None, "alert_created"}:
            raise SystemExit(f"Unconfirmed IRIS write. Reconcile source reference {source_ref} before retrying.")

        if not state:
            state = {"source_ref": source_ref, "status": "creating_alert"}
            save_state(state_path, state)
            severity = 5 if int(rule["level"]) >= 10 else 4 if int(rule["level"]) >= 6 else 3
            alert = iris_request("/alerts/add", {
                "alert_title": f"SecuCorp Wazuh {rule['id']}: {escape(str(rule['description'])[:160])}",
                "alert_description": "Review the original indexed Wazuh alert before selecting a response target.",
                "alert_source": "SecuCorp Wazuh",
                "alert_source_ref": source_ref,
                "alert_source_event_time": event_time,
                "alert_source_content": alert_context(source, event_time),
                "alert_severity_id": severity,
                "alert_status_id": 2,
                "alert_customer_id": args.customer_id,
                "alert_tags": "secucorp,wazuh",
            })
            state.update(status="alert_created", alert_id=int(alert["alert_id"]))
            save_state(state_path, state)

        state.update(status="escalating")
        save_state(state_path, state)
        case = iris_request(f"/alerts/escalate/{state['alert_id']}", {
            "case_title": f"SecuCorp detection {rule['id']} review",
            "case_tags": "secucorp,awaiting-approval",
            "iocs_import_list": [],
            "assets_import_list": [],
            "import_as_event": True,
            "note": "Awaiting human approval. Identify the target, then acquire memory and a completed EBS snapshot. Verify locked evidence before isolation.",
        })
        state.update(
            status="awaiting_human_approval",
            case_id=int(case["case_id"]),
            case_created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        save_state(state_path, state)
        print(f"IRIS case {state['case_id']} awaits human approval.")


if __name__ == "__main__":
    main()
