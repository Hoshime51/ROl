"""Guardado Ironman transaccional con SQLite.

Reglas:
- Un único guardado automático por partida.
- Cada acción y sus consecuencias se guardan JUNTAS (transacción atómica).
- Si falla el guardado, se pausa y permite reintentar sin repetir la acción.
- No hay guardados manuales ni retroceso.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from typing import Any, Optional


class SaveGame:
    """Gestiona el guardado Ironman de una partida."""

    def __init__(self, save_path: str):
        self.save_path = save_path
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS game_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    state_json TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS action_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    action_type TEXT NOT NULL,
                    action_data TEXT,
                    result_data TEXT
                )
            """)
            conn.commit()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.save_path)
        conn.execute("PRAGMA journal_mode=WAL")
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self):
        """Transacción atómica: o se guarda todo o no se guarda nada."""
        conn = sqlite3.connect(self.save_path)
        conn.execute("PRAGMA journal_mode=WAL")
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def save_state(self, state: dict, action_type: Optional[str] = None,
                   action_data: Optional[dict] = None,
                   result_data: Optional[dict] = None) -> None:
        """Guarda el estado completo de forma transaccional.

        La acción y sus consecuencias se escriben juntas.
        """
        state_json = json.dumps(state, ensure_ascii=False, default=str)
        with self.transaction() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO game_state (id, state_json, updated_at) "
                "VALUES (1, ?, CURRENT_TIMESTAMP)",
                (state_json,),
            )
            if action_type:
                conn.execute(
                    "INSERT INTO action_log (action_type, action_data, result_data) "
                    "VALUES (?, ?, ?)",
                    (action_type,
                     json.dumps(action_data or {}, ensure_ascii=False, default=str),
                     json.dumps(result_data or {}, ensure_ascii=False, default=str)),
                )

    def load_state(self) -> Optional[dict]:
        """Carga el último estado guardado."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT state_json FROM game_state WHERE id = 1"
            ).fetchone()
            if row:
                return json.loads(row[0])
            return None

    def get_action_log(self, limit: int = 50) -> list:
        """Obtiene el historial de acciones."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT timestamp, action_type, action_data, result_data "
                "FROM action_log ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [
                {
                    "timestamp": r[0],
                    "action_type": r[1],
                    "action_data": json.loads(r[2]) if r[2] else {},
                    "result_data": json.loads(r[3]) if r[3] else {},
                }
                for r in rows
            ]

    def exists(self) -> bool:
        return os.path.exists(self.save_path) and self.load_state() is not None

    def delete(self) -> None:
        """Elimina la partida (solo al morir o por decisión explícita)."""
        if os.path.exists(self.save_path):
            os.remove(self.save_path)
        for ext in ("-wal", "-shm"):
            p = self.save_path + ext
            if os.path.exists(p):
                os.remove(p)


def list_saves(saves_dir: str) -> list:
    """Lista las partidas guardadas."""
    saves = []
    if not os.path.exists(saves_dir):
        return saves
    for f in os.listdir(saves_dir):
        if f.endswith(".db"):
            path = os.path.join(saves_dir, f)
            sg = SaveGame(path)
            state = sg.load_state()
            if state:
                saves.append({
                    "filename": f,
                    "path": path,
                    "character": state.get("character", {}).get("nombre", "?"),
                    "fecha": state.get("clock", {}),
                    "terminada": state.get("terminada", False),
                })
    return saves
