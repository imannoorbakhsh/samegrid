from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = Path(__file__).parents[1]
EXAMPLE = (ROOT / "examples" / "example.csv").read_bytes()


@pytest.fixture
def app():
    at = AppTest.from_file(str(ROOT / "src" / "samegrid" / "app.py"), default_timeout=60).run()
    assert not at.exception
    return at


def upload(app, data):
    app.file_uploader[0].upload("points.csv", data, "text/csv")
    app.run()
    assert not app.exception
    return app


def test_starts_empty(app):
    assert app.title[0].value == "samegrid"
    assert not app.metric and not app.error


def test_example_button(app):
    app.toggle[0].set_value(True).run()
    assert not app.exception and not app.error and not app.warning
    assert "differ more than chance" in app.subheader[0].value
    assert [m.label for m in app.metric] == ["p", "Lowest possible p", "Samples"]
    assert app.metric[2].value == "8 and 8"


def test_upload_gives_the_same_answer_as_the_example(app):
    upload(app, EXAMPLE)
    uploaded = [m.value for m in app.metric]
    other = AppTest.from_file(str(ROOT / "src" / "samegrid" / "app.py"), default_timeout=60).run()
    other.toggle[0].set_value(True).run()
    assert uploaded == [m.value for m in other.metric]


def test_too_few_samples_warns(app):
    lines = EXAMPLE.decode().splitlines()
    few = [line for line in lines[1:] if line.split(",")[2][-1] in "12"]
    upload(app, "\n".join([lines[0], *few]).encode())
    assert "Too few samples: 2 against 2" in app.warning[0].value
    assert "too few samples" in app.subheader[0].value


def test_design_and_equal_weight_are_on_the_page(app):
    upload(app, EXAMPLE)
    assert "Group A: 8 samples" in app.text[0].value and "No warnings." in app.text[0].value
    app.checkbox[0].set_value(True).run()
    assert not app.exception and app.metric[0].label == "p"


def test_outlines_have_one_plain_sentence(app):
    upload(app, EXAMPLE)
    assert any("Outlined areas differ more than chance" in m.value for m in app.markdown)
    lines = EXAMPLE.decode().splitlines()
    few = [line for line in lines[1:] if line.split(",")[2][-1] in "12"]
    upload(app, "\n".join([lines[0], *few]).encode())
    assert any("No area is outlined" in m.value for m in app.markdown)


def test_bad_file_shows_a_message_and_no_result(app):
    upload(app, b"a,b\n1,2\n")
    assert "Missing columns" in app.error[0].value and not app.metric


def test_nothing_uploaded_is_written(app, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    before = {p for p in ROOT.rglob("*") if ".git" not in p.parts and "data" not in p.parts
              and "__pycache__" not in p.parts}
    upload(app, EXAMPLE)
    after = {p for p in ROOT.rglob("*") if ".git" not in p.parts and "data" not in p.parts
             and "__pycache__" not in p.parts}
    assert app.metric and after == before and not list(tmp_path.iterdir())
