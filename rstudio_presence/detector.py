"""Detect RStudio process and extract current file/project from window title and session files."""

import ctypes
import ctypes.wintypes
import os
import psutil

# RStudio session data directory
_RSTUDIO_STATE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "RStudio")


def find_rstudio_pid() -> int | None:
    """Return the PID of the running RStudio process, or None."""
    rstudio_names = {"rstudio.exe", "rstudio-electron.exe"}
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info["name"]
            if name and name.lower() in rstudio_names:
                return proc.pid
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None


def _enumerate_windows():
    """Yield (hwnd, title) for every visible top-level window."""
    EnumWindows = ctypes.windll.user32.EnumWindows
    GetWindowTextW = ctypes.windll.user32.GetWindowTextW
    GetWindowTextLengthW = ctypes.windll.user32.GetWindowTextLengthW
    IsWindowVisible = ctypes.windll.user32.IsWindowVisible

    WNDENUMPROC = ctypes.WINFUNCTYPE(
        ctypes.wintypes.BOOL, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM
    )

    results = []

    def callback(hwnd, _lparam):
        if IsWindowVisible(hwnd):
            length = GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                GetWindowTextW(hwnd, buf, length + 1)
                results.append((hwnd, buf.value))
        return True

    EnumWindows(WNDENUMPROC(callback), 0)
    return results


def get_rstudio_window_title() -> str | None:
    """Return the window title of the RStudio window, or None."""
    for _hwnd, title in _enumerate_windows():
        if "rstudio" in title.lower():
            return title
    return None


def parse_window_title(title: str) -> dict:
    """
    Parse an RStudio window title into components.

    Typical formats:
        "script.R - MyProject - RStudio"
        "Untitled1 - MyProject - RStudio"
        "MyProject - RStudio"
        "RStudio"

    Returns dict with keys: file, project (either may be None).
    """
    parts = [p.strip() for p in title.split(" - ")]

    # Filter out the "RStudio" label itself
    parts = [p for p in parts if p.lower() != "rstudio"]

    if len(parts) >= 2:
        return {"file": parts[0], "project": parts[1]}
    elif len(parts) == 1:
        # Could be just a project name or just a file
        return {"file": None, "project": parts[0]}
    else:
        return {"file": None, "project": None}


def _get_cwd_folder(pid: int) -> str | None:
    """Return the name of the working directory for the given PID."""
    try:
        proc = psutil.Process(pid)
        cwd = proc.cwd()
        return os.path.basename(cwd)
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        return None


def _read_first_line(path: str) -> str | None:
    """Read and return the first non-empty line from a file, or None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line:
                    return line
    except OSError:
        pass
    return None


def _get_session_project() -> tuple[str | None, str | None]:
    """
    Read RStudio's session state to get the active project path and name.

    Returns (project_dir, project_name).
    """
    proj_file = _read_first_line(
        os.path.join(_RSTUDIO_STATE, "projects_settings", "last-project-path")
    )
    if not proj_file:
        return None, None
    # proj_file is like "C:/Users/.../MyProject/MyProject.Rproj"
    proj_dir = os.path.dirname(proj_file)
    proj_name = os.path.basename(proj_dir)
    return proj_dir, proj_name


def _get_session_active_file() -> str | None:
    """
    Read RStudio's most-recently-used file list and return the top entry's
    filename (basename only).
    """
    mru_path = os.path.join(_RSTUDIO_STATE, "monitored", "lists", "file_mru")
    full_path = _read_first_line(mru_path)
    if full_path:
        return os.path.basename(full_path)
    return None


def get_rstudio_info() -> dict:
    """
    Return a dict describing the current RStudio state:
        running: bool
        file: str | None
        project: str | None
    """
    pid = find_rstudio_pid()
    if pid is None:
        return {"running": False, "file": None, "project": None}

    # Try the window title first (works on older RStudio versions)
    title = get_rstudio_window_title()
    if title is not None:
        info = parse_window_title(title)
        if info["file"]:
            # Older RStudio with file in title — use it
            if not info["project"]:
                _, info["project"] = _get_session_project()
            info["running"] = True
            return info

    # Newer RStudio: read session state files instead
    _, project = _get_session_project()
    active_file = _get_session_active_file()

    return {"running": True, "file": active_file, "project": project}

    return info

    info = parse_window_title(title)
    info["running"] = True
    return info
