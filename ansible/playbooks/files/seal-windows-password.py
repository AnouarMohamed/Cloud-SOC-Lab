"""Store a generated lab password and seal it to the receiving host."""

import base64
import secrets
import string
import subprocess
import sys
import tempfile
from pathlib import Path

import boto3


def main():
    region, name = sys.argv[1:]
    certificate = base64.b64decode(sys.stdin.read().strip(), validate=True)
    store = boto3.client("ssm", region_name=region)
    try:
        parameter = store.get_parameter(Name=name, WithDecryption=True)["Parameter"]
    except store.exceptions.ParameterNotFound:
        alphabet = string.ascii_letters + string.digits
        password = "Aa9!" + "".join(secrets.choice(alphabet) for _ in range(36))
        try:
            store.put_parameter(Name=name, Value=password, Type="SecureString")
        except store.exceptions.ParameterAlreadyExists:
            pass
        parameter = store.get_parameter(Name=name, WithDecryption=True)["Parameter"]
    if parameter["Type"] != "SecureString":
        raise ValueError("Expected a SecureString provisioning password")

    with tempfile.TemporaryDirectory() as directory:
        public_certificate = Path(directory) / "recipient.der"
        public_certificate.write_bytes(certificate)
        envelope = subprocess.run(
            [
                "openssl", "cms", "-encrypt", "-binary", "-aes256",
                "-inform", "DER", "-outform", "PEM",
                "-recip", str(public_certificate),
            ],
            input=parameter["Value"].encode("utf-8"),
            check=True,
            capture_output=True,
        )
    sys.stdout.write(envelope.stdout.decode("ascii"))


if __name__ == "__main__":
    main()
