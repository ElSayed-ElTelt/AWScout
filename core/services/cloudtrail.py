"""CloudTrail scanner: trails per region."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:
    result: dict[str, dict] = {}

    for region in regions:
        try:
            client = boto3.client("cloudtrail", region_name=region)
            trails_resp = client.describe_trails(includeShadowTrails=False)
            trails = trails_resp.get("trailList", [])

            # Enrich with status
            for trail in trails:
                try:
                    status = client.get_trail_status(Name=trail["TrailARN"])
                    trail["Status"] = {k: v for k, v in status.items() if k != "ResponseMetadata"}
                except ClientError:
                    pass

            result[region] = {"trails": trails}

        except ClientError as e:
            result[region] = {"error": str(e)}

    return ServiceResult(status="success", data={"regions": result}).to_dict()
