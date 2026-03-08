"""Route53 scanner: hosted zones and record sets (global service)."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:  # noqa: ARG001
    try:
        client = boto3.client("route53")

        paginator = client.get_paginator("list_hosted_zones")
        zones = []
        for page in paginator.paginate():
            zones.extend(page["HostedZones"])

        # Attach record sets to each zone
        for zone in zones:
            zone_id = zone["Id"]
            try:
                paginator2 = client.get_paginator("list_resource_record_sets")
                records = []
                for page in paginator2.paginate(HostedZoneId=zone_id):
                    records.extend(page["ResourceRecordSets"])
                zone["ResourceRecordSets"] = records
            except ClientError as e:
                zone["ResourceRecordSets"] = [{"error": str(e)}]

        return ServiceResult(status="success", data={"hosted_zones": zones}).to_dict()

    except ClientError as e:
        return ServiceResult(status="error", error_message=str(e)).to_dict()
