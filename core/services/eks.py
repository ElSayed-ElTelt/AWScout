"""EKS scanner: clusters per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("eks", region_name=region)
            paginator = client.get_paginator("list_clusters")
            cluster_names = []
            for page in paginator.paginate():
                cluster_names.extend(page["clusters"])

            clusters = []
            for name in cluster_names:
                try:
                    resp = client.describe_cluster(name=name)
                    clusters.append(resp["cluster"])
                except ClientError as e:
                    clusters.append({"name": name, "error": str(e)})

            result[region] = {"clusters": clusters}

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
