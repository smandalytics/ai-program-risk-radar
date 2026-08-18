import pytest

from src.ingestion.folder_scanner import FolderScanError, scan_folder


def test_scans_supported_extensions_only(tmp_path):
    (tmp_path / "charter.pdf").write_bytes(b"pdf content")
    (tmp_path / "notes.docx").write_bytes(b"docx content")
    (tmp_path / "readme.txt").write_text("txt content")
    (tmp_path / "image.jpg").write_bytes(b"not a document")
    (tmp_path / "data.csv").write_text("a,b,c")

    result = scan_folder(str(tmp_path))

    names = {f.filename for f in result.files}
    assert names == {"charter.pdf", "notes.docx", "readme.txt"}
    assert result.skipped == []


def test_recurses_into_subdirectories(tmp_path):
    subdir = tmp_path / "docs" / "planning"
    subdir.mkdir(parents=True)
    (subdir / "schedule.txt").write_text("schedule content")

    result = scan_folder(str(tmp_path))

    assert len(result.files) == 1
    assert result.files[0].relative_path == "docs/planning/schedule.txt"


def test_skips_excluded_directory_names(tmp_path):
    excluded = tmp_path / "node_modules"
    excluded.mkdir()
    (excluded / "package.txt").write_text("should not be scanned")
    (tmp_path / "charter.txt").write_text("real content")

    result = scan_folder(str(tmp_path))

    names = {f.filename for f in result.files}
    assert names == {"charter.txt"}


def test_skips_dot_directories(tmp_path):
    dotdir = tmp_path / ".git"
    dotdir.mkdir()
    (dotdir / "config.txt").write_text("git internals")
    (tmp_path / "charter.txt").write_text("real content")

    result = scan_folder(str(tmp_path))

    names = {f.filename for f in result.files}
    assert names == {"charter.txt"}


def test_path_does_not_exist_raises():
    with pytest.raises(FolderScanError, match="Folder not found"):
        scan_folder("/definitely/does/not/exist/anywhere")


def test_path_is_a_file_not_a_directory_raises(tmp_path):
    file_path = tmp_path / "not_a_folder.txt"
    file_path.write_text("hello")

    with pytest.raises(FolderScanError, match="Not a directory"):
        scan_folder(str(file_path))


def test_empty_folder_returns_empty_result_not_an_error(tmp_path):
    result = scan_folder(str(tmp_path))

    assert result.files == []
    assert result.skipped == []


def test_file_count_cap_exceeded_raises(tmp_path):
    for i in range(55):
        (tmp_path / f"doc{i}.txt").write_text(f"content {i}")

    with pytest.raises(FolderScanError, match="more than 50"):
        scan_folder(str(tmp_path))


def test_oversized_file_is_skipped_not_fatal(tmp_path):
    big_file = tmp_path / "huge.txt"
    big_file.write_bytes(b"x" * (21 * 1024 * 1024))  # 21 MB, over the 20 MB cap
    (tmp_path / "normal.txt").write_text("normal content")

    result = scan_folder(str(tmp_path))

    names = {f.filename for f in result.files}
    assert names == {"normal.txt"}
    assert any("huge.txt" in path for path, _ in result.skipped)
