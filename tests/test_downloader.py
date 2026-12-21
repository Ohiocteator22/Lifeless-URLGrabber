# tests/test_downloader.py
import pytest

yt_dlp = pytest.importorskip("yt_dlp", reason="yt-dlp not installed")

from urlgrab import downloader  # noqa: E402


def _fmt(height, ext="mp4", tbr=10.0, vcodec="avc1.640028",
          acodec="mp4a.40.2", fps=30, filesize=None, **extra):
    d = {
        "height": height,
        "ext": ext,
        "tbr": tbr,
        "vcodec": vcodec,
        "acodec": acodec,
        "fps": fps,
        "format_id": f"{height}p-{ext}",
        "filesize": filesize,
    }
    d.update(extra)
    return d


class TestPercentFromHook:
    def test_bytes(self):
        d = {"status": "downloading", "downloaded_bytes": 50,
             "total_bytes": 200}
        assert downloader.percent_from_hook(d) == 25.0

    def test_bytes_estimate(self):
        d = {"status": "downloading", "downloaded_bytes": 1,
             "total_bytes_estimate": 4}
        assert downloader.percent_from_hook(d) == 25.0

    def test_clamped(self):
        d = {"status": "downloading", "downloaded_bytes": 500,
             "total_bytes": 100}
        assert downloader.percent_from_hook(d) == 100.0

    def test_ansi_percent_str(self):
        # Regression: modern yt-dlp wraps _percent_str in ANSI codes
        d = {"status": "downloading",
             "_percent_str": "\x1b[0;94m 45.2%\x1b[0m"}
        assert downloader.percent_from_hook(d) == 45.2

    def test_plain_percent_str(self):
        d = {"status": "downloading", "_percent_str": "10%"}
        assert downloader.percent_from_hook(d) == 10.0

    def test_finished(self):
        assert downloader.percent_from_hook({"status": "finished"}) == 100.0

    def test_unknown(self):
        assert downloader.percent_from_hook({"status": "downloading"}) == 0.0


class TestFilterAndSort:
    def test_audio_only_skipped(self):
        fmts = [_fmt(1080), _fmt(720, vcodec="none")]
        out = downloader.filter_and_sort_formats(fmts)
        assert len(out) == 1 and out[0]["height"] == 1080

    def test_no_height_skipped(self):
        fmts = [_fmt(1080), _fmt(None)]
        out = downloader.filter_and_sort_formats(fmts)
        assert len(out) == 1

    def test_sorted_desc_and_dedup(self):
        fmts = [
            _fmt(720, tbr=5.0),
            _fmt(1080, tbr=8.0),
            _fmt(1080, tbr=9.0),   # same key, higher tbr wins
            _fmt(1080, tbr=2.0),
            _fmt(480, ext="webm"),
        ]
        out = downloader.filter_and_sort_formats(fmts)
        heights = [f["height"] for f in out]
        assert heights == [1080, 720, 480]
        assert out[0]["tbr"] == 9.0


class TestShortenCodecs:
    @pytest.mark.parametrize("raw,short", [
        ("avc1.640028", "h264"),
        ("h264", "h264"),
        ("hev1.1.6.L93.B0", "h265"),
        ("av01.0.08M.08", "av1"),
        ("vp09.00.10.08", "vp9"),
        ("vp8", "vp8"),
        ("none", "—"),
        (None, "—"),
    ])
    def test_vcodec(self, raw, short):
        assert downloader.shorten_vcodec(raw) == short

    @pytest.mark.parametrize("raw,short", [
        ("mp4a.40.2", "aac"),
        ("opus", "opus"),
        ("vorbis", "vorbis"),
        ("ac-3", "ac3"),
        ("none", "—"),
    ])
    def test_acodec(self, raw, short):
        assert downloader.shorten_acodec(raw) == short


class TestEstimateSize:
    def test_filesize(self):
        assert downloader.estimate_size(_fmt(1080, filesize=123)) == 123

    def test_from_tbr_and_duration(self):
        f = _fmt(1080, filesize=None, tbr=8000.0, duration=60)
        assert downloader.estimate_size(f) == int((8000 * 1000 / 8) * 60)

    def test_unknown(self):
        f = _fmt(1080, filesize=None, tbr=None, duration=None)
        assert downloader.estimate_size(f) is None


class TestSmartPick:
    def test_prefers_matching_profile(self):
        fmts = [_fmt(1080), _fmt(720, ext="webm")]
        profile = {"max_height": 720, "container": "mp4"}
        pick = downloader.pick_smart_format(fmts, profile)
        assert pick["height"] == 720

    def test_over_limit_penalized(self):
        fmts = [_fmt(2160), _fmt(1080)]
        profile = {"max_height": 1080}
        pick = downloader.pick_smart_format(fmts, profile)
        assert pick["height"] == 1080

    def test_hdr_bonus(self):
        hdr = _fmt(1080, dynamic_range="HDR10")
        sdr = _fmt(1080, dynamic_range="SDR")
        pick = downloader.pick_smart_format([hdr, sdr], {"prefer_hdr": True})
        assert pick.get("dynamic_range") == "HDR10"

    def test_empty(self):
        assert downloader.pick_smart_format([], None) is None

    def test_no_profile_returns_first(self):
        fmts = [_fmt(1080), _fmt(720)]
        assert downloader.pick_smart_format(fmts, None) is fmts[0]


class TestParseTimecode:
    @pytest.mark.parametrize("raw,expected", [
        ("00:01:30", 90),
        ("02:05", 125),
        ("45", 45),
        ("1:02:03", 3723),
    ])
    def test_valid(self, raw, expected):
        assert downloader.parse_timecode(raw) == expected

    @pytest.mark.parametrize("raw", ["", None, "abc", "1:2:3:4"])
    def test_invalid(self, raw):
        assert downloader.parse_timecode(raw) is None


class TestFormatSelector:
    def test_capped_at_height(self):
        sel = downloader.build_format_selector(720)
        assert "height<=720" in sel


class TestParseCustomArgs:
    def test_empty(self):
        assert downloader.parse_custom_args("") == ({}, None)

    def test_valid(self):
        opts, err = downloader.parse_custom_args("--quiet --force-overwrites")
        assert err is None
        assert isinstance(opts, dict)
        assert opts.get("quiet") is True
        assert opts.get("overwrites") is True

    def test_value_arg(self):
        opts, err = downloader.parse_custom_args("--socket-timeout 30")
        assert err is None
        assert opts.get("socket_timeout") == 30.0

    def test_invalid(self):
        opts, err = downloader.parse_custom_args("--no-such-flag-xyz")
        assert err is not None
