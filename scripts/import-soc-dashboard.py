"""Import the SecuCorp dashboard over an existing Session Manager tunnel."""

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
    args = parser.parse_args()

    context = ssl.create_default_context(cafile=str(args.ca))
    # The Wazuh lab CA lacks a KeyUsage extension. Keep chain and hostname checks.
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    ssm = boto3.client("ssm", region_name=args.region)
    password = ssm.get_parameter(
        Name="/secucorp/pilot/wazuh/dashboard-admin", WithDecryption=True
    )["Parameter"]["Value"]
    authorization = "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()
    headers = {
        "Authorization": authorization,
        "osd-xsrf": "secucorp-dashboard",
    }
    boundary = uuid4().hex
    asset = Path(__file__).resolve().parents[1] / "detections/dashboard/secucorp-soc.ndjson"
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
    with urlopen(request, context=context, timeout=15) as response:
        result = json.load(response)
    if not result.get("success") or result.get("successCount") != 5:
        errors = [
            (entry.get("type"), entry.get("id"), entry.get("error", {}).get("type"),
             str(entry.get("error", {}).get("message", ""))[:200])
            for entry in result.get("errors", [])
        ]
        raise SystemExit(
            f"Dashboard import reported {result.get('successCount')} successful objects. "
            f"Object errors: {errors}"
        )

    request = Request(endpoint + "/dashboard/secucorp-soc-overview", headers=headers)
    with urlopen(request, context=context, timeout=15) as response:
        dashboard = json.load(response)
    if len(dashboard["references"]) != 4:
        raise SystemExit("Dashboard read-back did not report four panel references.")
    print("Imported and read back SecuCorp SOC overview with four panels.")


if __name__ == "__main__":
    main()
