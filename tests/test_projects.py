import json
import sqlite3
from dataclasses import replace

import pytest

from noteforge.core import DrumEvent, MusicalGrid
from noteforge.projects import Project, ProjectRepository


def test_project_round_trip_keeps_raw_edited_and_quantized_separate(tmp_path):
    raw = DrumEvent(1.234, "snare", 38, 90, 0.8)
    project = Project(
        "Дорожка с пробелами.wav", "a" * 64, MusicalGrid(95), [raw],
        [replace(raw, velocity=70, source="user")], [replace(raw, quantized_tick=960)], 12.5,
    )
    path = tmp_path / "Мой проект.nforge"
    repository = ProjectRepository()
    repository.save(project, path)
    loaded = repository.load(path)
    assert loaded == project
    assert loaded.original_events[0].quantized_tick is None
    assert loaded.edited_events[0].velocity == 70
    with pytest.raises(FileExistsError):
        repository.save(project, path)


def test_corrupt_project_is_rejected_without_overwrite(tmp_path):
    path = tmp_path / "broken.nforge"
    original = b"not sqlite"
    path.write_bytes(original)
    with pytest.raises(ValueError, match="повреждён"):
        ProjectRepository().load(path)
    assert path.read_bytes() == original


def test_old_project_without_subdivision_uses_legacy_default(tmp_path):
    project = Project("source.wav", "a" * 64, MusicalGrid(), [], [], [], 4)
    path = tmp_path / "legacy.nforge"
    repository = ProjectRepository()
    repository.save(project, path)
    with sqlite3.connect(path) as connection:
        info = json.loads(connection.execute("SELECT metadata FROM project").fetchone()[0])
        del info["subdivision"]
        connection.execute("UPDATE project SET metadata=?", (json.dumps(info),))
    assert repository.load(path).subdivision == 16
