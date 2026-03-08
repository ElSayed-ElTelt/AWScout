"""Scanner configuration: regions, output directory, concurrency."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Output directory for scan JSON files
OUTPUT_DIR = Path(os.getenv("AWS_SCANNER_OUTPUT_DIR", Path(__file__).parent.parent / "output"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Max worker threads for parallel scanning
MAX_WORKERS = int(os.getenv("AWS_SCANNER_MAX_WORKERS", "20"))

# AWS regions to scan. Override via comma-separated env var.
_DEFAULT_REGIONS = [
    "us-east-1",
    "us-east-2",
    "us-west-1",
    "us-west-2",
    "eu-west-1",
    "eu-west-2",
    "eu-central-1",
    "ap-southeast-1",
    "ap-southeast-2",
    "ap-northeast-1",
]

_regions_env = os.getenv("AWS_SCANNER_REGIONS", "")
REGIONS: list[str] = [r.strip() for r in _regions_env.split(",") if r.strip()] or _DEFAULT_REGIONS

# Global services (no region loop needed)
GLOBAL_SERVICES = {"iam", "s3", "route53", "cloudfront", "cost"}
