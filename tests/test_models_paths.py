import sys

from noteforge import models


def test_nuitka_resources_and_models_do_not_depend_on_checkout(monkeypatch, tmp_path):
    package = tmp_path / "portable"
    monkeypatch.setattr(models, "__compiled__", object(), raising=False)
    monkeypatch.setattr(sys, "executable", str(package / "NoteForge.exe"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "user"))
    monkeypatch.delenv("NOTEFORGE_DATA_DIR", raising=False)
    assert models.resource_root() == package
    assert models.model_directory() == tmp_path / "user/BredStudio/NoteForge/models/oaf"
    assert models.model_directory("spleeter-4stems-onnx").name == "spleeter"
