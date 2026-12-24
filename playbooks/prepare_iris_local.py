"""Prepare private IRIS environment variables from AWS SecureString."""

import json
import os
from pathlib import Path
import re
import secrets
import sys

import boto3

SECRET_NAME = "/secucorp/phase5/iris-local/bootstrap"
SECRET_KEYS = [
    "POSTGRES_PASSWORD",
    "POSTGRES_ADMIN_PASSWORD",
    "IRIS_SECRET_KEY",
    "IRIS_SECURITY_PASSWORD_SALT",
    "IRIS_ADM_PASSWORD",
    "IRIS_ADM_API_KEY",
    "SECUCORP_IRIS_BROKER_PASSWORD",
]


def main():
    os.umask(0o077)
    upstream = Path(sys.argv[1])
    lock = Path(__file__).with_name("iris-local.images.json")
    images = json.loads(lock.read_text())
    if len(images) != 4 or any(not re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", value) for value in images.values()):
        raise SystemExit("Four pinned image digests are required.")
    session = boto3.Session(region_name=os.environ.get("LAB_REGION", "eu-west-3"))
    if session.client("sts").get_caller_identity()["Account"] != os.environ["LAB_ACCOUNT_ID"]:
        raise SystemExit("AWS account does not match LAB_ACCOUNT_ID.")
    ssm = session.client("ssm")
    try:
        parameter = ssm.get_parameter(Name=SECRET_NAME, WithDecryption=True)["Parameter"]
    except ssm.exceptions.ParameterNotFound:
        try:
            ssm.put_parameter(
                Name=SECRET_NAME,
                Type="SecureString",
                Value=json.dumps({key: secrets.token_hex(32) for key in SECRET_KEYS}),
                Overwrite=False,
            )
        except ssm.exceptions.ParameterAlreadyExists:
            pass
        parameter = ssm.get_parameter(Name=SECRET_NAME, WithDecryption=True)["Parameter"]
    secure = json.loads(parameter["Value"])
    if parameter["Type"] != "SecureString" or set(secure) != set(SECRET_KEYS):
        raise SystemExit("IRIS bootstrap parameter has an unexpected format.")
    values = {
        "SERVER_NAME": "localhost",
        "KEY_FILENAME": "secucorp-local-key.pem",
        "CERT_FILENAME": "secucorp-local.pem",
        "POSTGRES_USER": "postgres",
        "POSTGRES_ADMIN_USER": "raptor",
        "POSTGRES_DB": "iris_db",
        "POSTGRES_SERVER": "db",
        "POSTGRES_PORT": "5432",
        "DOCKERIZED": "1",
        "IRIS_UPSTREAM_SERVER": "app",
        "IRIS_UPSTREAM_PORT": "8000",
        "IRIS_AUTHENTICATION_TYPE": "local",
        "INTERFACE_HTTPS_PORT": "443",
        "CELERY_BROKER": f"amqp://secucorp_iris:{secure['SECUCORP_IRIS_BROKER_PASSWORD']}@rabbitmq:5672/%2F",
    }
    temporary = upstream / f".env.{secrets.token_hex(8)}"
    try:
        with temporary.open("x") as stream:
            stream.writelines(f"{key}={value}\n" for key, value in (values | secure | images).items())
        temporary.replace(upstream / ".env")
    finally:
        temporary.unlink(missing_ok=True)
    print("Prepared protected IRIS configuration from SecureString.")


if __name__ == "__main__":
    main()
