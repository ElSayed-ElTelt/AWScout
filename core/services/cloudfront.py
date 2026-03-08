"""CloudFront scanner: distributions (global service)."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:  # noqa: ARG001
    try:
        client = boto3.client("cloudfront")
        paginator = client.get_paginator("list_distributions")
        distributions = []
        for page in paginator.paginate():
            dist_list = page.get("DistributionList", {})
            distributions.extend(dist_list.get("Items", []))

        return ServiceResult(status="success", data={"distributions": distributions}).to_dict()

    except ClientError as e:
        return ServiceResult(status="error", error_message=str(e)).to_dict()
