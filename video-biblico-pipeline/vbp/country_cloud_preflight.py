"""Offline, plan-only proposal for a bounded private geographic cloud pilot.

No transport, deployment, account inspection, state creation, review issuance,
or assumption that a documented free allowance is available to an account.
"""
from __future__ import annotations

from datetime import date
import hashlib
import json
from urllib.parse import urlsplit

from . import wikimedia_country_discovery as geo
from .research_discovery import DEFAULT_FETCH_TIMEOUT, FETCH_ACCEPT, FETCH_USER_AGENT

POLICY_CHECKED_UTC = "2026-12-20"
JOB_LIMIT_MINUTES = 5
GITHUB_LINUX_2CORE_MICRO_USD_PER_MIN = 6_000
GITHUB_FREE_INCLUDED_COMPUTE_MICRO_USD = 12_000_000
PRIVATE_BUNDLE_LIMIT_BYTES = 8 * 1024 * 1024  # proposed, not a measured size or a grant
MIN_SOURCE_SPACING_SECONDS = 15


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":")).encode("ascii")).hexdigest()


def prepare(as_of: date, countries=geo.DEFAULT_COUNTRIES) -> dict:
    """Pin the geographic plan and proposed transport/runtime bounds.

    Deliberately distinct from the article/bibliography operator round: that
    round cannot be renewed, reset, rerouted or used as approval here.
    """
    plan = geo.plan(as_of, countries)
    day = date.fromisoformat(plan["day"])
    requests = []
    for request in plan["requests"]:
        url = request["url"]
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != "wikimedia.org"
                or parsed.query or parsed.fragment or parsed.username or parsed.password
                or url != geo.build_url(request["country"], day)
                or hashlib.sha256(url.encode("ascii")).hexdigest() != request["request_sha256"]):
            raise ValueError("geographic request outside exact reviewed candidate scope")
        requests.append({key: request[key] for key in ("country", "day", "url", "request_sha256")})
    profile = {
        "source_id": geo.SOURCE_ID, "quota_family": "wikimedia_public_analytics",
        "method": "GET", "scheme": "https", "host": "wikimedia.org",
        "user_agent": FETCH_USER_AGENT, "accept": FETCH_ACCEPT, "required_content_type": "application/json",
        "socket_timeout_seconds": DEFAULT_FETCH_TIMEOUT, "credentials": "none",
        "max_proposed_total_attempts": len(requests), "max_redirects": 0, "max_retries": 0,
        "max_proposed_response_bytes": geo.MAX_BYTES,
        "max_proposed_total_raw_response_bytes": geo.MAX_BYTES * len(requests),
        "concurrency": 1, "min_spacing_after_completion_seconds": MIN_SOURCE_SPACING_SECONDS,
        "stop_round_on_first_error": True, "reject_configured_proxy_no_bypass": True,
        "prior_article_round_policy": "preserve_consumed_round_no_reset_or_reuse",
        "shared_provider_quota_required": True, "prior_round_not_a_grant": True,
        "requests": requests,
    }
    runtime = {
        "candidate": "github_actions_private_standard_linux_2core",
        "status": "UNVERIFIED_ACCOUNT_AND_PERSISTENCE",
        "proposed_max_jobs": 1, "proposed_job_timeout_minutes": JOB_LIMIT_MINUTES,
        "proposed_max_private_bundle_bytes": PRIVATE_BUNDLE_LIMIT_BYTES,
        "automatic_schedule": False, "public_repository_live_execution_allowed": False,
        "artifact_storage_is_durable_ledger": False,
        "pricing_snapshot_date_utc": POLICY_CHECKED_UTC,
        "documented_free_compute_allowance_micro_usd_per_month": GITHUB_FREE_INCLUDED_COMPUTE_MICRO_USD,
        "documented_free_shared_storage_mb": 500,
        "documented_linux_2core_rate_micro_usd_per_minute": GITHUB_LINUX_2CORE_MICRO_USD_PER_MIN,
        "proposed_max_metered_compute_equivalent_micro_usd": JOB_LIMIT_MINUTES * GITHUB_LINUX_2CORE_MICRO_USD_PER_MIN,
        "actual_remaining_allowance_micro_usd": None, "actual_remaining_storage_bytes": None,
        "actual_incremental_charge_brl": None, "incremental_cost_ceiling_brl": 0,
        "pricing_requires_current_account_revalidation": True,
    }
    gates = [
        {"id": "distinct_owner_scope", "status": "REQUIRED", "evidence": "new exact geographic scope; prior round not transferable"},
        {"id": "provider_quota_continuity", "status": "REQUIRED", "evidence": "retain completed article pilot and reconcile shared Wikimedia requests without reset"},
        {"id": "private_runtime", "status": "NOT_VERIFIED", "evidence": "private access, no raw data in public actions logs or artifacts"},
        {"id": "zero_overage", "status": "NOT_VERIFIED", "evidence": "account's current free headroom and effective spending block, not only a listed free plan"},
        {"id": "durable_atomic_ledger", "status": "NOT_VERIFIED", "evidence": "reserve before network, persist across runner loss, restore and reject duplicate/overlapping rounds"},
        {"id": "private_capture_recovery", "status": "NOT_VERIFIED", "evidence": "private bounded evidence store, integrity, retention and restore; expiring CI artifacts alone insufficient"},
        {"id": "provider_egress_and_review", "status": "NOT_VERIFIED", "evidence": "actual authorized runtime egress, current policies and exact approved bytes; no credentials or proxy bypass"},
    ]
    return {
        "schema_version": 1, "mode": "offline_country_cloud_preflight", "status": "BLOCKED_RUNTIME_AND_REVIEW_UNVERIFIED",
        "plan_sha256": plan["plan_sha256"], "profile_sha256": _digest(profile),
        "runtime_proposal_sha256": _digest(runtime), "plan": plan, "profile": profile, "runtime": runtime,
        "gates": gates,
        "documentary_sources": {
            "github_included_usage": "https://docs.github.com/en/billing/reference/product-usage-included",
            "github_runner_pricing": "https://docs.github.com/en/billing/reference/actions-runner-pricing",
            "github_overage": "https://docs.github.com/en/billing/concepts/product-billing/github-actions",
            "github_budget_caveats": "https://docs.github.com/en/billing/concepts/budgets-and-alerts",
            "github_artifact_access": "https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts",
            "github_artifact_retention": "https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository",
            "wikimedia_access": "https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html",
            "wikimedia_rate_limits": "https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits",
        },
        "review_template": {"approved": False, "plan_sha256": plan["plan_sha256"],
                            "profile_sha256": _digest(profile), "runtime_proposal_sha256": _digest(runtime),
                            "evidence_required": [row["id"] for row in gates]},
        "network_requests": 0, "live_authorized": False, "source_grants_issued": False,
        "source_homologated": False, "ranking_authorized": False,
    }
