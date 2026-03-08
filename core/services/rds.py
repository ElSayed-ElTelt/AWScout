"""RDS scanner: DB instances and clusters per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("rds", region_name=region)

            paginator = client.get_paginator("describe_db_instances")
            instances = []
            for page in paginator.paginate():
                instances.extend(page["DBInstances"])

            paginator = client.get_paginator("describe_db_clusters")
            clusters = []
            for page in paginator.paginate():
                clusters.extend(page["DBClusters"])

            result[region] = {"instances": instances, "clusters": clusters}

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
