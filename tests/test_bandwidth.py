# tests/test_bandwidth.py
import datetime

from urlgrab import bandwidth
from urlgrab.bandwidth import (
    get_effective_limit,
    is_night_time,
    preflight_check,
)


class TestNightTime:
    def test_simple_window(self, monkeypatch):
        fake = datetime.datetime(2026, 11, 12, 12, 0, 0)  # noon

        class FakeDT(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return fake

        monkeypatch.setattr(bandwidth.datetime, "datetime", FakeDT)
        assert is_night_time("10:00", "18:00") is True
        assert is_night_time("13:00", "14:00") is False
        # noon is outside a 22:00 -> 06:00 window
        assert is_night_time("22:00", "06:00") is False

    def test_over_midnight(self, monkeypatch):
        import itertools
        hours = itertools.cycle((23, 3, 9))
        expected = itertools.cycle((True, True, False))

        def make_fake(hour):
            fake = datetime.datetime(2026, 11, 12, hour, 0, 0)

            class FakeDT(datetime.datetime):
                @classmethod
                def now(cls, tz=None):
                    return fake

            return FakeDT

        for _ in range(3):
            monkeypatch.setattr(bandwidth.datetime, "datetime",
                                make_fake(next(hours)))
            assert is_night_time("22:00", "06:00") is next(expected)

    def test_invalid_strings(self):
        assert is_night_time("not-a-time", "08:00") is False


class TestEffectiveLimit:
    def test_no_limit(self):
        assert get_effective_limit({"speed_limit": ""}) is None

    def test_limit(self):
        limit = get_effective_limit({"speed_limit": "5M"})
        assert limit == 5 * 1024 * 1024

    def test_queue_excluded(self):
        settings = {
            "speed_limit": "5M",
            "bandwidth_apply_to_queue": False,
        }
        assert get_effective_limit(settings, for_queue=True) is None
        assert get_effective_limit(settings, for_queue=False) == 5 * 1024 * 1024

    def test_night_mode_unlimited(self, monkeypatch):
        settings = {
            "speed_limit": "5M",
            "bandwidth_night_mode": True,
            "bandwidth_night_start": "00:00",
            "bandwidth_night_end": "23:59",
        }
        # whole day is "night" -> unlimited
        assert get_effective_limit(settings) is None


class TestPreflight:
    def test_no_wifi_only(self):
        ok, reason = preflight_check({"bandwidth_wifi_only": False})
        assert ok and reason == ""

    def test_wifi_only_offline(self, monkeypatch):
        monkeypatch.setattr(bandwidth, "is_wifi_connected", lambda: False)
        ok, reason = preflight_check({"bandwidth_wifi_only": True})
        assert not ok
        assert "Wi-Fi" in reason

    def test_wifi_only_connected(self, monkeypatch):
        monkeypatch.setattr(bandwidth, "is_wifi_connected", lambda: True)
        ok, _ = preflight_check({"bandwidth_wifi_only": True})
        assert ok

    def test_wifi_status_unknown_allows(self, monkeypatch):
        monkeypatch.setattr(bandwidth, "is_wifi_connected", lambda: None)
        ok, _ = preflight_check({"bandwidth_wifi_only": True})
        assert ok
