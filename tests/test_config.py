# tests/test_config.py
import pytest

from urlgrab.config import (
    looks_like_url,
    parse_speed_limit,
    resolution_label,
    human_filesize,
)


class TestParseSpeedLimit:
    def test_megabytes(self):
        assert parse_speed_limit("5M") == 5 * 1024 * 1024

    def test_megabytes_mb_suffix(self):
        assert parse_speed_limit("5MB") == 5 * 1024 * 1024

    def test_kilobytes(self):
        assert parse_speed_limit("500K") == 500 * 1024

    def test_kilobytes_kb_suffix(self):
        # Regression: "500KB" used to return None
        assert parse_speed_limit("500KB") == 500 * 1024

    def test_gigabytes(self):
        assert parse_speed_limit("1.5G") == int(1.5 * 1024 ** 3)

    def test_gigabytes_gb_suffix(self):
        assert parse_speed_limit("1GB") == 1024 ** 3

    def test_raw_bytes(self):
        assert parse_speed_limit("1048576") == 1048576

    def test_case_insensitive(self):
        assert parse_speed_limit("5m") == 5 * 1024 * 1024

    def test_empty_is_none(self):
        assert parse_speed_limit("") is None
        assert parse_speed_limit(None) is None

    def test_invalid_is_none(self):
        assert parse_speed_limit("banana") is None
        assert parse_speed_limit("5X") is None


class TestLooksLikeUrl:
    def test_https(self):
        assert looks_like_url("https://example.com/watch?v=1")

    def test_http(self):
        assert looks_like_url("http://example.com/video")

    def test_not_url(self):
        assert not looks_like_url("hello world")
        assert not looks_like_url("ftp://example.com")
        assert not looks_like_url("https://a b.com")
        assert not looks_like_url("")
        assert not looks_like_url(None)
        assert not looks_like_url("short")


class TestResolutionLabel:
    def test_4k(self):
        assert resolution_label(2160) == "4K"
        assert resolution_label(3000) == "4K"

    def test_fhd(self):
        assert resolution_label(1080) == "FHD"

    def test_hd(self):
        assert resolution_label(720) == "HD"

    def test_low(self):
        assert resolution_label(144) == "LOW"


class TestHumanFilesize:
    def test_zero(self):
        assert human_filesize(0) == "—"
        assert human_filesize(None) == "—"

    def test_kb(self):
        assert "KB" in human_filesize(2048)

    def test_gb(self):
        assert "GB" in human_filesize(1024 ** 3)
