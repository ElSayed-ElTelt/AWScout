"""CloudWatch scanner: alarms and log groups per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("cloudwatch", region_name=region)
            logs_client = boto3.client("logs", region_name=region)

            # Alarms
            paginator = client.get_paginator("describe_alarms")
            alarms = []
            for page in paginator.paginate():
                alarms.extend(page["MetricAlarms"])

            # Log groups
            paginator = logs_client.get_paginator("describe_log_groups")
            log_groups = []
            for page in paginator.paginate():
                log_groups.extend(page["logGroups"])

            result[region] = {"alarms": alarms, "log_groups": log_groups}

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
