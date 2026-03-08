"""Secrets Manager scanner: secret metadata per region (no secret values)."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("secretsmanager", region_name=region)
            paginator = client.get_paginator("list_secrets")
            secrets = []
            for page in paginator.paginate():
                secrets.extend(page["SecretList"])
            result[region] = {"secrets": secrets}
        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
