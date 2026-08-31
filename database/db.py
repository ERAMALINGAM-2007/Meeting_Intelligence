import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from config import DB_PATH
from utils.file_utils import safe_delete_file


class DatabaseManager:

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._initialize_tables()
        self._migrate_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialize_tables(self):
        with self._connect() as conn:
            # 1. Meetings Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS meetings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    meeting_date TEXT,
                    summary TEXT,
                    transcript TEXT,
                    speaker_transcript TEXT,
                    audio_path TEXT,
                    duration_seconds REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 2. Participants Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS meeting_participants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    meeting_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
                )
            """)

            # 3. Key Points Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS meeting_key_points (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    meeting_id INTEGER NOT NULL,
                    point TEXT NOT NULL,
                    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
                )
            """)

            # 4. Decisions Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    meeting_id INTEGER NOT NULL,
                    decision TEXT NOT NULL,
                    context TEXT,
                    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
                )
            """)

            # 5. Action Items Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS action_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    meeting_id INTEGER,
                    meeting_title TEXT,
                    task TEXT NOT NULL,
                    owner TEXT,
                    deadline TEXT,
                    priority TEXT DEFAULT 'Medium',
                    status TEXT DEFAULT 'Pending',
                    confidence REAL DEFAULT 0.85,
                    evidence TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE SET NULL
                )
            """)

            # 6. Speaker Mappings Table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS speaker_mappings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    meeting_id INTEGER NOT NULL,
                    speaker_id TEXT NOT NULL,
                    assigned_name TEXT NOT NULL,
                    UNIQUE(meeting_id, speaker_id),
                    FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
                )
            """)

            conn.commit()

    def _migrate_schema(self):
        """Ensures all columns exist in previously created SQLite databases."""
        with self._connect() as conn:
            cursor = conn.cursor()

            # Check columns in meetings
            m_cols = [r["name"] for r in cursor.execute("PRAGMA table_info(meetings)").fetchall()]
            if "meeting_date" not in m_cols:
                cursor.execute("ALTER TABLE meetings ADD COLUMN meeting_date TEXT")
            if "speaker_transcript" not in m_cols:
                cursor.execute("ALTER TABLE meetings ADD COLUMN speaker_transcript TEXT")
            if "audio_path" not in m_cols:
                cursor.execute("ALTER TABLE meetings ADD COLUMN audio_path TEXT")
            if "duration_seconds" not in m_cols:
                cursor.execute("ALTER TABLE meetings ADD COLUMN duration_seconds REAL")

            # Check columns in action_items
            a_cols = [r["name"] for r in cursor.execute("PRAGMA table_info(action_items)").fetchall()]
            if "created_at" not in a_cols:
                cursor.execute("ALTER TABLE action_items ADD COLUMN created_at TIMESTAMP")
            if "updated_at" not in a_cols:
                cursor.execute("ALTER TABLE action_items ADD COLUMN updated_at TIMESTAMP")

            conn.commit()

    # ========================================================
    # MEETINGS OPERATIONS
    # ========================================================

    def save_full_meeting(
        self,
        title: str,
        meeting_date: Optional[str],
        summary: str,
        transcript: str,
        speaker_transcript: Optional[List[Dict[str, Any]]] = None,
        audio_path: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        participants: Optional[List[str]] = None,
        key_points: Optional[List[str]] = None,
        decisions: Optional[List[Dict[str, Any]]] = None,
        action_items: Optional[List[Dict[str, Any]]] = None,
        speaker_mappings: Optional[Dict[str, str]] = None
    ) -> int:
        speaker_transcript_json = json.dumps(speaker_transcript) if speaker_transcript else None

        with self._connect() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO meetings (
                    title, meeting_date, summary, transcript, speaker_transcript,
                    audio_path, duration_seconds
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                title, meeting_date, summary, transcript, speaker_transcript_json,
                audio_path, duration_seconds
            ))
            meeting_id = cursor.lastrowid

            if participants:
                for p in participants:
                    if p and str(p).strip():
                        cursor.execute("""
                            INSERT INTO meeting_participants (meeting_id, name)
                            VALUES (?, ?)
                        """, (meeting_id, str(p).strip()))

            if key_points:
                for kp in key_points:
                    if kp and str(kp).strip():
                        cursor.execute("""
                            INSERT INTO meeting_key_points (meeting_id, point)
                            VALUES (?, ?)
                        """, (meeting_id, str(kp).strip()))

            if decisions:
                for dec in decisions:
                    dec_text = dec.get("decision") if isinstance(dec, dict) else str(dec)
                    dec_ctx = dec.get("context") if isinstance(dec, dict) else None
                    if dec_text and str(dec_text).strip():
                        cursor.execute("""
                            INSERT INTO decisions (meeting_id, decision, context)
                            VALUES (?, ?, ?)
                        """, (meeting_id, str(dec_text).strip(), dec_ctx))

            if action_items:
                for act in action_items:
                    if isinstance(act, dict) and act.get("task"):
                        cursor.execute("""
                            INSERT INTO action_items (
                                meeting_id, meeting_title, task, owner, deadline,
                                priority, status, confidence, evidence
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            meeting_id,
                            title,
                            act.get("task"),
                            act.get("owner"),
                            act.get("deadline"),
                            act.get("priority", "Medium") or "Medium",
                            act.get("status", "Pending") or "Pending",
                            act.get("confidence", 0.85),
                            act.get("evidence")
                        ))

            if speaker_mappings:
                for spk_id, assigned_name in speaker_mappings.items():
                    if spk_id and assigned_name:
                        cursor.execute("""
                            INSERT OR REPLACE INTO speaker_mappings (meeting_id, speaker_id, assigned_name)
                            VALUES (?, ?, ?)
                        """, (meeting_id, spk_id, assigned_name))

            conn.commit()
            return meeting_id

    def get_meetings(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.cursor()
            rows = cursor.execute("""
                SELECT
                    m.id, m.title, m.meeting_date, m.summary, m.created_at, m.duration_seconds,
                    COUNT(DISTINCT a.id) as action_count,
                    COUNT(DISTINCT d.id) as decision_count
                FROM meetings m
                LEFT JOIN action_items a ON m.id = a.meeting_id
                LEFT JOIN decisions d ON m.id = d.meeting_id
                GROUP BY m.id
                ORDER BY m.id DESC
            """).fetchall()
            return [dict(row) for row in rows]

    def get_meeting_details(self, meeting_id: int) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.cursor()

            m_row = cursor.execute("""
                SELECT * FROM meetings WHERE id = ?
            """, (meeting_id,)).fetchone()

            if not m_row:
                return None

            meeting = dict(m_row)
            if meeting.get("speaker_transcript"):
                try:
                    meeting["speaker_transcript_list"] = json.loads(meeting["speaker_transcript"])
                except Exception:
                    meeting["speaker_transcript_list"] = []
            else:
                meeting["speaker_transcript_list"] = []

            p_rows = cursor.execute("""
                SELECT name FROM meeting_participants WHERE meeting_id = ?
            """, (meeting_id,)).fetchall()
            meeting["participants"] = [r["name"] for r in p_rows]

            kp_rows = cursor.execute("""
                SELECT point FROM meeting_key_points WHERE meeting_id = ?
            """, (meeting_id,)).fetchall()
            meeting["key_points"] = [r["point"] for r in kp_rows]

            dec_rows = cursor.execute("""
                SELECT id, decision, context FROM decisions WHERE meeting_id = ?
            """, (meeting_id,)).fetchall()
            meeting["decisions"] = [dict(r) for r in dec_rows]

            act_rows = cursor.execute("""
                SELECT * FROM action_items WHERE meeting_id = ? ORDER BY id ASC
            """, (meeting_id,)).fetchall()
            meeting["action_items"] = [dict(r) for r in act_rows]

            spk_rows = cursor.execute("""
                SELECT speaker_id, assigned_name FROM speaker_mappings WHERE meeting_id = ?
            """, (meeting_id,)).fetchall()
            meeting["speaker_mappings"] = {r["speaker_id"]: r["assigned_name"] for r in spk_rows}

            return meeting

    def delete_meeting(self, meeting_id: int):
        with self._connect() as conn:
            meeting = conn.execute(
                "SELECT audio_path FROM meetings WHERE id = ?",
                (meeting_id,)
            ).fetchone()
            if not meeting:
                return

            # Action items intentionally support standalone records, so remove only
            # the items belonging to this meeting before deleting the parent row.
            conn.execute("DELETE FROM action_items WHERE meeting_id = ?", (meeting_id,))
            conn.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
            conn.commit()

            safe_delete_file(meeting["audio_path"])

    def clear_all_data(self):
        """Deletes all records from all tables and resets sequences."""
        with self._connect() as conn:
            conn.execute("PRAGMA foreign_keys = OFF")
            tables = [
                "action_items", "decisions", "meeting_participants",
                "meeting_key_points", "speaker_mappings", "meetings"
            ]
            for t in tables:
                conn.execute(f"DELETE FROM {t}")
            conn.execute("""
                DELETE FROM sqlite_sequence
                WHERE name IN ('meetings', 'action_items', 'decisions', 'meeting_participants', 'meeting_key_points', 'speaker_mappings')
            """)
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")

    def update_speaker_mapping(self, meeting_id: int, speaker_id: str, new_name: str):
        with self._connect() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                INSERT OR REPLACE INTO speaker_mappings (meeting_id, speaker_id, assigned_name)
                VALUES (?, ?, ?)
            """, (meeting_id, speaker_id, new_name))

            m_row = cursor.execute("SELECT speaker_transcript FROM meetings WHERE id = ?", (meeting_id,)).fetchone()
            if m_row and m_row["speaker_transcript"]:
                try:
                    segments = json.loads(m_row["speaker_transcript"])
                    for s in segments:
                        if s.get("speaker") == speaker_id:
                            s["speaker"] = new_name
                    cursor.execute("""
                        UPDATE meetings SET speaker_transcript = ? WHERE id = ?
                    """, (json.dumps(segments), meeting_id))
                except Exception as e:
                    print(f"Error updating transcript speaker: {e}")

            cursor.execute("""
                UPDATE action_items SET owner = ? WHERE meeting_id = ? AND (owner = ? OR owner IS NULL)
            """, (new_name, meeting_id, speaker_id))

            conn.commit()

    # ========================================================
    # ACTION ITEMS CRUD
    # ========================================================

    def add_action_item(
        self,
        task: str,
        meeting_id: Optional[int] = None,
        meeting_title: Optional[str] = None,
        owner: Optional[str] = None,
        deadline: Optional[str] = None,
        priority: str = "Medium",
        status: str = "Pending",
        confidence: float = 1.0,
        evidence: Optional[str] = None
    ) -> int:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO action_items (
                    meeting_id, meeting_title, task, owner, deadline,
                    priority, status, confidence, evidence
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                meeting_id, meeting_title, task, owner, deadline,
                priority, status, confidence, evidence
            ))
            conn.commit()
            return cursor.lastrowid

    def get_action_items(
        self,
        status: Optional[str] = None,
        owner: Optional[str] = None,
        priority: Optional[str] = None,
        meeting_id: Optional[int] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM action_items WHERE 1=1"
        params = []

        if status and status != "All":
            query += " AND status = ?"
            params.append(status)

        if owner and owner != "All":
            query += " AND owner = ?"
            params.append(owner)

        if priority and priority != "All":
            query += " AND priority = ?"
            params.append(priority)

        if meeting_id:
            query += " AND meeting_id = ?"
            params.append(meeting_id)

        if search_query and search_query.strip():
            query += " AND (task LIKE ? OR owner LIKE ? OR meeting_title LIKE ?)"
            term = f"%{search_query.strip()}%"
            params.extend([term, term, term])

        query += " ORDER BY id DESC"

        with self._connect() as conn:
            cursor = conn.cursor()
            rows = cursor.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def update_action_status(self, action_id: int, new_status: str):
        with self._connect() as conn:
            conn.execute("""
                UPDATE action_items
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_status, action_id))
            conn.commit()

    def update_action_item(
        self,
        action_id: int,
        task: str,
        owner: Optional[str],
        deadline: Optional[str],
        priority: str,
        status: str
    ):
        with self._connect() as conn:
            conn.execute("""
                UPDATE action_items
                SET task = ?, owner = ?, deadline = ?, priority = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (task, owner, deadline, priority, status, action_id))
            conn.commit()

    def delete_action_item(self, action_id: int):
        with self._connect() as conn:
            conn.execute("DELETE FROM action_items WHERE id = ?", (action_id,))
            conn.commit()

    def get_all_owners(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute("""
                SELECT DISTINCT owner FROM action_items
                WHERE owner IS NOT NULL AND owner != ''
                ORDER BY owner ASC
            """).fetchall()
            return [r["owner"] for r in rows]
