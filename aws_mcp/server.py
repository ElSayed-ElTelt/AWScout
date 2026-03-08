"""MCP server — one tool per AWS service + scan_all orchestration."""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import mcp.server.stdio
import mcp.types as types
from mcp.server import Server

# Ensure project root is on sys.path when run directly
sys.path.insert(0, str(Path(__file__).parent.parent))

from core import config
from core.scanner import SERVICE_REGISTRY, _get_account_id, _run_service, run_scan

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

app = Server("aws-scanner")

# ── helpers ──────────────────────────────────────────────────────────────────

def _json(obj: dict) -> str:
    def _default(o):
        if hasattr(o, "isoformat"):
            return o.isoformat()
        return str(o)
    return json.dumps(obj, indent=2, default=_default)


def _write_partial(service_name: str, result: dict) -> Path:
    """Write a single-service result to output/."""
    ts = datetime.now(timezone.utc).strftime("%y_%m_%d_%H_%M_%S")
    path = config.OUTPUT_DIR / f"{ts}_scan_{service_name}.json"
    account_id = _get_account_id()
    wrapper = {
        "account_id": account_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": service_name,
        "result": result,
    }
    path.write_text(_json(wrapper))
    return path


def _single_service_tool(service_name: str, regions: list[str] | None = None) -> list[types.TextContent]:
    regions = regions or config.REGIONS
    module, is_global = SERVICE_REGISTRY[service_name]
    scan_regions = ["global"] if is_global else regions
    _, result = _run_service(service_name, module, scan_regions)
    path = _write_partial(service_name, result)
    return [types.TextContent(type="text", text=_json({"output_file": str(path), "result": result}))]


# ── tool listing ──────────────────────────────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    per_service = [
        types.Tool(
            name=f"scan_{svc}",
            description=f"Scan AWS {svc.replace('_', ' ').upper()} and return raw data.",
            inputSchema={
                "type": "object",
                "properties": {
                    "regions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "AWS regions to scan. Defaults to all configured regions.",
                    }
                },
            },
        )
        for svc in SERVICE_REGISTRY
    ]

    scan_all_tool = types.Tool(
        name="scan_all",
        description="Run a full AWS account scan across all services and regions.",
        inputSchema={
            "type": "object",
            "properties": {
                "regions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AWS regions to scan. Defaults to all configured regions.",
                },
                "services": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Subset of services to scan. Defaults to all services.",
                },
            },
        },
    )

    return [scan_all_tool] + per_service


# ── tool dispatch ─────────────────────────────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    regions: list[str] | None = arguments.get("regions") or None

    if name == "scan_all":
        services: list[str] | None = arguments.get("services") or None
        result = run_scan(services=services, regions=regions)
        # find the most recent output file written by run_scan
        output_files = sorted(config.OUTPUT_DIR.glob("scan_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        output_file = str(output_files[0]) if output_files else "unknown"
        return [types.TextContent(type="text", text=_json({"output_file": output_file, "result": result}))]

    # Per-service tools: name is "scan_<service>"
    if name.startswith("scan_"):
        service_name = name[len("scan_"):]
        if service_name in SERVICE_REGISTRY:
            return _single_service_tool(service_name, regions)

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


# ── entry point ───────────────────────────────────────────────────────────────

def main():
    import anyio
    from mcp.server.stdio import stdio_server

    async def run():
        async with stdio_server() as (read_stream, write_stream):
            await app.run(read_stream, write_stream, app.create_initialization_options())

    anyio.run(run)


if __name__ == "__main__":
    main()
