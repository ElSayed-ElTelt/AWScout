# AWS Scanner — Claude Code Project

## What this project is
An open-source AWS account scanner that collects raw data from AWS services via an MCP server.
Claude Code is the primary interface — use the MCP tools below to scan your AWS account, then use the agents to analyze the results.

---

## AWS Credentials
Before scanning, ensure credentials are configured via one of:
- Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`
- AWS CLI profile: `~/.aws/credentials`
- IAM role (if running on EC2/ECS/Lambda)

Verify with:
```bash
aws sts get-caller-identity
```

---

## MCP Tools (scan tools)
The MCP server exposes one tool per service. Call them directly or ask Claude to scan a specific service.

| Tool | What it scans |
|---|---|
| `scan_all` | Full account scan — all services and regions |
| `scan_ec2` | Instances, security groups, VPCs |
| `scan_s3` | Buckets + metadata (versioning, encryption, public access) |
| `scan_iam` | Users, roles, policies, access keys, password policy |
| `scan_lambda` | Functions per region |
| `scan_ecs` | Clusters and services per region |
| `scan_eks` | Clusters per region |
| `scan_rds` | DB instances and clusters per region |
| `scan_route53` | Hosted zones and record sets |
| `scan_cloudfront` | Distributions |
| `scan_sns` | Topics per region |
| `scan_sqs` | Queues per region |
| `scan_secrets_manager` | Secret metadata (no values) |
| `scan_ssm` | Parameter metadata (no values) |
| `scan_cloudwatch` | Alarms and log groups per region |
| `scan_cloudtrail` | Trails and their status per region |
| `scan_cost` | Cost by service (last 30 days) + budgets |

### Scan a specific region
Every tool accepts an optional `regions` parameter:
> "scan EC2 in us-east-1 only"
> "scan RDS in eu-west-1 and ap-southeast-1"

### Output files
Every scan writes a timestamped JSON file to `./output/`:
```
output/
└── 25_03_06_14_30_00_scan_ec2.json
└── 25_03_06_14_31_05_scan_all.json
```

Schema:
```json
{
  "scan_id": "uuid",
  "account_id": "123456789012",
  "timestamp": "2025-03-06T14:30:00Z",
  "regions_scanned": ["us-east-1", "eu-west-1"],
  "services": {
    "ec2": {
      "status": "success | error | skipped",
      "data": { "regions": { "us-east-1": { "instances": [], "security_groups": [], "vpcs": [] } } }
    }
  }
}
```

---

## Project Structure

```
aws-scanner/
├── CLAUDE.md                        # this file
├── core/
│   ├── config.py                    # regions, output dir, concurrency
│   ├── models.py                    # output schema dataclasses
│   ├── scanner.py                   # parallel orchestrator (ThreadPoolExecutor + tqdm)
│   └── services/                    # one scanner per AWS service
│       ├── ec2.py / s3.py / iam.py / lambda_.py / ecs.py / eks.py
│       ├── rds.py / route53.py / cloudfront.py / sns.py / sqs.py
│       └── secrets_manager.py / ssm.py / cloudwatch.py / cloudtrail.py / cost.py
├── aws_mcp/
│   └── server.py                    # MCP server — registers all tools
├── output/                          # gitignored — scan JSON files written here
└── .claude/
    ├── agents/                      # specialized AI subagents
    ├── skills/                      # reusable prompt workflows
    ├── commands/                    # slash commands
    └── hooks/                       # lifecycle automation
```

---

## Available Agents
Agents are specialized assistants. Claude delegates to them automatically or you can invoke them explicitly.

| Agent | When to use |
|---|---|
| `aws-explainer` | "explain my scan results" — translates raw data into plain English |
| `cost-optimizer` | "find ways to reduce my AWS bill" — analyzes spend and suggests savings |
| `security-auditor` | "check my account for security issues" — flags risks and misconfigurations |
| `resource-manager` | "review my tagging strategy" — naming conventions, orphaned resources, cleanup |
| `infra-overview` | "give me a summary of my infrastructure" — high-level account picture |

---

## Available Skills (Slash Commands)
| Command | What it does |
|---|---|
| `/explain-scan` | Explain the latest scan output in plain English |
| `/cost-report` | Generate a cost breakdown and savings recommendations |
| `/security-report` | Run a security audit across scan results |
| `/full-scan` | Trigger a full account scan and summarize results |
| `/quick-summary` | One-paragraph summary of the current AWS account state |

---

## Adding a new service scanner
1. Create `core/services/<service_name>.py` with a `scan(regions)` function returning `ServiceResult(...).to_dict()`
2. Import and register it in `core/scanner.py`'s `SERVICE_REGISTRY` with `(module, is_global)` — set `is_global=True` for services like IAM, S3, Route53
3. The MCP server auto-picks it up — no changes needed in `aws_mcp/server.py`

---

## Rules for Claude
- **Always scan before analyzing** — never assume or make up resource data. If unsure whether data is fresh, ask the user to re-scan.
- **Never expose secret values** — SSM and Secrets Manager scans return metadata only. Never attempt to fetch actual secret values.
- **Handle errors gracefully** — a service with `status: error` means missing permissions. Inform the user and continue analyzing other services.
- **Reference output files** — always tell the user which output file was written after a scan.
- **Respect region scope** — if the user specifies regions, only analyze those regions in the response.
