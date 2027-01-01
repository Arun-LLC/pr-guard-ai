"""GitHub Marketplace subscription store and monthly quota enforcement."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Base monthly PR review quotas keyed by Marketplace plan slug substring or exact ID.
PLAN_QUOTAS: dict[str, int] = {
    "free": 50,
    "pro": 500,
    "team": 2500,
}

AI_ENABLED_TIERS = frozenset({"pro", "team"})


@dataclass(frozen=True)
class SubscriptionState:
    account_id: int
    account_login: str
    plan_slug: str
    tier: str
    unit_count: int
    monthly_limit: int
    used_this_month: int
    ai_enabled: bool
    status: str  # active | cancelled


def classify_tier(plan_name_or_slug: str) -> str:
    """Map an arbitrary GitHub Marketplace plan slug/name to free, pro, or team."""
    lowered = (plan_name_or_slug or "").lower()
    if "team" in lowered or "enterprise" in lowered or "org" in lowered:
        return "team"
    if "pro" in lowered or "plus" in lowered or "paid" in lowered:
        return "pro"
    return "free"


def compute_monthly_limit(tier: str, unit_count: int) -> int:
    """Calculate allowed monthly PR scans for a plan tier and seat count."""
    base = PLAN_QUOTAS.get(tier, PLAN_QUOTAS["free"])
    units = max(1, unit_count)
    if tier == "team":
        return base + max(0, units - 1) * 500
    return base


class BillingStore:
    """SQLite-backed GitHub Marketplace subscription and monthly usage store."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS subscriptions (
                    account_id INTEGER PRIMARY KEY,
                    account_login TEXT NOT NULL,
                    plan_id INTEGER,
                    plan_slug TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    unit_count INTEGER NOT NULL DEFAULT 1,
                    billing_cycle TEXT NOT NULL DEFAULT 'monthly',
                    status TEXT NOT NULL DEFAULT 'active',
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS monthly_usage (
                    account_id INTEGER NOT NULL,
                    period_ym TEXT NOT NULL,
                    used_count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (account_id, period_ym)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS repo_learnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER NOT NULL,
                    repo_full_name TEXT NOT NULL,
                    rule_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _current_period() -> str:
        return datetime.now(UTC).strftime("%Y-%m")

    def apply_marketplace_event(self, payload: dict[str, Any]) -> SubscriptionState:
        """Process a GitHub ``marketplace_purchase`` webhook payload."""
        action = str(payload.get("action", "")).lower()
        purchase = payload.get("marketplace_purchase") or {}
        account = purchase.get("account") or {}
        account_id = int(account["id"])
        account_login = str(account.get("login", ""))
        plan = purchase.get("plan") or {}
        plan_id = int(plan.get("id") or 0)
        plan_slug = str(plan.get("slug") or plan.get("name") or "free")
        unit_count = max(1, int(purchase.get("unit_count") or 1))
        billing_cycle = str(purchase.get("billing_cycle") or "monthly")
        now = datetime.now(UTC).isoformat()

        if action == "cancelled":
            status = "cancelled"
            tier = "free"
            plan_slug = "free"
            unit_count = 1
        elif action in {"purchased", "changed", "pending_change_cancelled"}:
            status = "active"
            tier = classify_tier(plan_slug)
        elif action == "pending_change":
            # Keep existing active entitlement until effective_date; update login/timestamp.
            existing = self.get_subscription(account_id, account_login)
            return existing
        else:
            status = "active"
            tier = classify_tier(plan_slug)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO subscriptions (
                    account_id, account_login, plan_id, plan_slug, tier,
                    unit_count, billing_cycle, status, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(account_id) DO UPDATE SET
                    account_login = excluded.account_login,
                    plan_id = excluded.plan_id,
                    plan_slug = excluded.plan_slug,
                    tier = excluded.tier,
                    unit_count = excluded.unit_count,
                    billing_cycle = excluded.billing_cycle,
                    status = excluded.status,
                    updated_at = excluded.updated_at
                """,
                (account_id, account_login, plan_id, plan_slug, tier, unit_count, billing_cycle, status, now),
            )
        return self.get_subscription(account_id, account_login)

    def get_subscription(self, account_id: int, default_login: str = "") -> SubscriptionState:
        """Return the account's active plan & current-month usage (defaults to Free)."""
        period = self._current_period()
        with self._connect() as conn:
            sub = conn.execute(
                "SELECT * FROM subscriptions WHERE account_id = ?",
                (account_id,),
            ).fetchone()
            usage = conn.execute(
                "SELECT used_count FROM monthly_usage WHERE account_id = ? AND period_ym = ?",
                (account_id, period),
            ).fetchone()

        used = int(usage["used_count"]) if usage else 0
        if not sub:
            return SubscriptionState(
                account_id=account_id,
                account_login=default_login,
                plan_slug="free",
                tier="free",
                unit_count=1,
                monthly_limit=PLAN_QUOTAS["free"],
                used_this_month=used,
                ai_enabled=False,
                status="active",
            )

        tier = str(sub["tier"])
        units = int(sub["unit_count"])
        status = str(sub["status"])
        return SubscriptionState(
            account_id=account_id,
            account_login=str(sub["account_login"]),
            plan_slug=str(sub["plan_slug"]),
            tier=tier,
            unit_count=units,
            monthly_limit=compute_monthly_limit(tier, units),
            used_this_month=used,
            ai_enabled=(status == "active" and tier in AI_ENABLED_TIERS),
            status=status,
        )

    def consume_quota(self, account_id: int, default_login: str = "") -> tuple[bool, SubscriptionState]:
        """Atomically check and consume 1 PR review from the account's monthly quota."""
        state = self.get_subscription(account_id, default_login)
        if state.used_this_month >= state.monthly_limit:
            return False, state

        period = self._current_period()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO monthly_usage (account_id, period_ym, used_count)
                VALUES (?, ?, 1)
                ON CONFLICT(account_id, period_ym) DO UPDATE SET
                    used_count = monthly_usage.used_count + 1
                """,
                (account_id, period),
            )
        return True, self.get_subscription(account_id, default_login)

    def purge_account(self, account_id: int) -> None:
        """Remove stored subscription, usage, and repo learnings when an installation is removed."""
        with self._connect() as conn:
            conn.execute("DELETE FROM monthly_usage WHERE account_id = ?", (account_id,))
            conn.execute("DELETE FROM repo_learnings WHERE account_id = ?", (account_id,))
            conn.execute(
                "DELETE FROM subscriptions WHERE account_id = ? AND (status = 'cancelled' OR tier = 'free')",
                (account_id,),
            )

    def add_repo_learning(self, account_id: int, repo_full_name: str, rule_text: str) -> list[str]:
        """Store a concise per-repo review preference rule (no customer source code)."""
        cleaned = " ".join(rule_text.split()).strip()[:250]
        if not cleaned or not repo_full_name:
            return self.list_repo_learnings(repo_full_name)
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM repo_learnings WHERE repo_full_name = ? AND LOWER(rule_text) = LOWER(?)",
                (repo_full_name, cleaned),
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO repo_learnings (account_id, repo_full_name, rule_text, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (account_id, repo_full_name, cleaned, now),
                )
        return self.list_repo_learnings(repo_full_name)

    def list_repo_learnings(self, repo_full_name: str, *, limit: int = 20) -> list[str]:
        """Return saved preference rules for a repository."""
        if not repo_full_name:
            return []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT rule_text FROM repo_learnings WHERE repo_full_name = ? ORDER BY id DESC LIMIT ?",
                (repo_full_name, limit),
            ).fetchall()
        return [str(r["rule_text"]) for r in rows]

    def clear_repo_learnings(self, repo_full_name: str) -> int:
        """Delete all saved learning preferences for a repository."""
        if not repo_full_name:
            return 0
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM repo_learnings WHERE repo_full_name = ?",
                (repo_full_name,),
            )
        return int(cur.rowcount or 0)
