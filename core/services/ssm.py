"""SSM Parameter Store scanner: parameter metadata per region (no values)."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("ssm", region_name=region)
            paginator = client.get_paginator("describe_parameters")
            parameters = []
            for page in paginator.paginate():
                parameters.extend(page["Parameters"])
            result[region] = {"parameters": parameters}
        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
