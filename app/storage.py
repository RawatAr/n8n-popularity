from __future__ import annotations
from typing import List, Dict, Optional
from threading import RLock
from collections import Counter
import sqlite3
from datetime import datetime
from .models import Workflow, SummaryStats, PopularityMetrics


class SQLiteStore:
    def __init__(self, db_path: str = "workflows.db") -> None:
        self.db_path = db_path
        self._lock = RLock()
        self._init_db()

    def _init_db(self) -> None:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            # Ensure table exists with source_id and composite primary key (platform, source_id, country)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS workflows (
                    workflow TEXT,
                    platform TEXT,
                    country TEXT,
                    source_id TEXT,
                    views INTEGER,
                    likes INTEGER,
                    comments INTEGER,
                    like_to_view_ratio REAL,
                    comment_to_view_ratio REAL,
                    replies INTEGER,
                    unique_contributors INTEGER,
                    thread_views INTEGER,
                    search_volume INTEGER,
                    change_60d REAL,
                    created_at TEXT,
                    PRIMARY KEY (platform, source_id, country)
                )
            """)
            # Detect and migrate legacy schemas
            try:
                cursor.execute("PRAGMA table_info(workflows)")
                cols = cursor.fetchall()
                col_names = [row[1] for row in cols]
                pk_cols = {row[1] for row in cols if row[5] > 0}  # row[1]=name, row[5]=pk flag
                # Case A: very old table with PRIMARY KEY(workflow)
                if pk_cols == {"workflow"}:
                    cursor.execute("ALTER TABLE workflows RENAME TO workflows_old")
                    cursor.execute("""
                        CREATE TABLE workflows (
                            workflow TEXT,
                            platform TEXT,
                            country TEXT,
                            source_id TEXT,
                            views INTEGER,
                            likes INTEGER,
                            comments INTEGER,
                            like_to_view_ratio REAL,
                            comment_to_view_ratio REAL,
                            replies INTEGER,
                            unique_contributors INTEGER,
                            thread_views INTEGER,
                            search_volume INTEGER,
                            change_60d REAL,
                            created_at TEXT,
                            PRIMARY KEY (platform, source_id, country)
                        )
                    """)
                    cursor.execute("""
                        INSERT OR REPLACE INTO workflows
                        SELECT workflow, platform, country, workflow as source_id, views, likes, comments,
                               like_to_view_ratio, comment_to_view_ratio,
                               replies, unique_contributors, thread_views,
                               search_volume, change_60d, created_at
                        FROM workflows_old
                    """)
                    cursor.execute("DROP TABLE workflows_old")
                # Case B: table has composite PK on (workflow, platform, country) but no source_id column
                elif "source_id" not in col_names:
                    cursor.execute("ALTER TABLE workflows RENAME TO workflows_old")
                    cursor.execute("""
                        CREATE TABLE workflows (
                            workflow TEXT,
                            platform TEXT,
                            country TEXT,
                            source_id TEXT,
                            views INTEGER,
                            likes INTEGER,
                            comments INTEGER,
                            like_to_view_ratio REAL,
                            comment_to_view_ratio REAL,
                            replies INTEGER,
                            unique_contributors INTEGER,
                            thread_views INTEGER,
                            search_volume INTEGER,
                            change_60d REAL,
                            created_at TEXT,
                            PRIMARY KEY (platform, source_id, country)
                        )
                    """)
                    cursor.execute("""
                        INSERT OR REPLACE INTO workflows
                        SELECT workflow, platform, country, workflow as source_id, views, likes, comments,
                               like_to_view_ratio, comment_to_view_ratio,
                               replies, unique_contributors, thread_views,
                               search_volume, change_60d, created_at
                        FROM workflows_old
                    """)
                    cursor.execute("DROP TABLE workflows_old")
            except Exception:
                # Best-effort migration; continue
                pass
            conn.commit()
            conn.close()

    def upsert_bulk(self, items: List[Workflow]) -> int:
        added = 0
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            for w in items:
                metrics = w.popularity_metrics
                # Using UPSERT keyed by (platform, source_id, country). Fallback to title if source_id missing.
                source_id = w.source_id or w.workflow
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO workflows (
                        workflow, platform, country, source_id,
                        views, likes, comments, like_to_view_ratio, comment_to_view_ratio,
                        replies, unique_contributors, thread_views,
                        search_volume, change_60d, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        w.workflow, w.platform, w.country, source_id,
                        metrics.views, metrics.likes, metrics.comments,
                        metrics.like_to_view_ratio, metrics.comment_to_view_ratio,
                        metrics.replies, metrics.unique_contributors, metrics.thread_views,
                        metrics.search_volume, metrics.change_60d, w.created_at.isoformat(),
                    ),
                )
                added += 1
            conn.commit()
            conn.close()
        return added

    def list(self, platform: Optional[str], country: Optional[str], limit: int, offset: int) -> List[Workflow]:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            query = "SELECT workflow, platform, country, source_id, views, likes, comments, like_to_view_ratio, comment_to_view_ratio, replies, unique_contributors, thread_views, search_volume, change_60d, created_at FROM workflows WHERE 1=1"
            params = []
            if platform:
                query += " AND platform = ?"
                params.append(platform)
            if country:
                query += " AND country = ?"
                params.append(country)
            query += " ORDER BY workflow LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()

            workflows = []
            for row in rows:
                # row indices match SELECT order above
                metrics = PopularityMetrics(
                    views=row[4], likes=row[5], comments=row[6],
                    like_to_view_ratio=row[7], comment_to_view_ratio=row[8],
                    replies=row[9], unique_contributors=row[10], thread_views=row[11],
                    search_volume=row[12], change_60d=row[13]
                )
                workflows.append(
                    Workflow(
                        workflow=row[0],
                        platform=row[1],
                        country=row[2],
                        source_id=row[3],
                        popularity_metrics=metrics,
                        created_at=datetime.fromisoformat(row[14])
                    )
                )
            return workflows

    def count(self) -> int:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM workflows")
            count = cursor.fetchone()[0]
            conn.close()
            return count

    def summary(self) -> SummaryStats:
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("SELECT platform, COUNT(*) FROM workflows GROUP BY platform")
            by_platform = {row[0]: row[1] for row in cursor.fetchall()}

            cursor.execute("SELECT country, COUNT(*) FROM workflows GROUP BY country")
            by_country = {row[0]: row[1] for row in cursor.fetchall()}

            total = sum(by_platform.values())
            conn.close()
            return SummaryStats(total=total, by_platform=by_platform, by_country=by_country)


store = SQLiteStore()