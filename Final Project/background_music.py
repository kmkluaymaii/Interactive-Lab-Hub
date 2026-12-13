import atexit
import shutil
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
MUSIC_FILE = BASE / "waiting_music.wav"


class BackgroundMusic:
    def __init__(self):
        self.process = None
        atexit.register(self.stop)

    def update(self, enabled, device=None):
        if not enabled:
            self.stop()
            return

        if self.process is not None:
            if self.process.poll() is None:
                return

            self.process = None

        player = shutil.which("aplay")

        if not player or not MUSIC_FILE.is_file():
            return

        command = [player, "-q"]

        if device:
            command.extend(["-D", device])

        command.append(str(MUSIC_FILE))

        self.process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL
        )

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()

                try:
                    self.process.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()

            self.process = None


music = BackgroundMusic()
