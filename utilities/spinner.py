import sys
import threading
import time
from colorama import Fore


class Spinner:
    """Animated spinner for the terminal. Runs on a daemon thread,
    overwrites the current line with \r, clears itself on stop."""

    FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    EMOJI = {}
    DEFAULT_EMOJI = "" 
    INTERVAL = 0.08
    CLEAR_WIDTH = 100      # generous — enough for any status line

    def __init__(self):
        self._running = False
        self._thread = None
        self._message = "thinking"
        self._start = 0.0
        self._lock = threading.Lock()

    def start(self, message: str = "thinking"):
        with self._lock:
            self._message = message
            self._start = time.time()
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()

    def update(self, message: str):
        """Change the message. If not running, (re)starts the spinner."""
        with self._lock:
            self._message = message
            self._start = time.time()
            if not self._running:
                self._running = True
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()

    def stop(self):
        with self._lock:
            if not self._running:
                return
            self._running = False
        t = self._thread
        self._thread = None
        if t:
            t.join(timeout=2.0)

    def _run(self):
        i = 0
        while True:
            with self._lock:
                if not self._running:
                    sys.stdout.write("\r" + " " * self.CLEAR_WIDTH + "\r")
                    sys.stdout.flush()
                    return
                msg = self._message
                start = self._start
            elapsed = time.time() - start
            frame = self.FRAMES[i % len(self.FRAMES)]
            emoji = self.EMOJI.get(msg, self.DEFAULT_EMOJI)
            text = f"{frame} {emoji} {msg}... {elapsed:.1f}s"
            sys.stdout.write(f"\r{Fore.YELLOW}{text}{Fore.RESET}")
            sys.stdout.flush()
            time.sleep(self.INTERVAL)
            i += 1