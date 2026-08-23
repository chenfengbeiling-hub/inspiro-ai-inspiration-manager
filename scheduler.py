"""
Inspiro - Background Scheduler
================================
Runs a background thread that periodically generates new topic
suggestions and pushes them to the dashboard.
"""

import threading
import time
import logging
from datetime import datetime

import models
import topic_generator

logger = logging.getLogger(__name__)


class TopicScheduler:
    """Background scheduler for auto-generating topic suggestions."""

    def __init__(self):
        self._thread = None
        self._stop_event = threading.Event()
        self._last_run = None
        self._lock = threading.Lock()

    @property
    def last_run(self):
        return self._last_run

    def start(self):
        """Start the background scheduler thread."""
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("Topic scheduler started")

    def stop(self):
        """Stop the scheduler."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Topic scheduler stopped")

    def _run(self):
        """Main scheduler loop."""
        while not self._stop_event.is_set():
            try:
                self._check_and_generate()
            except Exception as e:
                logger.error(f"Scheduler error: {e}")

            # Check every 5 minutes if it's time to generate
            self._stop_event.wait(timeout=300)  # 5 minutes

    def _check_and_generate(self):
        """Check if it's time to generate new topics."""
        enabled = models.get_setting("auto_push_enabled", "true").lower() == "true"
        if not enabled:
            return

        interval_hours = float(models.get_setting("auto_push_interval_hours", "6"))

        # Check if enough time has passed
        if self._last_run:
            elapsed = (datetime.now() - self._last_run).total_seconds() / 3600
            if elapsed < interval_hours:
                return

        # Check if there are enough new inspirations since last run
        inspirations = models.get_inspirations(status="active", limit=1000)
        if len(inspirations) < 2:
            return  # Not enough inspirations to generate topics

        # Generate topics
        logger.info("Auto-generating topic suggestions...")
        saved = topic_generator.generate_and_save_topics()

        if saved:
            logger.info(f"Generated {len(saved)} new topic suggestions")
        else:
            logger.info("No new topics generated (insufficient material or duplicates)")

        with self._lock:
            self._last_run = datetime.now()

    def trigger_now(self):
        """Manually trigger topic generation (bypasses interval check)."""
        with self._lock:
            self._last_run = None
        self._check_and_generate()


# Global scheduler instance
scheduler = TopicScheduler()
