"""Portable MAME configuration and threaded pipe I/O for Windows and POSIX."""
import os
from pathlib import Path
from queue import Queue
from threading import Thread

ROOT = Path(__file__).resolve().parent


def locate():
    base = ROOT / "mame"
    binary = base / ("mame.exe" if os.name == "nt" else "mame")
    exe = Path(os.environ.get("DOJ_MAME") or binary).expanduser().resolve()
    roms = ROOT / "roms"
    if not roms.is_dir():
        roms = exe.parent / "roms"
    roms = Path(os.environ.get("DOJ_ROMS") or roms).expanduser().resolve()
    return str(exe), str(roms)


def collect(process, mailbox=None):
    """Read complete lines in a worker. Windows select() accepts only sockets."""
    if mailbox is None:
        mailbox = Queue()
    def pump():
        try:
            with process.stdout as pipe:
                for line in pipe:
                    mailbox.put((process, line))
        finally:
            mailbox.put((process, b""))
    Thread(target=pump, daemon=True).start()
    return mailbox
