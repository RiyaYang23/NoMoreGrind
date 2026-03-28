"""Time tracking system for NoMoreGrind."""
from __future__ import annotations

from typing import Literal, Optional
from datetime import datetime
import time
import config


Mode = Literal['Day', 'Night']


def get_current_hour() -> int:
    """Return the effective current hour (0-23)."""
    fake_hour = getattr(config, 'FAKE_HOUR', None)
    if getattr(config, 'DEBUG_MODE', False) and fake_hour is not None:
        return int(fake_hour) % 24
    return datetime.now().hour


class TimeTracker:
    def __init__(self) -> None:
        self.work_time_seconds: float = 0.0
        self.rest_time_seconds: float = 0.0
        self.current_state: str = 'Resting'
        self._last_update: float = time.time()

    def _is_day_mode(self, hour: int) -> bool:
        return 7 <= hour <= 22

    def update(self, is_working: bool, real_delta: float, hour: Optional[int] = None) -> None:
        """Update internal timers given working state and elapsed real seconds."""
        scale = getattr(config, 'TIME_SCALE', 1) if getattr(config, 'DEBUG_MODE', False) else 1
        delta = real_delta * scale

        current_hour = get_current_hour() if hour is None else int(hour) % 24
        mode = 'Day' if self._is_day_mode(current_hour) else 'Night'

        if is_working:
            self.work_time_seconds += delta
            self.rest_time_seconds = 0.0
            self.current_state = 'Working'
        else:
            self.rest_time_seconds += delta
            self.current_state = 'Resting'

        if mode == 'Day':
            if self.rest_time_seconds >= 600:
                self.work_time_seconds = 0.0
        else:
            if self.rest_time_seconds >= 1200:
                self.work_time_seconds = 0.0

    def format_times(self) -> dict:
        wt = int(self.work_time_seconds)
        rt = int(self.rest_time_seconds)
        return {
            'work_h': wt // 3600,
            'work_m': (wt % 3600) // 60,
            'work_s': wt % 60,
            'rest_h': rt // 3600,
            'rest_m': (rt % 3600) // 60,
            'rest_s': rt % 60,
        }
