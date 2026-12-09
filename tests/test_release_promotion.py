import pytest

from scripts.promote_candidate import validate_source

SOURCE = "a" * 40
RUN = {
    "headSha": SOURCE,
    "status": "completed",
    "conclusion": "success",
    "workflowName": "Windows build",
}


def test_acceptance_commit_can_add_only_documentation_and_evidence():
    validate_source(
        RUN,
        {
            "status": "ahead",
            "files": [
                {"filename": "validation/INSTALLER_TEST_REPORT.json"},
                {"filename": "release-readiness.json"},
                {"filename": "WORK_REPORT_RU.md"},
            ],
        },
        SOURCE,
    )
    for filename in (
        "src/noteforge/main.py",
        "scripts/build_package.py",
        "requirements-lock-windows.txt",
        "license_manifest.json",
        ".github/workflows/build.yml",
        "resources/render_pdf_page.ps1",
    ):
        with pytest.raises(ValueError, match="inputs changed"):
            validate_source(RUN, {"status": "ahead", "files": [{"filename": filename}]}, SOURCE)


def test_failed_build_renamed_code_or_truncated_comparison_cannot_be_promoted():
    with pytest.raises(ValueError, match="provenance"):
        validate_source({**RUN, "conclusion": "failure"}, {"status": "identical"}, SOURCE)
    with pytest.raises(ValueError, match="inputs changed"):
        validate_source(
            RUN,
            {
                "status": "ahead",
                "files": [
                    {"filename": "docs/old.py", "previous_filename": "src/noteforge/main.py"},
                ],
            },
            SOURCE,
        )
    with pytest.raises(ValueError, match="inputs changed"):
        validate_source(
            RUN, {"status": "ahead", "files": [{"filename": "README.md"}] * 300}, SOURCE
        )
