import threading

import pytest

from app.config import Settings, get_settings


def test_settings_is_singleton():
    assert Settings() is Settings()
    assert get_settings() is Settings()


def test_singleton_is_thread_safe():
    Settings.reset()
    instances = []

    def create():
        instances.append(Settings())

    threads = [threading.Thread(target=create) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len({id(instance) for instance in instances}) == 1


def test_reset_rereads_environment(monkeypatch):
    original = get_settings()
    try:
        monkeypatch.setenv("PATTERNSENSE_PASS_THRESHOLD", "0.5")
        Settings.reset()
        assert get_settings().pass_threshold == 0.5
        assert get_settings() is not original
    finally:
        monkeypatch.delenv("PATTERNSENSE_PASS_THRESHOLD")
        Settings.reset()


def test_invalid_threshold_is_rejected(monkeypatch):
    monkeypatch.setenv("PATTERNSENSE_PASS_THRESHOLD", "1.5")
    Settings.reset()
    try:
        with pytest.raises(ValueError):
            Settings()
    finally:
        monkeypatch.delenv("PATTERNSENSE_PASS_THRESHOLD")
        Settings.reset()
