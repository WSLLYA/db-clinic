# -*- coding: utf-8 -*-
"""Skill admin data layer for admin operations. Python 3.9 compatible."""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
from typing import Any, Dict, List

from db import DB_PATH

log = logging.getLogger("gateway.db_skill_admin")

_SHARED_DB: sqlite3.Connection = None
_DB_LOCK = threading.Lock()


def _get_db() -> sqlite3.Connection:
    """Return process-wide sqlite3 connection (lazy-init, thread-safe)."""
    global _SHARED_DB
    if _SHARED_DB is not None:
        return _SHARED_DB
    with _DB_LOCK:
        if _SHARED_DB is None:
            conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            _SHARED_DB = conn
    return _SHARED_DB


def get_skill_stats() -> Dict[str, Any]:
    """Get skill statistics for admin dashboard."""
    db = _get_db()
    with _DB_LOCK:
        # Total count
        total = db.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
        # Official count
        official = db.execute("SELECT COUNT(*) FROM skills WHERE is_official = 1").fetchone()[0]
        # Community count (non-official)
        community = db.execute("SELECT COUNT(*) FROM skills WHERE is_official = 0").fetchone()[0]
        # Pending review count (is_approved = 0 and not official)
        pending = db.execute(
            "SELECT COUNT(*) FROM skills WHERE is_approved = 0 AND is_official = 0"
        ).fetchone()[0]
        # Average rating (exclude unrated skills with rating = 0)
        avg_rating = db.execute(
            "SELECT AVG(rating) FROM skills WHERE rating > 0"
        ).fetchone()[0] or 0.0
        # Published count
        published = db.execute(
            "SELECT COUNT(*) FROM skills WHERE is_published = 1 AND is_official = 0"
        ).fetchone()[0]

        return {
            "total": total,
            "official": official,
            "community": community,
            "pending_review": pending,
            "average_rating": round(avg_rating, 2),
            "published": published,
        }


def get_all_skills(
    is_approved: int = None,
    is_official: int = None,
    search: str = "",
) -> List[Dict[str, Any]]:
    """Get all skills with optional filters for admin."""
    db = _get_db()
    with _DB_LOCK:
        query = """
            SELECT s.*, u.username as owner_name
            FROM skills s
            LEFT JOIN users u ON s.owner_id = u.id
            ORDER BY s.updated_at DESC
        """
        cur = db.execute(query)
        results = []
        for row in cur.fetchall():
            skill = dict(row)
            # Apply filters
            if is_approved is not None and skill["is_approved"] != is_approved:
                continue
            if is_official is not None and skill["is_official"] != is_official:
                continue
            if search:
                sl = search.lower()
                if sl not in skill["name"].lower() and sl not in skill["description"].lower():
                    continue
            # Parse metadata for display
            try:
                meta = json.loads(skill.get("metadata", "{}"))
                skill["category"] = meta.get("category", "")
                skill["skill_type"] = meta.get("skill_type", "case")
            except json.JSONDecodeError:
                skill["category"] = ""
                skill["skill_type"] = "case"
            results.append(skill)
        return results


def approve_skill(skill_id: str, approved: int) -> bool:
    """Set skill approval status. approved: 0=pending, 1=approved, 2=rejected."""
    db = _get_db()
    with _DB_LOCK:
        cur = db.execute(
            "UPDATE skills SET is_approved = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (approved, skill_id),
        )
        db.commit()
        log.info("skill %s approval status set to %s", skill_id, approved)
        return cur.rowcount > 0


def rate_skill(skill_id: str, rating: float) -> bool:
    """Set skill rating (0-5)."""
    if rating < 0 or rating > 5:
        return False
    db = _get_db()
    with _DB_LOCK:
        cur = db.execute(
            "UPDATE skills SET rating = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (rating, skill_id),
        )
        db.commit()
        log.info("skill %s rating set to %s", skill_id, rating)
        return cur.rowcount > 0


def delete_skill_admin(skill_id: str) -> bool:
    """Delete a skill (admin version, no ownership check)."""
    db = _get_db()
    with _DB_LOCK:
        db.execute("DELETE FROM user_active_skills WHERE skill_id = ?", (skill_id,))
        cur = db.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
        db.commit()
        log.info("admin deleted skill %s", skill_id)
        return cur.rowcount > 0