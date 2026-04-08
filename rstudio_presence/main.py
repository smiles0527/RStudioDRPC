"""RStudio Discord Rich Presence — main loop."""

import time
import sys

from .detector import get_rstudio_info
from .presence import RStudioPresence

# ── CONFIGURATION ────────────────────────────────────────────────
# Replace this with your own Discord Application ID.
# Create one at https://discord.com/developers/applications
CLIENT_ID = "1491529276217102388"

# How often to poll RStudio / update Discord (seconds).
POLL_INTERVAL = 15
# ─────────────────────────────────────────────────────────────────


def main():
    if CLIENT_ID == "PASTE_YOUR_APPLICATION_ID_HERE":
        print("ERROR: You need to set your Discord Application ID in main.py")
        print("       See README for setup instructions.")
        sys.exit(1)

    rp = RStudioPresence(CLIENT_ID)
    was_running = False

    print("RStudio Discord Rich Presence")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            info = get_rstudio_info()

            if info["running"]:
                # RStudio just started → connect to Discord
                if not was_running or not rp.connected:
                    print("RStudio detected — connecting to Discord...")
                    if rp.connect():
                        print("Connected!")
                    else:
                        print("Could not connect to Discord (is it running?)")

                if rp.connected:
                    rp.update(file=info["file"], project=info["project"])
                    status = info["file"] or "Idling"
                    print(f"  → {status}", end="\r")

                was_running = True
            else:
                if was_running:
                    print("\nRStudio closed — clearing presence.")
                    rp.clear()
                    was_running = False

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("\nShutting down...")
        rp.disconnect()


if __name__ == "__main__":
    main()
