"""SNS scanner: topics per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("sns", region_name=region)
            paginator = client.get_paginator("list_topics")
            topics = []
            for page in paginator.paginate():
                topics.extend(page["Topics"])
            result[region] = {"topics": topics}
        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
