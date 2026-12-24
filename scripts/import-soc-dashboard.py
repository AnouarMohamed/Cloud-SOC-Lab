"""Import the SecuCorp dashboard suite over an existing Session Manager tunnel."""

import argparse
import base64
import json
from pathlib import Path
import ssl
from urllib.request import Request, urlopen
from uuid import uuid4

import boto3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ca", required=True, type=Path, help="Dashboard CA fetched over SSM")
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--region", default="eu-west-3")
    parser.add_argument("--tenant", default="", help="Override the lab's default Global tenant")
    args = parser.parse_args()

    session = boto3.Session(region_name=args.region)
    inputs = Path(__file__).resolve().parents[1] / ".local/phase-6/lab.tfvars.json"
    account = str(json.loads(inputs.read_text())["account_id"])
    if session.client("sts").get_caller_identity()["Account"] != account:
        raise SystemExit("AWS account does not match the private lab inputs.")
    context = ssl.create_default_context(cafile=str(args.ca))
    # The Wazuh lab CA lacks a KeyUsage extension. Keep chain and hostname checks.
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    ssm = session.client("ssm")
    password = ssm.get_parameter(
        Name="/secucorp/pilot/wazuh/dashboard-admin", WithDecryption=True
    )["Parameter"]["Value"]
    authorization = "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()
    headers = {
        "Authorization": authorization,
        "osd-xsrf": "secucorp-dashboard",
    }
    if args.tenant:
        headers["securitytenant"] = args.tenant
    boundary = uuid4().hex
    asset = Path(__file__).resolve().parents[1] / "detections/dashboard/secucorp-soc.ndjson"
    objects = [json.loads(line) for line in asset.read_text().splitlines() if line.strip()]
    dashboards = [obj for obj in objects if obj["type"] == "dashboard"]
    for dashboard in dashboards:
        panels = json.loads(dashboard["attributes"]["panelsJSON"])
        if any(not panel.get("version") for panel in panels):
            raise SystemExit(f"Missing panel version in {dashboard['id']}.")
    prefix = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{asset.name}"\r\n'
        "Content-Type: application/ndjson\r\n\r\n"
    ).encode()
    body = prefix + asset.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    endpoint = f"https://127.0.0.1:{args.port}/api/saved_objects"
    request = Request(
        endpoint + "/_import?overwrite=true",
        data=body,
        headers=headers | {"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urlopen(request, context=context, timeout=60) as response:
        result = json.load(response)
    if not result.get("success") or result.get("successCount") != len(objects):
        errors = [
            (entry.get("type"), entry.get("id"), entry.get("error", {}).get("type"),
             str(entry.get("error", {}).get("message", ""))[:200])
            for entry in result.get("errors", [])
        ]
        raise SystemExit(
            f"Dashboard import reported {result.get('successCount')} successful objects. "
            f"Object errors: {errors}"
        )

    for expected in dashboards:
        request = Request(endpoint + "/dashboard/" + expected["id"], headers=headers)
        with urlopen(request, context=context, timeout=30) as response:
            dashboard = json.load(response)
        if dashboard["references"] != expected["references"]:
            raise SystemExit(f"Dashboard read-back references differ for {expected['id']}.")
        title = dashboard["attributes"]["title"]
        tenant = args.tenant or "default Global"
        print(f"Verified {title} with {len(dashboard['references'])} panels (tenant: {tenant}).")



if __name__ == "__main__":
    main()
