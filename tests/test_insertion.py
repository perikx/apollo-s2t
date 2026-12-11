import time
import apollo


def restore_timers(desktop):
    for timer in list(desktop.timers):
        timer.fire()


def test_instant_still_pastes(app, desktop):
    app.insert_text("new text", time.monotonic())
    assert desktop.sent == ["ctrl+v"]
    restore_timers(desktop)
    assert desktop.clip.text == "PREVIOUS"


def test_restore_waits_long_enough_for_slow_applications(app, desktop):
    app.insert_text("new text", time.monotonic())
    assert [timer.interval for timer in desktop.timers] == [1.5]


def test_paste_text_restores_previous_clipboard(desktop):
    apollo.paste_text("fresh", {})
    assert desktop.clip.text == "fresh"
    restore_timers(desktop)
    assert desktop.clip.text == "PREVIOUS"


def test_user_copy_is_not_overwritten_by_restore(desktop):
    apollo.paste_text("dictation", {})
    desktop.clip.copy("user copied this meanwhile")
    restore_timers(desktop)
    assert desktop.clip.text == "user copied this meanwhile"


def test_same_text_recopied_by_user_is_not_overwritten(desktop):
    apollo.paste_text("dictation", {})
    desktop.clip.copy("dictation")  # same text, different Windows clipboard sequence
    restore_timers(desktop)
    assert desktop.clip.text == "dictation"


def test_previous_dictations_restore_cannot_clobber_newer_copy(desktop):
    apollo.paste_text("old dictation", {})
    apollo._copy_owned("new dictation")
    restore_timers(desktop)
    assert desktop.clip.text == "new dictation"


def test_apollo_window_focus_copies_without_pasting(app, desktop):
    app.ui_windows.add("window-a")
    app.insert_text("saved words", time.monotonic())
    assert desktop.clip.text == "saved words"
    assert desktop.sent == []


def test_no_text_field_copies_and_plays_ready_beep(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    monkeypatch.setattr(apollo, "focused_is_editable", lambda: False)
    app.insert_text("words", time.monotonic())
    assert desktop.sent == [] and desktop.clip.text == "words"
    assert beeps == ["ready"]
    restore_timers(desktop)
    assert desktop.clip.text == "words"  # never restored: the user pastes it by hand


def test_unknown_target_pastes_keeps_text_and_beeps(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    monkeypatch.setattr(apollo, "focused_is_editable", lambda: None)
    app.insert_text("words", time.monotonic())
    assert desktop.sent == ["ctrl+v"] and beeps == ["ready"]
    restore_timers(desktop)
    assert desktop.clip.text == "words"


def test_text_field_paste_has_no_ready_beep(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    app.insert_text("words", time.monotonic())
    assert desktop.sent == ["ctrl+v"] and beeps == []


def test_skipped_paste_still_copies_and_beeps(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    monkeypatch.setattr(apollo, "_owns_clipboard", lambda token: False)  # another app took the clipboard
    app.insert_text("words", time.monotonic())
    assert desktop.sent == [] and desktop.clip.text == "words" and beeps == ["ready"]


def test_apollo_window_focus_plays_ready_beep(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    app.ui_windows.add("window-a")
    app.insert_text("words", time.monotonic())
    assert desktop.sent == [] and beeps == ["ready"]


def test_native_focus_checks_never_raise():
    assert apollo._uia_verdict() in (True, False, None)
    assert apollo.is_fullscreen(0) is False


def test_remote_desktop_gets_paste_and_keeps_text_without_beep(app, desktop, monkeypatch):
    beeps = []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    monkeypatch.setattr(apollo, "remote_desktop_in_front", lambda: True)
    monkeypatch.setattr(apollo, "focused_is_editable", lambda: False)  # UIA sees only the RDP window
    app.insert_text("remote words", time.monotonic())
    assert desktop.sent == ["ctrl+v"] and beeps == []
    restore_timers(desktop)
    assert desktop.clip.text == "remote words"  # Remote Desktop may fetch the clipboard late


def test_two_quick_pastes_restore_the_clipboard_from_before_the_first(desktop):
    desktop.clip.text = "USER"
    assert apollo.paste_text("ONE", {"restore_clipboard": True})
    assert apollo.paste_text("TWO", {"restore_clipboard": True})
    for timer in desktop.timers:
        timer.fire()
    assert desktop.clip.text == "USER"


def test_copy_by_another_app_during_the_paste_wait_is_kept(app, desktop, monkeypatch):
    beeps, notices = [], []
    monkeypatch.setattr(apollo, "beep", lambda kind, enabled: beeps.append(kind))
    monkeypatch.setattr(app, "notify", notices.append)
    monkeypatch.setattr(apollo.time, "sleep", lambda seconds: desktop.clip.copy("USER COPY"))
    app.insert_text("words", time.monotonic())
    assert desktop.sent == [] and desktop.clip.text == "USER COPY"
    assert beeps == ["error"] and notices == ["Another app changed the clipboard. Your text is in Recovery."]
