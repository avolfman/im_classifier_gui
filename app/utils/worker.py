from __future__ import annotations

import threading
from typing import Callable, Any


def run_in_thread(
    target: Callable[[], Any],
    callback: Callable[[int, Callable, tuple, dict], Any],
    on_result: Callable[[Any | None, Exception | None], None],
) -> None:
    """Run target in a background thread and notify GUI via callback.

    callback must be a function compatible with tkinter's after method,
    e.g. root.after. We use it to hand results back on the main thread.
    """

    def worker() -> None:
        try:
            result = target()
            callback(0, lambda: on_result(result, None))
        except Exception as exc:  # noqa: BLE001
            callback(0, lambda: on_result(None, exc))

    threading.Thread(target=worker, daemon=True).start()


