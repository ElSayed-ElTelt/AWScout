"""ECS scanner: clusters and services per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("ecs", region_name=region)

            # Clusters
            cluster_arns = []
            paginator = client.get_paginator("list_clusters")
            for page in paginator.paginate():
                cluster_arns.extend(page["clusterArns"])

            clusters = []
            for i in range(0, len(cluster_arns), 100):
                batch = cluster_arns[i : i + 100]
                resp = client.describe_clusters(clusters=batch, include=["STATISTICS", "TAGS"])
                clusters.extend(resp.get("clusters", []))

            # Services per cluster
            services = []
            for arn in cluster_arns:
                svc_arns = []
                paginator = client.get_paginator("list_services")
                for page in paginator.paginate(cluster=arn):
                    svc_arns.extend(page["serviceArns"])
                for i in range(0, len(svc_arns), 10):
                    batch = svc_arns[i : i + 10]
                    resp = client.describe_services(cluster=arn, services=batch)
                    services.extend(resp.get("services", []))

            result[region] = {"clusters": clusters, "services": services}

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
