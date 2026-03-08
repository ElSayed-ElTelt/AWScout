"""S3 scanner: buckets with metadata (location, versioning, encryption, tags)."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def _safe(fn, default=None):
    try:
        return fn()
    except ClientError:
        return default


def scan(regions: list[str]) -> dict:  # noqa: ARG001 — S3 is global
    try:
        client = boto3.client("s3")
        buckets_raw = client.list_buckets().get("Buckets", [])
        buckets = []

        for b in buckets_raw:
            name = b["Name"]
            meta = {"name": name, "creation_date": b.get("CreationDate", "").isoformat() if b.get("CreationDate") else None}

            meta["location"] = _safe(
                lambda: client.get_bucket_location(Bucket=name).get("LocationConstraint") or "us-east-1"
            )
            meta["versioning"] = _safe(
                lambda: client.get_bucket_versioning(Bucket=name).get("Status", "Disabled")
            )
            meta["encryption"] = _safe(
                lambda: client.get_bucket_encryption(Bucket=name)
                .get("ServerSideEncryptionConfiguration", {})
                .get("Rules", [])
            )
            meta["tags"] = _safe(
                lambda: client.get_bucket_tagging(Bucket=name).get("TagSet", []),
                default=[],
            )
            meta["public_access_block"] = _safe(
                lambda: client.get_public_access_block(Bucket=name).get("PublicAccessBlockConfiguration", {})
            )
            buckets.append(meta)

        return ServiceResult(status="success", data={"buckets": buckets}).to_dict()

    except ClientError as e:
        return ServiceResult(status="error", error_message=str(e)).to_dict()
