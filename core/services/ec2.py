"""EC2 scanner: instances, security groups, VPCs per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    """Return EC2 data keyed by region."""
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("ec2", region_name=region)
            region_data: dict = {}

            # Instances
            paginator = client.get_paginator("describe_instances")
            instances = []
            for page in paginator.paginate():
                for reservation in page["Reservations"]:
                    instances.extend(reservation["Instances"])
            region_data["instances"] = instances

            # Security groups
            paginator = client.get_paginator("describe_security_groups")
            sgs = []
            for page in paginator.paginate():
                sgs.extend(page["SecurityGroups"])
            region_data["security_groups"] = sgs

            # VPCs
            paginator = client.get_paginator("describe_vpcs")
            vpcs = []
            for page in paginator.paginate():
                vpcs.extend(page["Vpcs"])
            region_data["vpcs"] = vpcs

            result[region] = region_data

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
