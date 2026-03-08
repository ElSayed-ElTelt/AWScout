"""Main scanner orchestrator: runs all service scanners in parallel."""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from tqdm import tqdm

from core import config
from core.models import ScanReport
from core.services import (
    cloudfront,
    cloudtrail,
    cloudwatch,
    cost,
    ec2,
    ecs,
    eks,
    iam,
    lambda_,
    rds,
    route53,
    s3,
    secrets_manager,
    sns,
    sqs,
    ssm,
)

logger = logging.getLogger(__name__)

# Registry: service_name -> (scanner_module, is_global)
# Global services receive ["global"] as the regions list instead of the full region list.
SERVICE_REGISTRY: dict[str, tuple[object, bool]] = {
    "ec2": (ec2, False),
    "s3": (s3, True),
    "iam": (iam, True),
    "lambda": (lambda_, False),
    "ecs": (ecs, False),
    "eks": (eks, False),
    "rds": (rds, False),
    "route53": (route53, True),
    "cloudfront": (cloudfront, True),
    "sns": (sns, False),
    "sqs": (sqs, False),
    "secrets_manager": (secrets_manager, False),
    "ssm": (ssm, False),
    "cloudwatch": (cloudwatch, False),
    "cloudtrail": (cloudtrail, False),
    "cost": (cost, True),
}


def _get_account_id() -> str:
    try:
        sts = boto3.client("sts")
        return sts.get_caller_identity()["Account"]
    except (ClientError, NoCredentialsError):
        return "unknown"


def _run_service(name: str, module, regions: list[str]) -> tuple[str, dict]:
    try:
        return name, module.scan(regions)
    except Exception as e:
        return name, {"status": "error", "data": None, "error_message": str(e)}


def run_scan(services: list[str] | None = None, regions: list[str] | None = None) -> dict:
    """
    Run scanners for the given services across the given regions.

    Args:
        services: list of service names to scan, or None for all.
        regions: list of AWS regions, or None for config default.

    Returns:
        The full scan report as a dict (also written to OUTPUT_DIR).
    """
    regions = regions or config.REGIONS
    account_id = _get_account_id()

    selected = {
        k: v for k, v in SERVICE_REGISTRY.items() if services is None or k in services
    }

    report = ScanReport(account_id=account_id, regions_scanned=regions)

    futures = {}
    with ThreadPoolExecutor(max_workers=config.MAX_WORKERS) as pool:
        for svc_name, (module, is_global) in selected.items():
            scan_regions = ["global"] if is_global else regions
            future = pool.submit(_run_service, svc_name, module, scan_regions)
            futures[future] = svc_name

        with tqdm(total=len(futures), desc="Scanning AWS", unit="service") as pbar:
            for future in as_completed(futures):
                svc_name, result = future.result()
                report.services[svc_name] = result
                pbar.set_postfix(last=svc_name)
                pbar.update(1)

    report_dict = report.to_dict()
    _write_output(report_dict)
    return report_dict


def _write_output(report: dict) -> None:
    ts = datetime.now(timezone.utc).strftime("%y_%m_%d_%H_%M_%S")
    path = config.OUTPUT_DIR / f"{ts}_scan_all.json"

    def _default(obj):
        if hasattr(obj, "isoformat"):
            return obj.isoformat()
        return str(obj)

    path.write_text(json.dumps(report, indent=2, default=_default))
    logger.info("Scan written to %s", path)
