# AWS Scanner

Open-source AWS account scanner. Collects raw data from AWS services via an MCP server that integrates with Claude Code.

## Architecture

```
aws-scanner/
├── core/               # Shared scanner engine (boto3)
│   ├── config.py       # Regions, output dir, concurrency
│   ├── models.py       # Output schema dataclasses
│   ├── scanner.py      # Parallel orchestrator (ThreadPoolExecutor + tqdm)
│   └── services/       # One file per AWS service
├── mcp/
│   └── server.py       # MCP server — one tool per service + scan_all
└── output/             # Gitignored — scan JSON files written here
```

## Services scanned (v1)

| Category | Services |
|---|---|
| Compute | EC2, Lambda, ECS, EKS |
| Storage | S3 |
| Identity | IAM |
| Database | RDS |
| Networking | Route53, CloudFront |
| Messaging | SNS, SQS |
| Secrets | Secrets Manager, SSM Parameter Store |
| Monitoring | CloudWatch, CloudTrail |
| Cost | Cost Explorer, Budgets |

## Setup

```bash
pip install -e .
```

## Auth

Uses boto3's default credential chain — no configuration needed if you have:
- `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` env vars, or
- `~/.aws/credentials` configured, or
- An IAM role attached (EC2/Lambda/ECS)

## Configuration

| Env var | Default | Description |
|---|---|---|
| `AWS_SCANNER_REGIONS` | 10 common regions | Comma-separated list of regions |
| `AWS_SCANNER_MAX_WORKERS` | `20` | ThreadPoolExecutor max workers |
| `AWS_SCANNER_OUTPUT_DIR` | `./output` | Where JSON files are written |

## MCP Integration (Claude Code)

Add to `~/.claude/claude_desktop_config.json` (or equivalent):

```json
{
  "mcpServers": {
    "aws-scanner": {
      "command": "python",
      "args": ["-m", "mcp.server"],
      "cwd": "/path/to/aws-scanner"
    }
  }
}
```

Then in Claude Code:
- "scan my EC2 instances" → calls `scan_ec2()`
- "run a full account scan" → calls `scan_all()`

Each tool writes a timestamped JSON file to `./output/` and returns the data to Claude.

## Output schema

```json
{
  "scan_id": "uuid",
  "account_id": "123456789012",
  "timestamp": "2024-01-01T00:00:00Z",
  "regions_scanned": ["us-east-1", "eu-west-1"],
  "services": {
    "ec2": {
      "status": "success",
      "data": { "regions": { "us-east-1": { "instances": [], "security_groups": [], "vpcs": [] } } }
    },
    "iam": {
      "status": "error",
      "data": null,
      "error_message": "AccessDenied: ..."
    }
  }
}
```

## Error handling

Every service result carries `status: success | error | skipped`. A permission error on one service never crashes the full scan.
