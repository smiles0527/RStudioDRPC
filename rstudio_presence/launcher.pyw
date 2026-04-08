"""
Windowless launcher for RStudio Discord Rich Presence.

Run with pythonw.exe (no console window) — this is what the scheduled task uses.
Logs to a file instead of stdout since there's no console.
"""

import logging
import os
import sys
import time

# Ensure the package directory is importable
_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_dir))

# Log next to this script
LOG_PATH = os.path.join(_dir, "rstudio_presence.log")

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

from rstudio_presence.detector import get_rstudio_info
from rstudio_presence.presence import RStudioPresence
from rstudio_presence.main import CLIENT_ID, POLL_INTERVAL


def run():
    if CLIENT_ID == "PASTE_YOUR_APPLICATION_ID_HERE":
        logging.error("CLIENT_ID not set — edit rstudio_presence/main.py first.")
        sys.exit(1)

    rp = RStudioPresence(CLIENT_ID)
    was_running = False
    logging.info("Started.")

    while True:
        try:
            info = get_rstudio_info()

            if info["running"]:
                if not was_running or not rp.connected:
                    logging.info("RStudio detected — connecting to Discord.")
                    if rp.connect():
                        logging.info("Connected.")
                    else:
                        logging.warning("Discord not available.")

                if rp.connected:
                    rp.update(file=info["file"], project=info["project"])

                was_running = True
            else:
                if was_running:
                    logging.info("RStudio closed — clearing presence.")
                    rp.clear()
                    was_running = False

        except Exception:
            logging.exception("Unexpected error (will retry).")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    run()
