"""Minimal background task runner.

Work that calls slow external APIs (embeddings, LLM replies) must not block an
HTTP request or a Meta webhook. For this project a daemon thread is enough; no
Celery/Redis is required.
"""

import logging
import threading

from django.conf import settings
from django.db import close_old_connections, transaction

logger = logging.getLogger(__name__)


def run_in_background(func, *args, task_name=None, **kwargs):
    """Run ``func(*args, **kwargs)`` after the current DB transaction commits.

    Exceptions are logged, never raised to the caller. When
    ``settings.BACKGROUND_TASKS_SYNC`` is true (tests), the task runs inline.
    """
    name = task_name or getattr(func, "__name__", "background-task")

    if getattr(settings, "BACKGROUND_TASKS_SYNC", False):
        try:
            func(*args, **kwargs)
        except Exception:
            logger.exception("Background task %s failed", name)
        return

    def runner():
        close_old_connections()
        try:
            func(*args, **kwargs)
        except Exception:
            logger.exception("Background task %s failed", name)
        finally:
            close_old_connections()

    def start():
        threading.Thread(target=runner, name=name, daemon=True).start()

    transaction.on_commit(start)
