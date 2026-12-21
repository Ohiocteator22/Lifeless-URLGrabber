# tests/test_queue.py
import json

import pytest

yt_dlp = pytest.importorskip("yt_dlp", reason="yt-dlp not installed")

from urlgrab import queue as queue_mod  # noqa: E402
from urlgrab.queue import (  # noqa: E402
    QueueManager,
    DownloadCancelled,
    STATUS_PENDING,
    STATUS_DOWNLOADING,
    STATUS_DONE,
    STATUS_ERROR,
    STATUS_CANCELLED,
)


def make_manager(**kwargs):
    return QueueManager(**kwargs)


class TestAddAndClaim:
    def test_add(self):
        qm = make_manager()
        qm.add("https://example.com/v1", height=1080)
        assert len(qm.items) == 1
        assert qm.items[0]["status"] == STATUS_PENDING

    def test_claim_priority_then_age(self):
        qm = make_manager()
        a = qm.add("https://example.com/a")
        b = qm.add("https://example.com/b")
        qm.update_item(b, {"priority": 5})
        claimed = qm._claim_next_pending()
        assert claimed["id"] == b  # higher priority first
        assert claimed["status"] == STATUS_DOWNLOADING
        claimed2 = qm._claim_next_pending()
        assert claimed2["id"] == a

    def test_claim_skips_paused(self):
        qm = make_manager()
        qm.add("https://example.com/a")
        qm.pause_item(qm.items[0]["id"])
        assert qm._claim_next_pending() is None

    def test_claim_marks_downloading(self):
        qm = make_manager()
        qm.add("https://example.com/a")
        item = qm._claim_next_pending()
        assert item["status"] == STATUS_DOWNLOADING


class TestCancel:
    def test_cancel_pending(self):
        qm = make_manager()
        qm.add("https://example.com/a")
        item = qm.items[0]
        qm.cancel_item(item["id"])
        assert item["status"] == STATUS_CANCELLED

    def test_cancel_downloading_via_hook(self, monkeypatch):
        """The cancel flag must abort an in-flight download."""
        qm = make_manager()
        qm.add("https://example.com/a", height=1080)
        item = qm.items[0]
        item["status"] = STATUS_DOWNLOADING

        captured = {}

        def fake_download(url, opts):
            hook = opts["progress_hooks"][0]
            captured["hook"] = hook
            captured["item"] = item
            # Simulate some progress, then the user hits Cancel
            hook({"status": "downloading", "downloaded_bytes": 50,
                  "total_bytes": 100})
            item["_cancel"] = True
            hook({"status": "downloading", "downloaded_bytes": 60,
                  "total_bytes": 100})  # should raise DownloadCancelled
            item["status"] = STATUS_DONE  # must never be reached

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})

        assert item["status"] == STATUS_CANCELLED
        assert item["_cancel"] is False
        assert item["progress"] == 0.0

    def test_retry_after_cancel(self):
        qm = make_manager()
        qm.add("https://example.com/a")
        item = qm.items[0]
        qm.cancel_item(item["id"])
        qm.retry_item(item["id"])
        assert item["status"] == STATUS_PENDING


class TestProgressAndDone:
    def test_done_records_progress(self, monkeypatch):
        updates = []
        qm = make_manager(on_update=lambda: updates.append(1))
        qm.add("https://example.com/a", height=1080)
        item = qm.items[0]

        def fake_download(url, opts):
            hook = opts["progress_hooks"][0]
            hook({"status": "downloading", "downloaded_bytes": 25,
                  "total_bytes": 100})
            hook({"status": "finished"})

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})
        assert item["status"] == STATUS_DONE
        assert item["progress"] == 100.0

    def test_ansi_progress_does_not_stick_at_zero(self, monkeypatch):
        qm = make_manager()
        qm.add("https://example.com/a", height=1080)
        item = qm.items[0]
        seen = {}

        def fake_download(url, opts):
            hook = opts["progress_hooks"][0]
            hook({"status": "downloading",
                  "_percent_str": "\x1b[0;94m 42.0%\x1b[0m"})
            seen["progress"] = item["progress"]

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})
        assert seen["progress"] == pytest.approx(42.0)


class TestErrorHandling:
    def test_retry_then_error(self, monkeypatch):
        qm = make_manager()
        qm.add("https://example.com/a", height=1080, retries_left=1)
        item = qm.items[0]

        def fake_download(url, opts):
            raise RuntimeError("network down")

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})
        assert item["status"] == STATUS_PENDING  # first failure -> retry
        qm._process(item, {}, "/tmp", 1080, {})
        assert item["status"] == STATUS_ERROR    # no retries left

    def test_pause_on_error(self, monkeypatch):
        qm = make_manager()
        qm.add("https://example.com/a", height=1080, retries_left=0)
        item = qm.items[0]
        qm.pause_on_error = True

        def fake_download(url, opts):
            raise RuntimeError("wifi dropped")

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})
        assert item["status"] == STATUS_ERROR
        assert qm.is_paused()

    def test_no_pause_by_default(self, monkeypatch):
        qm = make_manager()
        qm.add("https://example.com/a", height=1080, retries_left=0)
        item = qm.items[0]
        assert qm.pause_on_error is False

        def fake_download(url, opts):
            raise RuntimeError("boom")

        monkeypatch.setattr(queue_mod.downloader, "download", fake_download)
        qm._process(item, {}, "/tmp", 1080, {})
        assert item["status"] == STATUS_ERROR
        assert not qm.is_paused()


class TestImportExport:
    def test_roundtrip(self, tmp_path):
        qm = make_manager()
        qm.add("https://example.com/a", title="A", height=720, priority=3)
        qm.add("https://example.com/b", title="B")
        path = tmp_path / "queue.json"

        assert qm.export_to(str(path)) is True
        data = json.loads(path.read_text())
        assert len(data) == 2
        assert "_cancel" not in data[0]
        assert "progress" not in data[0]

        qm2 = make_manager()
        assert qm2.import_from(str(path), merge=False) is True
        assert len(qm2.items) == 2
        assert qm2.items[0]["priority"] == 3
        assert qm2.items[0]["status"] == STATUS_PENDING

    def test_import_rejects_junk(self, tmp_path):
        path = tmp_path / "junk.json"
        path.write_text('{"not": "a list"}')
        qm = make_manager()
        assert qm.import_from(str(path)) is False


class TestLifecycle:
    def test_clear_done_keeps_active(self):
        qm = make_manager()
        qm.add("https://example.com/a")
        qm.add("https://example.com/b")
        qm.items[0]["status"] = STATUS_DONE
        qm.items[1]["status"] = STATUS_PENDING
        qm.clear_done()
        assert len(qm.items) == 1
        assert qm.items[0]["url"] == "https://example.com/b"

    def test_remove(self):
        qm = make_manager()
        item_id = qm.add("https://example.com/a")
        qm.remove(item_id)
        assert qm.items == []

    def test_global_pause(self):
        qm = make_manager()
        qm.pause_all()
        assert qm.is_paused()
        qm.resume_all()
        assert not qm.is_paused()
