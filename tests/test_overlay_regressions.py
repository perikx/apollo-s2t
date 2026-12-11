"""Settings and overlay behavior with real Qt widgets on the offscreen platform."""
import os
import threading
import time

import pytest

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows desktop controls")

import apollo


@pytest.fixture(scope="module")
def shared(tmp_path_factory):
    import apollo_overlay
    import apollo_widgets
    patch = pytest.MonkeyPatch()
    patch.setenv("QT_QPA_PLATFORM", "offscreen")
    patch.setattr(apollo, "BASE_DIR", str(tmp_path_factory.mktemp("overlay")))
    patch.setattr(apollo_widgets.ModelCatalog, "start", lambda self, reload=False: None)
    app = apollo.App({"beep": False, "smoothing": {"api_key": "test-key"}})
    ui = apollo_overlay.FloatingUI(app, app.close)
    yield app, ui
    ui.close_dialog(); ui.detach_debug(); ui.timer.stop(); ui.tray.hide(); ui.orb.close()
    app.close()
    patch.undo()


@pytest.fixture
def app(shared):
    return shared[0]


@pytest.fixture
def ui(shared):
    return shared[1]


def events(seconds=0.3):
    from apollo_design import qt_app
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        qt_app().processEvents()
        time.sleep(0.01)


def test_dragged_position_is_saved(ui, app):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    left = Qt.MouseButton.LeftButton
    def mouse(kind, x, buttons):
        return QMouseEvent(kind, ui.orb.CENTER, QPointF(x, 300.5), buttons, left, Qt.KeyboardModifier.NoModifier)
    ui.x, ui.y = 400, 300
    ui.orb.mousePressEvent(mouse(QEvent.Type.MouseButtonPress, 500, left))
    ui.orb.mouseMoveEvent(mouse(QEvent.Type.MouseMove, 530.5, left))
    ui.orb.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease, 530.5, Qt.MouseButton.NoButton))
    assert ui.status != "Position konnte nicht gespeichert werden."
    assert (app.cfg["overlay"]["x"], app.cfg["overlay"]["y"]) == (round(ui.x), round(ui.y))
    assert type(app.cfg["overlay"]["x"]) is int


def test_profile_name_that_differs_only_in_case_is_a_duplicate(ui, app):
    ui.open_page("settings")
    app.save_profile("MyProj", "IMPORTANT CONTEXT")
    ui.profile.options = {p: p for p in app.available_profiles()}
    ui.new_profile.setText("myproj"); ui.create_profile()
    assert app.profile_text("MyProj") == "IMPORTANT CONTEXT\n"
    assert ui.result.objectName() == "error"


def test_failed_save_keeps_the_unsaved_profile_text(ui, app, monkeypatch):
    ui.open_page("settings")
    loaded = ui.profile_loaded
    other = next(name for name in ui.profile.options if name != loaded)
    ui.profile_text.setPlainText("UNSAVED"); ui.profile_text.document().setModified(True)
    def fail(name, text):
        raise OSError("disk full")
    monkeypatch.setattr(app, "save_profile", fail)
    ui.profile.pick(other)
    assert ui.profile_text.toPlainText() == "UNSAVED" and ui.profile_text.document().isModified()
    assert ui.profile.value == loaded == ui.profile_loaded


def test_newest_key_wins_over_a_slower_older_check(ui, app, monkeypatch):
    import apollo_overlay
    release = threading.Event()
    def check(key):
        if key == "older-key":
            release.wait(5)
        return ""
    monkeypatch.setattr(apollo_overlay, "check_key", check)
    ui.open_page("settings")
    ui.api_input.setText("older-key"); ui.save_api_key()
    ui.api_input.setText("newer-key"); ui.save_api_key()
    events()
    release.set()
    events()
    assert app.cfg["smoothing"]["api_key"] == "newer-key"


def test_typing_during_a_key_check_cancels_that_check(ui, app, monkeypatch):
    import apollo_overlay
    from PySide6.QtTest import QTest
    release = threading.Event()
    monkeypatch.setattr(apollo_overlay, "check_key", lambda key: (release.wait(5), "")[1])
    ui.open_page("settings")
    before = app.cfg["smoothing"]["api_key"]
    ui.api_input.setText("older-key"); ui.save_api_key()
    QTest.keyClicks(ui.api_input, "x")
    release.set()
    events()
    assert app.cfg["smoothing"]["api_key"] == before
    assert ui.api_input.text() == "older-keyx" and ui.api_button.isEnabled()


def test_key_check_that_crashes_frees_the_button(ui, monkeypatch):
    import apollo_overlay
    def broken(key):
        raise AttributeError("'list' object has no attribute 'get'")
    monkeypatch.setattr(apollo_overlay, "check_key", broken)
    ui.open_page("settings")
    ui.api_input.setText("some-key"); ui.save_api_key()
    events()
    assert ui.api_button.isEnabled()


def test_model_without_benchmarks_shows_no_placeholder_numbers(shared):
    import apollo_models
    from PySide6.QtWidgets import QListWidget
    from apollo_widgets import ModelPicker
    fake = type("Picker", (), {"stats": {}, "selection": None, "items": QListWidget()})()
    ModelPicker.add(fake, "cohere/transcribe-2", {"name": "Cohere", "price": ("audio", 1.5)}, {})
    tip = fake.items.item(0).toolTip()
    assert apollo_models.STT["cohere/transcribe-2"][1] is None
    assert "None" not in tip
