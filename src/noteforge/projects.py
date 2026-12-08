"""Versioned local project storage. Audio and model weights are never embedded."""

import json
import os
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from noteforge.core import DrumEvent, MusicalGrid


@dataclass
class Project:
    source_path: str
    source_sha256: str
    grid: MusicalGrid
    original_events: list[DrumEvent]
    edited_events: list[DrumEvent]
    quantized_events: list[DrumEvent]
    duration_seconds: float
    analysis_directory: str | None = None
    subdivision: int | None = 16

    def __post_init__(self):
        if self.subdivision is not None and self.subdivision not in (4, 8, 16, 32):
            raise ValueError("Неподдерживаемая сетка квантования проекта")


class ProjectRepository:
    SCHEMA_VERSION = 1

    def save(self, project: Project, path, overwrite=False):
        path = Path(path).resolve()
        if path.exists() and not overwrite:
            raise FileExistsError("Проект уже существует")
        if any(event.quantized_tick is not None for event in project.original_events):
            raise ValueError("Исходные события не должны содержать квантованные времена")
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(prefix="noteforge-project-", dir=path.parent)
        os.close(descriptor)
        temporary = Path(name)
        try:
            with closing(sqlite3.connect(temporary)) as connection, connection:
                connection.execute(f"PRAGMA user_version={self.SCHEMA_VERSION}")
                connection.execute("CREATE TABLE project (metadata TEXT NOT NULL)")
                connection.execute(
                    "CREATE TABLE events (kind TEXT NOT NULL, position INTEGER NOT NULL, "
                    "value TEXT NOT NULL, PRIMARY KEY (kind, position))",
                )
                info = {
                    "source_path": project.source_path, "source_sha256": project.source_sha256,
                    "grid": vars(project.grid), "duration_seconds": project.duration_seconds,
                    "analysis_directory": project.analysis_directory,
                    "subdivision": project.subdivision,
                }
                connection.execute("INSERT INTO project VALUES (?)", (
                    json.dumps(info, ensure_ascii=False, allow_nan=False),
                ))
                for kind in ("original", "edited", "quantized"):
                    events = getattr(project, f"{kind}_events")
                    connection.executemany("INSERT INTO events VALUES (?, ?, ?)", [
                        (kind, index, json.dumps(event.to_dict(), allow_nan=False))
                        for index, event in enumerate(events)
                    ])
            if not overwrite and path.exists():
                raise FileExistsError("Проект уже существует")
            if overwrite:
                temporary.replace(path)
            else:
                temporary.rename(path)
        finally:
            temporary.unlink(missing_ok=True)

    def load(self, path):
        path = Path(path).resolve()
        if not path.is_file():
            raise FileNotFoundError("Файл проекта не найден")
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
                version = connection.execute("PRAGMA user_version").fetchone()[0]
                if version != self.SCHEMA_VERSION:
                    raise ValueError("Версия формата проекта не поддерживается")
                row = connection.execute("SELECT metadata FROM project").fetchone()
                if row is None:
                    raise ValueError("Проект не содержит метаданных")
                info = json.loads(row[0])
                groups = {}
                for kind in ("original", "edited", "quantized"):
                    rows = connection.execute(
                        "SELECT value FROM events WHERE kind=? ORDER BY position", (kind,),
                    )
                    groups[f"{kind}_events"] = [DrumEvent(**json.loads(row[0])) for row in rows]
                return Project(
                    source_path=info["source_path"], source_sha256=info["source_sha256"],
                    grid=MusicalGrid(**info["grid"]), duration_seconds=info["duration_seconds"],
                    analysis_directory=info.get("analysis_directory"),
                    subdivision=info.get("subdivision", 16),
                    **groups,
                )
        except (sqlite3.Error, KeyError, TypeError, json.JSONDecodeError) as error:
            raise ValueError("Файл проекта повреждён или имеет неподдерживаемый формат") from error
