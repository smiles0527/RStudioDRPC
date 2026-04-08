"""Tests for rstudio_presence."""

import sys
import os
import time
from unittest.mock import MagicMock, patch

import pytest

# Ensure the parent of this folder is on sys.path so "rstudio_presence" is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rstudio_presence.detector import parse_window_title, find_rstudio_pid, get_rstudio_info, _get_cwd_folder
from rstudio_presence.presence import RStudioPresence


# ── parse_window_title ──────────────────────────────────────────

class TestParseWindowTitle:
    def test_file_project_rstudio(self):
        result = parse_window_title("script.R - MyProject - RStudio")
        assert result == {"file": "script.R", "project": "MyProject"}

    def test_project_rstudio(self):
        result = parse_window_title("MyProject - RStudio")
        assert result == {"file": None, "project": "MyProject"}

    def test_rstudio_only(self):
        result = parse_window_title("RStudio")
        assert result == {"file": None, "project": None}

    def test_untitled_file(self):
        result = parse_window_title("Untitled1 - SomeProject - RStudio")
        assert result == {"file": "Untitled1", "project": "SomeProject"}

    def test_rmd_file(self):
        result = parse_window_title("report.Rmd - Analysis - RStudio")
        assert result == {"file": "report.Rmd", "project": "Analysis"}

    def test_quarto_file(self):
        result = parse_window_title("doc.qmd - QuartoProject - RStudio")
        assert result == {"file": "doc.qmd", "project": "QuartoProject"}

    def test_extra_dashes_in_project_name(self):
        result = parse_window_title("main.R - my-cool-project - RStudio")
        assert result == {"file": "main.R", "project": "my-cool-project"}

    def test_case_insensitive_rstudio_label(self):
        result = parse_window_title("file.R - Proj - rstudio")
        assert result == {"file": "file.R", "project": "Proj"}


# ── find_rstudio_pid ────────────────────────────────────────────

class TestFindRStudioPid:
    @patch("rstudio_presence.detector.psutil.process_iter")
    def test_finds_rstudio(self, mock_iter):
        proc = MagicMock()
        proc.info = {"name": "rstudio.exe"}
        proc.pid = 1234
        mock_iter.return_value = [proc]
        assert find_rstudio_pid() == 1234

    @patch("rstudio_presence.detector.psutil.process_iter")
    def test_finds_rstudio_electron(self, mock_iter):
        proc = MagicMock()
        proc.info = {"name": "rstudio-electron.exe"}
        proc.pid = 5678
        mock_iter.return_value = [proc]
        assert find_rstudio_pid() == 5678

    @patch("rstudio_presence.detector.psutil.process_iter")
    def test_not_running(self, mock_iter):
        proc = MagicMock()
        proc.info = {"name": "chrome.exe"}
        mock_iter.return_value = [proc]
        assert find_rstudio_pid() is None

    @patch("rstudio_presence.detector.psutil.process_iter")
    def test_case_insensitive(self, mock_iter):
        proc = MagicMock()
        proc.info = {"name": "RStudio.exe"}
        proc.pid = 999
        mock_iter.return_value = [proc]
        assert find_rstudio_pid() == 999

    @patch("rstudio_presence.detector.psutil.process_iter")
    def test_none_name_skipped(self, mock_iter):
        proc = MagicMock()
        proc.info = {"name": None}
        mock_iter.return_value = [proc]
        assert find_rstudio_pid() is None


# ── _get_cwd_folder ────────────────────────────────────────────

class TestGetCwdFolder:
    @patch("rstudio_presence.detector.psutil.Process")
    def test_returns_folder_name(self, mock_process_cls):
        mock_proc = MagicMock()
        mock_proc.cwd.return_value = "C:\\Users\\user\\Projects\\MyProject"
        mock_process_cls.return_value = mock_proc
        assert _get_cwd_folder(123) == "MyProject"

    @patch("rstudio_presence.detector.psutil.Process")
    def test_access_denied(self, mock_process_cls):
        import psutil
        mock_process_cls.side_effect = psutil.AccessDenied(123)
        assert _get_cwd_folder(123) is None


# ── get_rstudio_info integration ────────────────────────────────

class TestGetRstudioInfo:
    @patch("rstudio_presence.detector.get_rstudio_window_title")
    @patch("rstudio_presence.detector.find_rstudio_pid")
    def test_not_running(self, mock_pid, mock_title):
        mock_pid.return_value = None
        result = get_rstudio_info()
        assert result == {"running": False, "file": None, "project": None}

    @patch("rstudio_presence.detector._get_cwd_folder")
    @patch("rstudio_presence.detector.get_rstudio_window_title")
    @patch("rstudio_presence.detector.find_rstudio_pid")
    def test_running_with_title(self, mock_pid, mock_title, mock_cwd):
        mock_pid.return_value = 100
        mock_title.return_value = "analysis.R - Stats - RStudio"
        result = get_rstudio_info()
        assert result["running"] is True
        assert result["file"] == "analysis.R"
        assert result["project"] == "Stats"

    @patch("rstudio_presence.detector._get_cwd_folder")
    @patch("rstudio_presence.detector.get_rstudio_window_title")
    @patch("rstudio_presence.detector.find_rstudio_pid")
    def test_running_no_title_falls_back_to_cwd(self, mock_pid, mock_title, mock_cwd):
        mock_pid.return_value = 100
        mock_title.return_value = None
        mock_cwd.return_value = "FallbackProject"
        result = get_rstudio_info()
        assert result == {"running": True, "file": None, "project": "FallbackProject"}

    @patch("rstudio_presence.detector._get_cwd_folder")
    @patch("rstudio_presence.detector.get_rstudio_window_title")
    @patch("rstudio_presence.detector.find_rstudio_pid")
    def test_running_title_no_project_falls_back_to_cwd(self, mock_pid, mock_title, mock_cwd):
        mock_pid.return_value = 100
        mock_title.return_value = "RStudio"
        mock_cwd.return_value = "CwdProject"
        result = get_rstudio_info()
        assert result["running"] is True
        assert result["project"] == "CwdProject"


# ── RStudioPresence ────────────────────────────────────────────

class TestRStudioPresence:
    def test_init(self):
        rp = RStudioPresence("123456")
        assert rp.client_id == "123456"
        assert rp.connected is False
        assert rp.rpc is None

    @patch("rstudio_presence.presence.Presence")
    def test_connect_success(self, mock_presence_cls):
        mock_rpc = MagicMock()
        mock_presence_cls.return_value = mock_rpc
        rp = RStudioPresence("123456")
        assert rp.connect() is True
        assert rp.connected is True
        assert rp.start_time is not None
        mock_rpc.connect.assert_called_once()

    @patch("rstudio_presence.presence.Presence")
    def test_connect_failure(self, mock_presence_cls):
        mock_presence_cls.return_value.connect.side_effect = ConnectionError("no discord")
        rp = RStudioPresence("123456")
        assert rp.connect() is False
        assert rp.connected is False

    @patch("rstudio_presence.presence.Presence")
    def test_update_with_file_and_project(self, mock_presence_cls):
        mock_rpc = MagicMock()
        mock_presence_cls.return_value = mock_rpc
        rp = RStudioPresence("123456")
        rp.connect()
        rp.update(file="script.R", project="MyProject")
        mock_rpc.update.assert_called_once()
        call_kwargs = mock_rpc.update.call_args[1]
        assert call_kwargs["details"] == "Editing script.R"
        assert call_kwargs["state"] == "in project: MyProject"
        assert call_kwargs["large_image"] == "rstudio"
        assert call_kwargs["large_text"] == "RStudio"
        assert "start" in call_kwargs

    @patch("rstudio_presence.presence.Presence")
    def test_update_idling(self, mock_presence_cls):
        mock_rpc = MagicMock()
        mock_presence_cls.return_value = mock_rpc
        rp = RStudioPresence("123456")
        rp.connect()
        rp.update(file=None, project=None)
        call_kwargs = mock_rpc.update.call_args[1]
        assert call_kwargs["details"] == "Idling"
        assert call_kwargs["state"] is None

    @patch("rstudio_presence.presence.Presence")
    def test_update_broken_pipe_marks_disconnected(self, mock_presence_cls):
        mock_rpc = MagicMock()
        mock_rpc.update.side_effect = BrokenPipeError()
        mock_presence_cls.return_value = mock_rpc
        rp = RStudioPresence("123456")
        rp.connect()
        rp.update(file="x.R")
        assert rp.connected is False
        assert rp.rpc is None

    @patch("rstudio_presence.presence.Presence")
    def test_disconnect(self, mock_presence_cls):
        mock_rpc = MagicMock()
        mock_presence_cls.return_value = mock_rpc
        rp = RStudioPresence("123456")
        rp.connect()
        rp.disconnect()
        assert rp.connected is False
        assert rp.rpc is None
        mock_rpc.clear.assert_called_once()
        mock_rpc.close.assert_called_once()

    def test_update_when_not_connected_is_noop(self):
        rp = RStudioPresence("123456")
        rp.update(file="test.R")  # should not raise

    @patch("rstudio_presence.presence.Presence")
    def test_reconnect_creates_fresh_presence(self, mock_presence_cls):
        rp = RStudioPresence("123456")
        rp.connect()
        rp.disconnect()
        rp.connect()
        assert mock_presence_cls.call_count == 2
