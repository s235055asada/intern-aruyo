"""Refresh the Drive-backed corpus through Hermes's existing refresh path."""

from dataclasses import replace
from pathlib import Path
import subprocess
from threading import Lock

import slack_bot


class DriveHermesBot(slack_bot.SlackHermesBot):
    def __init__(self, settings):
        super().__init__(replace(settings, refresh_seconds=300))
        self.drive_lock = Lock()

    def refresh_documents(self):
        if not self.drive_lock.acquire(blocking=False):
            return
        try:
            subprocess.run(
                ["bash", str(Path(__file__).with_name("run.sh")), "sync"],
                check=True,
                timeout=180,
            )
            super().refresh_documents()
        finally:
            self.drive_lock.release()


if __name__ == "__main__":
    slack_bot.SlackHermesBot = DriveHermesBot
    slack_bot.main()
