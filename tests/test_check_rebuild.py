import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from check_rebuild import differences  # noqa: E402


def test_changed_and_missing_files_are_found(tmp_path):
    new, old = tmp_path / "new", tmp_path / "old"
    for folder, texts in ((new, {"a": "0.041", "b": "0.041", "c": "1"}),
                          (old, {"a": "0.041", "b": "0.042"})):
        folder.mkdir()
        for name, text in texts.items():
            (folder / name).write_text(text)
    assert differences([new / n for n in "abc"], old) == ["b", "c"]
