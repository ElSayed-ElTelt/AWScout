"""IAM scanner: users, roles, policies, access keys."""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from core.models import ServiceResult


def scan(regions: list[str]) -> dict:  # noqa: ARG001 — IAM is global
    try:
        client = boto3.client("iam")

        # Users
        users = []
        paginator = client.get_paginator("list_users")
        for page in paginator.paginate():
            for user in page["Users"]:
                keys_resp = client.list_access_keys(UserName=user["UserName"])
                user["AccessKeys"] = keys_resp.get("AccessKeyMetadata", [])
                users.append(user)

        # Roles
        roles = []
        paginator = client.get_paginator("list_roles")
        for page in paginator.paginate():
            roles.extend(page["Roles"])

        # Policies (customer managed)
        policies = []
        paginator = client.get_paginator("list_policies")
        for page in paginator.paginate(Scope="Local"):
            policies.extend(page["Policies"])

        # Password policy
        try:
            password_policy = client.get_account_password_policy().get("PasswordPolicy", {})
        except ClientError:
            password_policy = None

        return ServiceResult(
            status="success",
            data={
                "users": users,
                "roles": roles,
                "policies": policies,
                "password_policy": password_policy,
            },
        ).to_dict()

    except ClientError as e:
        return ServiceResult(status="error", error_message=str(e)).to_dict()
