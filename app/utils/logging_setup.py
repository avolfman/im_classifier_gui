from __future__ import annotations

import logging
import queue
from pathlib import Path


def configure_logging() -> logging.Logger:
    logger = logging.getLogger('app')
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)

    log_dir = Path.cwd() / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    logfile = log_dir / 'app.log'

    formatter = logging.Formatter('%(asctime)s | %(levelname)s | %(message)s')

    file_handler = logging.FileHandler(logfile, encoding='utf-8')
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(logging.INFO)
    logger.addHandler(stream_handler)

    logger.propagate = False
    return logger


class GuiLogHandler(logging.Handler):
    def __init__(self, q: queue.Queue[str]):
        super().__init__(level=logging.INFO)
        self.queue = q
        self.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            self.queue.put_nowait(msg + '\n')
        except Exception:  # noqa: BLE001
            pass


