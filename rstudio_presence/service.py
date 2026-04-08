"""Install / uninstall RStudio Presence via the Windows Startup folder (no admin needed)."""

import os
import subprocess
import sys


SHORTCUT_NAME = "RStudioDiscordPresence.vbs"
LAUNCHER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launcher.pyw")
STARTUP_DIR = os.path.join(os.environ["APPDATA"], r"Microsoft\Windows\Start Menu\Programs\Startup")
SHORTCUT_PATH = os.path.join(STARTUP_DIR, SHORTCUT_NAME)


def _find_pythonw() -> str:
    """Return the path to pythonw.exe next to the current python.exe."""
    python_dir = os.path.dirname(sys.executable)
    pythonw = os.path.join(python_dir, "pythonw.exe")
    if os.path.isfile(pythonw):
        return pythonw
    return sys.executable


def install():
    pythonw = _find_pythonw()
    print(f"Python:   {pythonw}")
    print(f"Launcher: {LAUNCHER}")
    print(f"Startup:  {SHORTCUT_PATH}")
    print()

    # Write a tiny VBScript that launches pythonw silently (no flash)
    vbs_content = (
        f'CreateObject("Wscript.Shell").Run '
        f'"""{pythonw}"" ""{LAUNCHER}"""'
        f", 0, False\n"
    )

    with open(SHORTCUT_PATH, "w") as f:
        f.write(vbs_content)

    print("Installed! Will start automatically on next login.")
    print()

    # Also start it right now
    subprocess.Popen([pythonw, LAUNCHER])
    print("Started running now.")


def uninstall():
    if os.path.isfile(SHORTCUT_PATH):
        os.remove(SHORTCUT_PATH)
        print(f"Removed {SHORTCUT_PATH}")
        print("Uninstalled. It will no longer start on login.")
    else:
        print("Not installed — nothing to remove.")


def status():
    if os.path.isfile(SHORTCUT_PATH):
        print(f"Installed at: {SHORTCUT_PATH}")
        with open(SHORTCUT_PATH) as f:
            print(f"Contents:\n{f.read()}")
    else:
        print("Not installed.")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("install", "uninstall", "status"):
        print("Usage: python service.py <install|uninstall|status>")
        sys.exit(1)

    action = sys.argv[1]
    if action == "install":
        install()
    elif action == "uninstall":
        uninstall()
    elif action == "status":
        status()
