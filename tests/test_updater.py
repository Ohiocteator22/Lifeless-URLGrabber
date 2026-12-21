# tests/test_updater.py
import io
import json

from urlgrab import updater
from urlgrab.updater import _parse_version, check_for_update


class TestParseVersion:
    def test_plain(self):
        assert _parse_version("v1.2.3") == (1, 2, 3)

    def test_upper_v(self):
        assert _parse_version("V0.9.1") == (0, 9, 1)

    def test_suffix(self):
        # 1.1.9ES -> the "ES" suffix must not break the parse
        assert _parse_version("1.1.9ES") == (1, 1, 9)
        assert _parse_version("1.1.10FD") == (1, 1, 10)

    def test_numeric_ordering(self):
        assert _parse_version("1.1.10FD") > _parse_version("1.1.9ES")
        assert _parse_version("1.2.0") > _parse_version("1.1.10FD")

    def test_empty(self):
        assert _parse_version("") == (0,)
        assert _parse_version(None) == (0,)


class _FakeResponse(io.IOBase):
    def __init__(self, payload):
        self._payload = json.dumps(payload).encode()

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch_release(monkeypatch, payload):
    monkeypatch.setattr(
        updater.urllib.request, "urlopen",
        lambda req, timeout: _FakeResponse(payload),
    )


class TestCheckForUpdate:
    def test_update_available(self, monkeypatch):
        _patch_release(monkeypatch, {"tag_name": "v1.2.0",
                                     "html_url": "https://example.com/rel"})
        result = check_for_update(
            current_version="1.1.10FD",
            owner="x", repo="y",
        )
        assert result and result["has_update"]
        assert result["latest_tag"] == "v1.2.0"
        assert result["url"] == "https://example.com/rel"

    def test_no_update_when_current_is_newer(self, monkeypatch):
        _patch_release(monkeypatch, {"tag_name": "v1.1.9ES"})
        # running 1.1.10FD, latest release 1.1.9ES -> no prompt
        assert check_for_update("1.1.10FD", "x", "y") is None

    def test_same_version_no_update(self, monkeypatch):
        _patch_release(monkeypatch, {"tag_name": "v1.1.10FD"})
        assert check_for_update("1.1.10FD", "x", "y") is None

    def test_network_error_returns_none(self, monkeypatch):
        def boom(req, timeout):
            raise OSError("offline")

        monkeypatch.setattr(updater.urllib.request, "urlopen", boom)
        assert check_for_update("1.1.10FD", "x", "y") is None

    def test_missing_tag_returns_none(self, monkeypatch):
        _patch_release(monkeypatch, {"html_url": "https://example.com"})
        assert check_for_update("1.1.10FD", "x", "y") is None
