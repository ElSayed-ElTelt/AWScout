"""Export an AWS Scanner JSON file to a formatted Excel workbook."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# ── styling constants ──────────────────────────────────────────────────────────

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)
ALT_FILL    = PatternFill("solid", fgColor="D6E4F0")
WARN_FILL   = PatternFill("solid", fgColor="FFE699")
DANGER_FILL = PatternFill("solid", fgColor="FF8080")


def _header(ws, columns: list[str]):
    ws.append(columns)
    for cell in ws[1]:
        cell.fill   = HEADER_FILL
        cell.font   = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30


def _autofit(ws):
    for col_idx, col_cells in enumerate(ws.columns, 1):
        max_len = max((len(str(c.value or "")) for c in col_cells), default=10)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 60)


def _tag(tags: list[dict], key: str) -> str:
    for t in tags or []:
        if t.get("Key") == key:
            return t.get("Value", "")
    return ""


# ── sheet builders ─────────────────────────────────────────────────────────────

def sheet_summary(wb: Workbook, data: dict):
    ws = wb.active
    ws.title = "Summary"
    _header(ws, ["Service", "Status", "Error"])

    for svc, result in data.get("services", {}).items():
        status = result.get("status", "unknown")
        error  = result.get("error_message", "") or ""
        row = ws.append([svc, status, error]) or ws[ws.max_row]
        cell_status = ws.cell(ws.max_row, 2)
        if status == "error":
            cell_status.fill = DANGER_FILL
        elif status == "success":
            cell_status.fill = PatternFill("solid", fgColor="C6EFCE")

    _autofit(ws)


def sheet_ec2_instances(wb: Workbook, svc: dict):
    ws = wb.create_sheet("EC2 Instances")
    _header(ws, ["Region", "Instance ID", "Name", "Type", "State", "VPC ID", "Private IP", "Public IP", "Launch Time"])

    regions = svc.get("data", {}).get("regions", {})
    for region, rdata in regions.items():
        if "error" in rdata:
            continue
        for inst in rdata.get("instances", []):
            ws.append([
                region,
                inst.get("InstanceId", ""),
                _tag(inst.get("Tags", []), "Name"),
                inst.get("InstanceType", ""),
                inst.get("State", {}).get("Name", ""),
                inst.get("VpcId", ""),
                inst.get("PrivateIpAddress", ""),
                inst.get("PublicIpAddress", ""),
                str(inst.get("LaunchTime", "")),
            ])
    _autofit(ws)


def sheet_security_groups(wb: Workbook, svc: dict):
    ws = wb.create_sheet("Security Groups")
    _header(ws, ["Region", "Group ID", "Name", "VPC ID", "Protocol", "Port Range", "Source", "Direction"])

    regions = svc.get("data", {}).get("regions", {})
    for region, rdata in regions.items():
        if "error" in rdata:
            continue
        for sg in rdata.get("security_groups", []):
            def add_rules(rules, direction):
                for rule in rules:
                    proto    = rule.get("IpProtocol", "")
                    from_p   = rule.get("FromPort", "")
                    to_p     = rule.get("ToPort", "")
                    port_str = f"{from_p}-{to_p}" if from_p != to_p else str(from_p)
                    sources  = [r.get("CidrIp", "") for r in rule.get("IpRanges", [])]
                    sources += [r.get("CidrIpv6", "") for r in rule.get("Ipv6Ranges", [])]
                    for src in sources or [""]:
                        row_idx = ws.max_row + 1
                        ws.append([region, sg.get("GroupId",""), sg.get("GroupName",""),
                                   sg.get("VpcId",""), proto, port_str, src, direction])
                        if src in ("0.0.0.0/0", "::/0"):
                            for c in ws[row_idx]:
                                c.fill = WARN_FILL

            add_rules(sg.get("IpPermissions", []), "Inbound")
            add_rules(sg.get("IpPermissionsEgress", []), "Outbound")
    _autofit(ws)


def sheet_s3(wb: Workbook, svc: dict):
    ws = wb.create_sheet("S3 Buckets")
    _header(ws, ["Bucket", "Region", "Versioning", "Encryption", "Public Access Blocked", "Created"])

    for bucket in svc.get("data", {}).get("buckets", []):
        pub_block = bucket.get("public_access_block") or {}
        all_blocked = all([
            pub_block.get("BlockPublicAcls"),
            pub_block.get("BlockPublicPolicy"),
            pub_block.get("IgnorePublicAcls"),
            pub_block.get("RestrictPublicBuckets"),
        ])
        enc = bucket.get("encryption")
        enc_str = "Yes" if enc else "No"

        row_idx = ws.max_row + 1
        ws.append([
            bucket.get("name", ""),
            bucket.get("location", ""),
            bucket.get("versioning", "Disabled"),
            enc_str,
            "Yes" if all_blocked else "No",
            bucket.get("creation_date", ""),
        ])
        if not all_blocked:
            ws.cell(row_idx, 5).fill = WARN_FILL
        if enc_str == "No":
            ws.cell(row_idx, 4).fill = WARN_FILL
    _autofit(ws)


def sheet_iam_users(wb: Workbook, svc: dict):
    ws = wb.create_sheet("IAM Users")
    _header(ws, ["Username", "Created", "Password Last Used", "Access Keys", "Key IDs"])

    for user in svc.get("data", {}).get("users", []):
        keys = user.get("AccessKeys", [])
        key_ids = ", ".join(k.get("AccessKeyId", "") for k in keys)
        ws.append([
            user.get("UserName", ""),
            str(user.get("CreateDate", "")),
            str(user.get("PasswordLastUsed", "Never")),
            len(keys),
            key_ids,
        ])
    _autofit(ws)


def sheet_iam_roles(wb: Workbook, svc: dict):
    ws = wb.create_sheet("IAM Roles")
    _header(ws, ["Role Name", "Created", "Description", "Path"])

    for role in svc.get("data", {}).get("roles", []):
        ws.append([
            role.get("RoleName", ""),
            str(role.get("CreateDate", "")),
            role.get("Description", ""),
            role.get("Path", ""),
        ])
    _autofit(ws)


def sheet_lambda(wb: Workbook, svc: dict):
    ws = wb.create_sheet("Lambda")
    _header(ws, ["Region", "Function Name", "Runtime", "Memory (MB)", "Timeout (s)", "Last Modified"])

    regions = svc.get("data", {}).get("regions", {})
    for region, rdata in regions.items():
        if "error" in rdata:
            continue
        for fn in rdata.get("functions", []):
            ws.append([
                region,
                fn.get("FunctionName", ""),
                fn.get("Runtime", ""),
                fn.get("MemorySize", ""),
                fn.get("Timeout", ""),
                fn.get("LastModified", ""),
            ])
    _autofit(ws)


def sheet_rds(wb: Workbook, svc: dict):
    ws = wb.create_sheet("RDS")
    _header(ws, ["Region", "Identifier", "Engine", "Version", "Class", "Status", "Public", "Multi-AZ"])

    regions = svc.get("data", {}).get("regions", {})
    for region, rdata in regions.items():
        if "error" in rdata:
            continue
        for db in rdata.get("instances", []):
            public = db.get("PubliclyAccessible", False)
            row_idx = ws.max_row + 1
            ws.append([
                region,
                db.get("DBInstanceIdentifier", ""),
                db.get("Engine", ""),
                db.get("EngineVersion", ""),
                db.get("DBInstanceClass", ""),
                db.get("DBInstanceStatus", ""),
                "Yes" if public else "No",
                "Yes" if db.get("MultiAZ") else "No",
            ])
            if public:
                ws.cell(row_idx, 7).fill = WARN_FILL
    _autofit(ws)


def sheet_cloudwatch_alarms(wb: Workbook, svc: dict):
    ws = wb.create_sheet("CloudWatch Alarms")
    _header(ws, ["Region", "Alarm Name", "State", "Metric", "Namespace", "Description"])

    regions = svc.get("data", {}).get("regions", {})
    for region, rdata in regions.items():
        if "error" in rdata:
            continue
        for alarm in rdata.get("alarms", []):
            state = alarm.get("StateValue", "")
            row_idx = ws.max_row + 1
            ws.append([
                region,
                alarm.get("AlarmName", ""),
                state,
                alarm.get("MetricName", ""),
                alarm.get("Namespace", ""),
                alarm.get("AlarmDescription", ""),
            ])
            if state == "ALARM":
                ws.cell(row_idx, 3).fill = DANGER_FILL
    _autofit(ws)


def sheet_cost(wb: Workbook, svc: dict):
    ws = wb.create_sheet("Cost by Service")
    _header(ws, ["Service", "Amount (USD)", "Unit", "Period"])

    for period in svc.get("data", {}).get("cost_by_service", []):
        start = period.get("TimePeriod", {}).get("Start", "")
        end   = period.get("TimePeriod", {}).get("End", "")
        period_str = f"{start} → {end}"
        for group in period.get("Groups", []):
            service_name = group.get("Keys", [""])[0]
            amount = group.get("Metrics", {}).get("UnblendedCost", {})
            ws.append([
                service_name,
                float(amount.get("Amount", 0)),
                amount.get("Unit", "USD"),
                period_str,
            ])

    # Sort by amount descending
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    rows.sort(key=lambda r: r[1] or 0, reverse=True)
    for i, row in enumerate(rows, start=2):
        for j, val in enumerate(row, start=1):
            ws.cell(i, j).value = val

    _autofit(ws)


# ── main ──────────────────────────────────────────────────────────────────────

SERVICE_SHEET_MAP = {
    "ec2":          sheet_ec2_instances,
    "s3":           sheet_s3,
    "iam":          sheet_iam_users,
    "lambda":       sheet_lambda,
    "rds":          sheet_rds,
    "cloudwatch":   sheet_cloudwatch_alarms,
    "cost":         sheet_cost,
}


def export(json_path: Path) -> Path:
    data = json.loads(json_path.read_text())

    # Normalize single-service scan format to scan_all format
    if "service" in data and "result" in data and "services" not in data:
        data = {"services": {data["service"]: data["result"]}}

    wb = Workbook()
    sheet_summary(wb, data)

    services = data.get("services", {})

    # EC2 gets two sheets
    if "ec2" in services and services["ec2"].get("status") == "success":
        sheet_ec2_instances(wb, services["ec2"])
        sheet_security_groups(wb, services["ec2"])

    # IAM gets two sheets
    if "iam" in services and services["iam"].get("status") == "success":
        sheet_iam_users(wb, services["iam"])
        sheet_iam_roles(wb, services["iam"])

    # All other services
    for svc_name, builder in SERVICE_SHEET_MAP.items():
        if svc_name in ("ec2", "iam"):
            continue  # already handled above
        if svc_name in services and services[svc_name].get("status") == "success":
            builder(wb, services[svc_name])

    ts = datetime.now(timezone.utc).strftime("%y_%m_%d_%H_%M_%S")
    out_path = json_path.parent / f"{ts}_aws_scan.xlsx"
    wb.save(out_path)
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: export_to_excel.py <path-to-scan.json>")
        sys.exit(1)

    json_file = Path(sys.argv[1])
    if not json_file.exists():
        print(f"File not found: {json_file}")
        sys.exit(1)

    output = export(json_file)
    print(f"Excel file written to: {output}")
