import pytest

from scripts.build_installer import write_uninstall_lists


def test_uninstall_list_uses_unicode_and_removes_directories_from_leaves(tmp_path):
    nested = tmp_path / "компоненты/ноты"
    nested.mkdir(parents=True)
    (nested / "notice.txt").write_text("notice", encoding="utf-8")
    (tmp_path / "NoteForge.exe").write_bytes(b"authored fixture")
    assert write_uninstall_lists(tmp_path) == 2
    files = (tmp_path / "install-files.txt").read_bytes().decode("utf-16-le").splitlines()
    assert "компоненты/ноты/notice.txt" in files
    assert not files[0].startswith("\ufeff")
    dirs = (tmp_path / "install-dirs.txt").read_bytes().decode("utf-16-le").splitlines()
    assert dirs.index("компоненты/ноты") < dirs.index("компоненты")
    # Regenerating must not add the two control lists to the removable file set.
    assert write_uninstall_lists(tmp_path) == 2


def test_installer_rejects_user_projects_and_audio(tmp_path):
    project = tmp_path / "composition.nforge"
    project.write_bytes(b"user-owned project")
    with pytest.raises(ValueError, match="User data"):
        write_uninstall_lists(tmp_path)
    assert project.read_bytes() == b"user-owned project"
    assert not (tmp_path / "install-files.txt").exists()
