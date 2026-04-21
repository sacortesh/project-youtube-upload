"""Tests for yt_upload.batch — directory scanner, rate limiter, and orchestrator."""

import logging
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from yt_upload.batch import BatchResult, RateLimiter, batch_upload, scan_directory
from yt_upload.config import Config


def _touch(dir_path: Path, name: str) -> Path:
    p = dir_path / name
    p.write_bytes(b"")
    return p


class TestScanDirectory:
    def test_matched_pairs_sorted(self, tmp_path):
        _touch(tmp_path, "02 - Level.mp4")
        _touch(tmp_path, "02 - Level_youtube.md")
        _touch(tmp_path, "01 - Title.mp4")
        _touch(tmp_path, "01 - Title_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 2
        assert pairs[0][0].name == "01 - Title.mp4"
        assert pairs[0][1].name == "01 - Title_youtube.md"
        assert pairs[1][0].name == "02 - Level.mp4"
        assert pairs[1][1].name == "02 - Level_youtube.md"

    def test_exact_stem_match(self, tmp_path):
        _touch(tmp_path, "video.mp4")
        _touch(tmp_path, "video.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "video.md"

    def test_youtube_suffix_match(self, tmp_path):
        _touch(tmp_path, "clip.mp4")
        _touch(tmp_path, "clip_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "clip_youtube.md"

    def test_exact_match_preferred_over_youtube_suffix(self, tmp_path):
        _touch(tmp_path, "vid.mp4")
        _touch(tmp_path, "vid.md")
        _touch(tmp_path, "vid_youtube.md")

        pairs = scan_directory(tmp_path)
        assert len(pairs) == 1
        assert pairs[0][1].name == "vid.md"

    def test_orphan_mp4_warns(self, tmp_path, caplog):
        _touch(tmp_path, "orphan.mp4")

        with caplog.at_level(logging.WARNING):
            pairs = scan_directory(tmp_path)

        assert len(pairs) == 0
        assert "orphan.mp4" in caplog.text

    def test_orphan_md_warns(self, tmp_path, caplog):
        _touch(tmp_path, "notes_youtube.md")

        with caplog.at_level(logging.WARNING):
            pairs = scan_directory(tmp_path)

        assert len(pairs) == 0
        assert "notes_youtube.md" in caplog.text

    def test_empty_directory(self, tmp_path):
        pairs = scan_directory(tmp_path)
        assert pairs == []


class TestRateLimiter:
    def test_first_call_does_not_sleep(self):
        rl = RateLimiter(interval=60.0)
        with patch("yt_upload.batch.time.sleep") as mock_sleep:
            rl.wait()
        mock_sleep.assert_not_called()

    def test_immediate_second_call_sleeps_full_interval(self):
        rl = RateLimiter(interval=10.0)
        # Simulate: first call at t=100, second call at t=100 (no time elapsed)
        times = [100.0, 100.0, 100.0, 100.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()  # first call — sets _last_time=100
                rl.wait()  # second call — elapsed=0, sleeps 10
        mock_sleep.assert_called_once_with(10.0)

    def test_partial_elapsed_sleeps_remainder(self):
        rl = RateLimiter(interval=60.0)
        # wait1: now=0, _last_time=0; wait2: now=45, elapsed=45, sleep(15)
        times = [0.0, 0.0, 45.0, 60.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()
                rl.wait()
        mock_sleep.assert_called_once_with(15.0)

    def test_no_sleep_when_interval_elapsed(self):
        rl = RateLimiter(interval=60.0)
        # wait1: now=0, _last_time=0; wait2: now=61, elapsed=61, no sleep
        times = [0.0, 0.0, 61.0, 61.0]
        with patch("yt_upload.batch.time.monotonic", side_effect=times):
            with patch("yt_upload.batch.time.sleep") as mock_sleep:
                rl.wait()
                rl.wait()
        mock_sleep.assert_not_called()


def _make_md(dir_path: Path, name: str, title: str = "Test Title") -> Path:
    """Create a minimal valid metadata .md file."""
    p = dir_path / name
    p.write_text(f"---\ntitle: \"{title}\"\n---\n")
    return p


def _make_mp4(dir_path: Path, name: str) -> Path:
    p = dir_path / name
    p.write_bytes(b"\x00" * 100)
    return p


class TestBatchUpload:
    def _make_pairs(self, tmp_path, count=3):
        pairs = []
        for i in range(1, count + 1):
            mp4 = _make_mp4(tmp_path, f"video{i}.mp4")
            md = _make_md(tmp_path, f"video{i}.md", title=f"Video {i}")
            pairs.append((mp4, md))
        return pairs

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_all_succeed(self, _mono, _sleep, tmp_path):
        pairs = self._make_pairs(tmp_path, count=3)
        client = MagicMock()
        # Mock upload_video to return video IDs
        with patch("yt_upload.batch.upload_video") as mock_upload:
            mock_upload.side_effect = ["id1", "id2", "id3"]
            result = batch_upload(client, pairs, Config(rate_limit_seconds=0))

        assert len(result.successes) == 3
        assert len(result.failures) == 0
        assert result.successes[0].video_id == "id1"
        assert result.successes[2].url == "https://youtu.be/id3"

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_mixed_success_and_failure(self, _mono, _sleep, tmp_path):
        pairs = self._make_pairs(tmp_path, count=3)
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            mock_upload.side_effect = ["id1", RuntimeError("API down"), "id3"]
            result = batch_upload(client, pairs, Config(rate_limit_seconds=0))

        assert len(result.successes) == 2
        assert len(result.failures) == 1
        assert result.failures[0].filename == "video2.mp4"
        assert "API down" in result.failures[0].error

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_validation_failure_skips_upload(self, _mono, _sleep, tmp_path):
        mp4 = _make_mp4(tmp_path, "bad.mp4")
        # Title exceeds 100 chars
        md = _make_md(tmp_path, "bad.md", title="X" * 101)
        pairs = [(mp4, md)]
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            result = batch_upload(client, pairs, Config(rate_limit_seconds=0))

        mock_upload.assert_not_called()
        assert len(result.failures) == 1
        assert "Validation failed" in result.failures[0].error

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_parse_error_skips_upload(self, _mono, _sleep, tmp_path):
        mp4 = _make_mp4(tmp_path, "bad.mp4")
        md = tmp_path / "bad.md"
        md.write_text("---\n---\n")  # no title
        pairs = [(mp4, md)]
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            result = batch_upload(client, pairs, Config(rate_limit_seconds=0))

        mock_upload.assert_not_called()
        assert len(result.failures) == 1
        assert "Metadata parse error" in result.failures[0].error

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_empty_pairs(self, _mono, _sleep):
        client = MagicMock()
        result = batch_upload(client, [], Config(rate_limit_seconds=0))
        assert len(result.successes) == 0
        assert len(result.failures) == 0

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_summary_includes_urls_for_successes(self, _mono, _sleep, tmp_path, capsys):
        pairs = self._make_pairs(tmp_path, count=2)
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            mock_upload.side_effect = ["abc123", "def456"]
            batch_upload(client, pairs, Config(rate_limit_seconds=0))

        stderr = capsys.readouterr().err
        assert "https://youtu.be/abc123" in stderr
        assert "https://youtu.be/def456" in stderr
        assert "Successful uploads:" in stderr

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_summary_includes_error_details_for_failures(self, _mono, _sleep, tmp_path, capsys):
        pairs = self._make_pairs(tmp_path, count=2)
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            mock_upload.side_effect = [RuntimeError("quota exceeded"), "ok1"]
            batch_upload(client, pairs, Config(rate_limit_seconds=0))

        stderr = capsys.readouterr().err
        assert "Failed uploads:" in stderr
        assert "FAILED: video1.mp4 — quota exceeded" in stderr

    @patch("yt_upload.batch.time.sleep")
    @patch("yt_upload.batch.time.monotonic", side_effect=[float(i * 100) for i in range(20)])
    def test_stdout_contains_video_urls(self, _mono, _sleep, tmp_path, capsys):
        pairs = self._make_pairs(tmp_path, count=2)
        client = MagicMock()
        with patch("yt_upload.batch.upload_video") as mock_upload:
            mock_upload.side_effect = ["abc123", "def456"]
            batch_upload(client, pairs, Config(rate_limit_seconds=0))

        stdout = capsys.readouterr().out
        lines = stdout.strip().split("\n")
        assert lines == ["https://youtu.be/abc123", "https://youtu.be/def456"]
