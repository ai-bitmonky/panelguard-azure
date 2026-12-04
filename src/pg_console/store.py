"""SQLite store behind the review console: every inspection result (for the shift board), the review tasks
(REVIEW and NO_VERDICT lanes), and the reviewer decisions as LABELS for the active-learning loop.

Azure: the same tables live in Azure Database for PostgreSQL Flexible Server; images in ADLS Gen2 (immutable).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from pg_common.schemas import InspectionResult, Lane, ReviewTask

_SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
  request_id TEXT PRIMARY KEY, part_id TEXT, station_id TEXT, product_variant TEXT, batch_id TEXT,
  lane TEXT, score REAL, reasons TEXT, model_version TEXT, created_at TEXT, total_ms REAL);
CREATE TABLE IF NOT EXISTS tasks (
  task_id TEXT PRIMARY KEY, request_id TEXT, part_id TEXT, station_id TEXT, lane TEXT, lane_reason TEXT,
  score REAL, status TEXT, human_decision TEXT, defect_type TEXT, reviewer_id TEXT, opened_at TEXT,
  decided_at TEXT, seconds_spent REAL, product_variant TEXT, model_version TEXT, image BLOB);
CREATE TABLE IF NOT EXISTS labels (
  part_id TEXT, label INTEGER, defect_type TEXT, reviewer_id TEXT, task_id TEXT, model_lane TEXT,
  model_score REAL, at TEXT, source TEXT);
CREATE INDEX IF NOT EXISTS ix_tasks_status ON tasks(status, opened_at);
"""

IST = timezone(timedelta(hours=5, minutes=30))


def shift_of(ts: datetime) -> str:
    h = ts.astimezone(IST).hour
    return "A" if 6 <= h < 14 else ("B" if 14 <= h < 22 else "C")


class ReviewStore:
    def __init__(self, path: str | Path = ":memory:", labels_jsonl: Optional[str | Path] = None) -> None:
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        self.labels_jsonl = Path(labels_jsonl) if labels_jsonl else None

    # ------------------------------------------------------------------ writes
    def record(self, result: InspectionResult, image: Optional[bytes] = None, batch_id: Optional[str] = None) -> Optional[ReviewTask]:
        """Store one result; open a review task when a person must decide. Returns the task (or None)."""
        lane = result.decision.lane
        score = result.prediction.score if result.prediction else None
        mv = result.prediction.model_version if result.prediction else None
        with self._lock, self._db:
            self._db.execute("INSERT OR REPLACE INTO results VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
                result.request_id, result.part_id, result.station_id, result.product_variant, batch_id, lane.value,
                score, json.dumps(result.decision.reason_codes), mv, result.created_at.isoformat(),
                result.timings_ms.get("total")))
            if lane not in (Lane.REVIEW, Lane.NO_VERDICT):
                return None
            task = ReviewTask(task_id=f"T-{uuid.uuid4().hex[:10]}", request_id=result.request_id, part_id=result.part_id,
                              station_id=result.station_id, lane_reason=",".join(result.decision.reason_codes) or lane.value,
                              score=score)
            self._db.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                task.task_id, task.request_id, task.part_id, task.station_id, lane.value, task.lane_reason, task.score,
                "open", None, None, None, task.opened_at.isoformat(), None, None, result.product_variant, mv, image))
            return task

    def decide(self, task_id: str, decision: str, reviewer_id: str, defect_type: Optional[str] = None,
               seconds_spent: Optional[float] = None) -> ReviewTask:
        if decision not in ("pass", "stop"):
            raise ValueError("decision must be 'pass' or 'stop'")
        now = datetime.now(timezone.utc)
        with self._lock, self._db:
            row = self._db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(task_id)
            if row["status"] == "done":
                raise ValueError(f"task {task_id} already decided")
            self._db.execute("UPDATE tasks SET status='done', human_decision=?, defect_type=?, reviewer_id=?, "
                             "decided_at=?, seconds_spent=? WHERE task_id=?",
                             (decision, defect_type, reviewer_id, now.isoformat(), seconds_spent, task_id))
            lab = {"part_id": row["part_id"], "label": 1 if decision == "stop" else 0, "defect_type": defect_type,
                   "reviewer_id": reviewer_id, "task_id": task_id, "model_lane": row["lane"], "model_score": row["score"],
                   "at": now.isoformat(), "source": "review_console"}
            self._db.execute("INSERT INTO labels VALUES (?,?,?,?,?,?,?,?,?)", tuple(lab.values()))
        if self.labels_jsonl:
            self.labels_jsonl.parent.mkdir(parents=True, exist_ok=True)
            with self.labels_jsonl.open("a") as fh:
                fh.write(json.dumps(lab) + "\n")
        return self.task(task_id)

    # ------------------------------------------------------------------ reads
    def _task(self, row: sqlite3.Row) -> ReviewTask:
        return ReviewTask(task_id=row["task_id"], request_id=row["request_id"], part_id=row["part_id"],
                          station_id=row["station_id"], lane_reason=row["lane_reason"], score=row["score"],
                          status=row["status"], human_decision=row["human_decision"], defect_type=row["defect_type"],
                          reviewer_id=row["reviewer_id"], opened_at=datetime.fromisoformat(row["opened_at"]),
                          decided_at=datetime.fromisoformat(row["decided_at"]) if row["decided_at"] else None,
                          seconds_spent=row["seconds_spent"])

    def task(self, task_id: str) -> ReviewTask:
        with self._lock:
            row = self._db.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        if row is None:
            raise KeyError(task_id)
        return self._task(row)

    def queue(self, limit: int = 50, station_id: Optional[str] = None) -> list[dict]:
        """Open tasks, oldest first, NO_VERDICT first (an unusable photo blocks the line longest)."""
        q = "SELECT * FROM tasks WHERE status='open'" + (" AND station_id=?" if station_id else "") + \
            " ORDER BY CASE lane WHEN 'no_verdict' THEN 0 ELSE 1 END, opened_at LIMIT ?"
        args = (station_id, limit) if station_id else (limit,)
        with self._lock:
            rows = self._db.execute(q, args).fetchall()
        return [{"task": self._task(r).model_dump(mode="json"), "lane": r["lane"], "product_variant": r["product_variant"],
                 "model_version": r["model_version"], "has_image": r["image"] is not None} for r in rows]

    def ping(self) -> bool:
        """True when the database answers a trivial query (readiness probe)."""
        try:
            with self._lock:
                self._db.execute("SELECT 1 FROM tasks LIMIT 1").fetchall()
            return True
        except Exception:
            return False

    def open_count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM tasks WHERE status='open'").fetchone()[0])

    def image(self, task_id: str) -> Optional[bytes]:
        with self._lock:
            row = self._db.execute("SELECT image FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return row["image"] if row else None

    def labels(self) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute("SELECT * FROM labels ORDER BY at").fetchall()]

    def summary(self, station_id: Optional[str] = None, hours: int = 8) -> dict:
        """Shift board: lane counts per hour block, review outcomes, model versions seen."""
        with self._lock:
            rows = self._db.execute("SELECT * FROM results" + (" WHERE station_id=?" if station_id else ""),
                                    (station_id,) if station_id else ()).fetchall()
            tasks = self._db.execute("SELECT lane, status, human_decision, seconds_spent FROM tasks" +
                                     (" WHERE station_id=?" if station_id else ""),
                                     (station_id,) if station_id else ()).fetchall()
        lanes = {k: 0 for k in ("pass", "review", "stop", "no_verdict")}
        blocks: dict[str, dict] = {}
        versions: dict[str, int] = {}
        for r in rows:
            lanes[r["lane"]] = lanes.get(r["lane"], 0) + 1
            ts = datetime.fromisoformat(r["created_at"]).astimezone(IST)
            key = ts.strftime("%Y-%m-%d %H:00") + f" (shift {shift_of(ts)})"
            b = blocks.setdefault(key, {k: 0 for k in lanes})
            b[r["lane"]] += 1
            if r["model_version"]:
                versions[r["model_version"]] = versions.get(r["model_version"], 0) + 1
        done = [t for t in tasks if t["status"] == "done"]
        secs = [t["seconds_spent"] for t in done if t["seconds_spent"] is not None]
        n = len(rows)
        return {"station_id": station_id or "*", "inspections": n, "lanes": lanes,
                "lane_share": {k: round(v / n, 4) if n else 0.0 for k, v in lanes.items()},
                "blocks": [{"block": k, **v} for k, v in sorted(blocks.items())[-hours:]],
                "reviews": {"open": len(tasks) - len(done), "done": len(done),
                            "human_pass": sum(1 for t in done if t["human_decision"] == "pass"),
                            "human_stop": sum(1 for t in done if t["human_decision"] == "stop"),
                            "median_seconds": sorted(secs)[len(secs) // 2] if secs else None},
                "model_versions": versions}
