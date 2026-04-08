"""Manage Discord Rich Presence connection and updates."""

import time
from pypresence import Presence


class RStudioPresence:
    """Wraps pypresence to show RStudio activity on Discord."""

    def __init__(self, client_id: str):
        self.client_id = client_id
        self.rpc: Presence | None = None
        self.connected = False
        self.start_time: float | None = None

    def connect(self) -> bool:
        """Try to connect to Discord. Returns True on success."""
        try:
            # Always create a fresh Presence object — pypresence can't
            # reconnect on the same instance after close().
            self.rpc = Presence(self.client_id)
            self.rpc.connect()
            self.connected = True
            self.start_time = time.time()
            return True
        except Exception:
            self.connected = False
            self.rpc = None
            return False

    def disconnect(self):
        """Disconnect from Discord."""
        if self.connected and self.rpc:
            try:
                self.rpc.clear()
                self.rpc.close()
            except Exception:
                pass
        self.connected = False
        self.rpc = None
        self.start_time = None

    def update(self, *, file: str | None = None, project: str | None = None):
        """
        Push a presence update to Discord.

        Shows:
          - Line 1 (details):  "Editing <filename>" or "Idling"
          - Line 2 (state):    "Project: <name>" if available
          - Elapsed timer from when the session started
          - RStudio icon
        """
        if not self.connected or not self.rpc:
            return

        if file:
            details = f"Editing {file}"
        else:
            details = "Idling"

        state = f"in project: {project}" if project else None

        try:
            self.rpc.update(
                details=details,
                state=state,
                start=int(self.start_time),
                large_image="rlogo",
                large_text="RStudio",
            )
        except (BrokenPipeError, ConnectionError, OSError):
            # Discord was closed or pipe broke
            self.connected = False
            self.rpc = None
        except Exception:
            self.connected = False
            self.rpc = None

    def clear(self):
        """Clear the presence (RStudio closed)."""
        if self.connected and self.rpc:
            try:
                self.rpc.clear()
            except Exception:
                pass
