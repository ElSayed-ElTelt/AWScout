"""Cost scanner: Cost Explorer (last 30 days) + AWS Budgets."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:  # noqa: ARG001 — global service
    data: dict = {}

    # Cost Explorer — last 30 days grouped by service
    try:
        ce = boto3.client("ce", region_name="us-east-1")
        end = datetime.now(timezone.utc).date()
        start = end - timedelta(days=30)

        resp = ce.get_cost_and_usage(
            TimePeriod={"Start": str(start), "End": str(end)},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )
        data["cost_by_service"] = resp.get("ResultsByTime", [])
    except ClientError as e:
        data["cost_by_service"] = {"error": str(e)}

    # Budgets
    try:
        budgets_client = boto3.client("budgets", region_name="us-east-1")
        sts = boto3.client("sts")
        account_id = sts.get_caller_identity()["Account"]

        paginator = budgets_client.get_paginator("describe_budgets")
        budgets = []
        for page in paginator.paginate(AccountId=account_id):
            budgets.extend(page.get("Budgets", []))
        data["budgets"] = budgets
    except ClientError as e:
        data["budgets"] = {"error": str(e)}

    return ServiceResult(status="success", data=data).to_dict()
